/* The stock line-in service owns the cable and mixer. Only suspend an active
 * input, and only return our own suspension to the same selected source. */
#define _GNU_SOURCE
#include "../../hooks/robust/keeper_client.h"
#include "../../hooks/xiaoai/session-owner.h"
#define SETTINGS_LEGACY_ABI
#include "../common/script-settings-store.h"
#include "../doubao/src/json.h"

#define MUSIC "/tmp/lx06-online-music/"
#define CALL "/bin/ubus -S -t 1 call "
#define GUARD_LOCK "/tmp/lx06-aux-focus.lock"
#define HANDOFF_MS 650

static volatile sig_atomic_t quitting;
static void finish(int sig) { (void)sig; quitting = 1; }

static int read_line(const char *path, char *buf, size_t size) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOFOLLOW);
    if (fd < 0) return 0;
    ssize_t n = read(fd, buf, size - 1);
    close(fd);
    if (n <= 0) return 0;
    buf[n] = 0;
    return 1;
}

static int plugged(void) {
    char buf[32];
    if (!read_line("/sys/auxin_det/status", buf, sizeof(buf))) return -1;
    buf[strcspn(buf, "\r\n ")] = 0;
    if (!strcmp(buf, "aux_in")) return 1;
    if (!strcmp(buf, "aux_out")) return 0;
    return -1;
}

/* Also covers software-selected line-in. This capture stream is separate from
 * the PDM microphone. Unknown hardware must still work with the cable flag. */
static int capturing(void) {
    char buf[80];
    return read_line("/proc/asound/card0/pcm1c/sub0/status", buf, sizeof(buf)) &&
           strstr(buf, "state: RUNNING");
}

static int recent(const char *path, int64_t now, int64_t ttl) {
    char buf[40];
    if (!read_line(path, buf, sizeof(buf))) return 0;
    char *end = buf;
    int64_t stamp = 0;
    while (*end >= '0' && *end <= '9') {
        if (end - buf >= 16) return 0;
        stamp = stamp * 10 + (*end++ - '0');
    }
    return (*end == '\n' || !*end) && stamp > 0 && stamp <= now && now - stamp < ttl;
}

/* While the parent is changing tracks the refill worker and the new player
 * overlap. A shared lease survives the handoff and dies with the last owner. */
static int worker_busy(void) {
    int fd = open(MUSIC "aux-focus.lock", O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOFOLLOW);
    if (fd < 0) return 0;
    int held = flock(fd, LOCK_EX | LOCK_NB) < 0 && errno == EWOULDBLOCK;
    close(fd);
    return held;
}

/* procd owns the decoder, so it cannot inherit the control script's lock.
 * Its status is refreshed every 400 ms, even during speech ducking. */
static int decoder_busy(const char *path, int64_t now) {
    char buf[96];
    long long stamp;
    int pid;
    return read_line(path, buf, sizeof(buf)) &&
           sscanf(buf, "live %*u %lld %d", &stamp, &pid) == 2 &&
           stamp > 0 && stamp <= now && now - stamp < 1600 && pid > 1 && !kill(pid, 0);
}

static int resident(const struct lk_job_info *job) {
    char path[128], header[4096];
    if (!strcmp(job->name, "startup.sh")) return 1;
    if (!lx06_session_name_valid(job->name)) return 0;
    snprintf(path, sizeof(path), "/data/lx06/apps/%s", job->name);
    return read_line(path, header, sizeof(header)) && strstr(header, "\n# LX06-RESIDENT: on\n");
}

/* An assistant waiting for a wake word is idle. Its real dialogue acquires
 * the session lease. Only inspect headers when the job identity changes. */
static int foreground_job(int64_t now) {
    static struct { int64_t pid; uint64_t ticks; int idle; } cache[LK_MAX_JOBS];
    static int64_t next, last_reply;
    static int busy;
    if (now < next) return busy;
    next = now + 150;
    struct lk_request req = {.magic = LK_MAGIC, .action = LK_STATUS};
    struct lk_reply reply;
    if (lk_call(&req, &reply, 70) < 0) {
        if (now - last_reply >= 1500) busy = 0;
        return busy;
    }
    last_reply = now;
    busy = 0;
    for (unsigned i = 0; i < reply.jobs; ++i) {
        const struct lk_job_info *job = &reply.job[i];
        if (job->pid == getpid()) continue;
        if (cache[i].pid != job->pid || cache[i].ticks != job->start_ticks) {
            cache[i].pid = job->pid;
            cache[i].ticks = job->start_ticks;
            cache[i].idle = resident(job);
        }
        if (!cache[i].idle) busy = 1;
    }
    return busy;
}

/* Only fixed ubus commands, with a bounded timeout and compact JSON. */
static int query(const char *cmd, char *buf, int size) {
    FILE *fp = popen(cmd, "re");
    if (!fp) return 0;
    int ok = fgets(buf, size, fp) != NULL;
    return pclose(fp) == 0 && ok;
}

enum source { UNKNOWN = -1, OTHER, AUX, NEUTRAL, AUX_PAUSED };
static int selected(void) {
    char buf[256];
    if (!query(CALL "mediaplayer get_mdc_active_status", buf, sizeof(buf)) ||
        !strstr(buf, "\"code\":0")) return -1;
    if (strstr(buf, "\"player\":\"aux\""))
        return strstr(buf, "\"status\":2") ? AUX : AUX_PAUSED;
    if (strstr(buf, "\"player\":\"mediaplayer\"") && strstr(buf, "\"status\":1")) return NEUTRAL;
    return OTHER;
}

/* The stock player can outlive the assistant which started it. Its API
 * reports 0 during line-in and 1 during local music playback. */
static int stock_busy(int64_t now) {
    static int64_t next, last_active;
    if (now >= next) {
        char buf[16];
        next = now + 650;
        if (query(CALL "mediaplayer player_get_play_status | /usr/bin/jsonfilter -e @.info "
                       "| /usr/bin/jsonfilter -e @.status", buf, sizeof(buf)))
            last_active = buf[0] == '1' ? now : 0;
    }
    return last_active && now - last_active < 2200;
}

static const char *activity(int64_t now) {
    /* Admission checks briefly take the exclusive lock on an empty file.
     * Do not interrupt line-in (or contend with admission) for those probes. */
    LX06_SESSION_STATBUF st;
    struct lx06_session_record record;
    if (!LX06_SESSION_STAT(LX06_SESSION_FILE, &st) && st.st_size >= (off_t)sizeof(record) &&
        lx06_session_read(&record) && record.magic == LX06_SESSION_MAGIC) return "dialogue";
    if (worker_busy() || decoder_busy(MUSIC "public-a.pcm/status", now) ||
        decoder_busy(MUSIC "public-b.pcm/status", now)) return "media";
    if (recent(MUSIC "pcm-wake-duck", now, 1500)) return "wake";
    if (recent(MUSIC "pcm-stock-focus", now / 1000, 120) ||
        recent(MUSIC "pcm-stock-effects", now / 1000, 3)) return "official";
    if (foreground_job(now)) return "script";
    return stock_busy(now) ? "player" : NULL;
}

static int playing(void) {
    char buf[128];
    if (!query(CALL "linein play_status", buf, sizeof(buf))) return -1;
    if (strstr(buf, "\"play_status\":1")) return 1;
    if (strstr(buf, "\"play_status\":0")) return 0;
    return -1;
}

static int set_playing(int enable) {
    char buf[128];
    return query(enable ? CALL "linein start" : CALL "linein stop", buf, sizeof(buf)) &&
           strstr(buf, "\"info\":\"0\"");
}

/* linein.stop only stops the samples. The stock command handler still
 * sees AUX as selected and can answer a pause with the wired-source tip. */
static int switch_aux(int enable) {
    char buf[128];
    return query(enable ?
        CALL "mediaplayer player_aux_operation '{\"aux_operation\":\"play\",\"aux_tip\":0}'" :
        CALL "mediaplayer player_aux_operation '{\"aux_operation\":\"stop\",\"aux_tip\":0}'",
        buf, sizeof(buf)) && strstr(buf, "\"code\":0");
}

struct focus {
    int suspended, cable, detached;
    int64_t release_at, check_at, last_input, wake_until;
    char wake[64];
};

/* The stock listener may pause the input before its focus callback.
 * Remember only an actual running stream, never just an inserted cable. */
static void observe(struct focus *state, int cable, int running, int64_t now) {
    if (state->cable != cable) {
        *state = (struct focus){.cable=cable};
    }
    char mark[64];
    if (read_line("/tmp/lx06-native-wake", mark, sizeof(mark)) &&
        strncmp(mark, "official ", 9) == 0 && strcmp(mark, state->wake)) {
        if (state->wake[0] && state->last_input && now - state->last_input < 1200)
            state->wake_until = now + 1800;
        strcpy(state->wake, mark);
    }
    if (running) state->last_input = now;
}

/* Existing installs have no settings file. Treat unreadable or malformed
 * settings as disabled, so the stock input remains available. */
static int priority_enabled(const char *script) {
    int dir = settings_dir(0);
    if (dir < 0) return errno == ENOENT;
    char record[SETTINGS_CAP + 1];
    int saved = settings_read(dir, script, record);
    close(dir);
    if (saved <= 0) return saved == 0;
    xz_json_doc doc;
    char value[6];
    return !xz_json_parse(&doc, record, strlen(record)) &&
           !xz_json_get_string(&doc, 0, "aux_priority", value, sizeof(value)) &&
           !strcmp(value, "true");
}

static void update(struct focus *state, int64_t now, int cable, int running, int enabled) {
    const char *owner = enabled ? activity(now) : NULL;
    if (!owner && enabled && now < state->wake_until) owner = "wake";
    if (state->suspended && state->cable != cable) {
        *state = (struct focus){.cable=cable};
        return;
    }
    if (owner) state->release_at = now + HANDOFF_MS;
    else if (state->check_at > state->release_at && now < state->release_at)
        state->check_at = state->release_at;
    if (now < state->check_at) return;
    if (owner) {
        state->check_at = now + 250;
        if (state->suspended && !running && state->detached) return;
        int play = playing();
        if (play < 0) return;
        if (!play && !(state->last_input && now - state->last_input < 1500 &&
                       (!strcmp(owner, "wake") || !strcmp(owner, "official")))) return;
        int source = selected();
        if (source != AUX && source != AUX_PAUSED) return;
        int detached = switch_aux(0) && selected() == NEUTRAL;
        int after = playing();
        if (after == 1 && !set_playing(0)) return;
        if (!detached && after != 1 && (!play || after < 0)) return;
        state->suspended = 1;
        state->detached = detached;
        state->cable = cable;
        state->last_input = 0;
        state->release_at = lk_now_ms() + HANDOFF_MS;
        fprintf(stderr, "aux-focus: pause at=%lld owner=%s detached=%d\n",
                (long long)now, owner, detached);
        return;
    }
    if (!state->suspended || now < state->release_at) return;
    state->check_at = now + 350;
    int active = selected();
    if (active == UNKNOWN) return;
    int play = playing();
    if (play < 0) return;
    if (active != (state->detached ? NEUTRAL : AUX) || play == 1) {
        state->suspended = 0;
        return;
    }
    if (enabled && !quitting && activity(lk_now_ms())) {
        state->release_at = lk_now_ms() + HANDOFF_MS;
        return;
    }
    if (plugged() != state->cable) return;
    if (state->detached ? switch_aux(1) : set_playing(1)) {
        state->suspended = 0;
        fprintf(stderr, "aux-focus: resume at=%lld\n", (long long)now);
    }
}

int main(int argc, char **argv) {
    const char *script = argc > 1 ? argv[1] : "aux_focus.sh";
    if (!settings_name(script)) return 1;
    close(9); /* private descriptor used to launch the verified payload */
    int lock = open(GUARD_LOCK, O_CREAT | O_RDWR | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (lock < 0 || flock(lock, LOCK_EX | LOCK_NB)) return 1;
    /* The stock wake callbacks publish their timestamps only if this exists. */
    if (mkdir(MUSIC, 0700) && errno != EEXIST) return 1;
    signal(SIGTERM, finish);
    signal(SIGINT, finish);
    struct focus state = {0};
    int enabled = 1;
    int64_t settings_at = 0;
    while (!quitting) {
        int cable = plugged();
        int running = capturing();
        int64_t now = lk_now_ms();
        if (cable >= 0) observe(&state, cable, running, now);
        if (cable < 0 || (!cable && !running && !state.suspended &&
                         (!state.last_input || now - state.last_input >= 1500))) {
            usleep(200000);
            continue;
        }
        if (now >= settings_at) {
            settings_at = now + 250;
            int next = priority_enabled(script);
            if (enabled != next) {
                enabled = next;
                state.release_at = state.check_at = 0;
            }
        }
        if (!enabled && !state.suspended) {
            usleep(200000);
            continue;
        }
        if (running && state.suspended && state.check_at > now + 350)
            state.check_at = now;
        update(&state, now, cable, running, enabled);
        usleep(50000);
    }
    if (state.suspended) {
        state.release_at = state.check_at = 0;
        update(&state, lk_now_ms(), plugged(), 0, 0);
    }
    close(lock);
    return 0;
}
