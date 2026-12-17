#define _GNU_SOURCE
#include "official-player-lifetime.h"
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

/* Test-only pass-through observation. Original CLI, queue, event callback and
 * original VLC operations remain the producers. No private layout is read. */
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static uint64_t token;
static unsigned created, error_held;

static void fail(void) { _exit(91); }
static void record(const char *stage) {
    struct lx06_player_lifetime value;
    struct lx06_player_lifetime_totals totals;
    char line[320];
    uint64_t id;
    pthread_mutex_lock(&lock);
    id = token;
    pthread_mutex_unlock(&lock);
    lx06_official_player_totals(&totals);
    if (!id || !lx06_official_player_read(id, &value) ||
        value.state == LX06_PLAYER_RETIRED || value.state == LX06_PLAYER_UNKNOWN ||
        !value.references || !totals.occupied || totals.unknown) fail();
    int n = snprintf(line, sizeof(line),
        "{\"stage\":\"%s\",\"generation\":%" PRIu64 ",\"media_generation\":%" PRIu64
        ",\"state\":%u,\"references\":%u,\"in_flight\":%u,\"occupied\":%u,\"unknown\":%u}\n",
        stage, id, value.media_generation, (unsigned)value.state, value.references,
        value.in_flight, totals.occupied, totals.unknown);
    if (n <= 0 || (size_t)n >= sizeof(line)) fail();
    int fd = open("/tmp/lifetime-observations.jsonl", O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0600);
    if (fd < 0 || write(fd, line, (size_t)n) != n) fail();
    close(fd);
}

void *libvlc_media_player_new(void *instance) {
    void *(*next)(void *) = (void *(*)(void *))dlsym(RTLD_NEXT, "libvlc_media_player_new");
    if (!next) fail();
    void *player = next(instance);
    uint64_t id;
    if (!player || !lx06_official_player_token(player, &id)) fail();
    pthread_mutex_lock(&lock);
    token = id;
    created++;
    pthread_mutex_unlock(&lock);
    record("original_factory_returned");
    return player;
}

void libvlc_media_player_set_media(void *player, void *media) {
    void (*next)(void *, void *) = (void (*)(void *, void *))dlsym(RTLD_NEXT, "libvlc_media_player_set_media");
    if (!next) fail();
    next(player, media);
    record("original_set_media_returned");
}

ssize_t send(int fd, const void *buffer, size_t size, int flags) {
    ssize_t (*next)(int, const void *, size_t, int) =
        (ssize_t (*)(int, const void *, size_t, int))dlsym(RTLD_NEXT, "send");
    if (!next) fail();
    ssize_t result = next(fd, buffer, size, flags);
    int saved_errno = errno;
    if (size == 128 && !memcmp(buffer, "error\n\0", 7) && result == 128) {
        pthread_mutex_lock(&lock);
        error_held++;
        pthread_mutex_unlock(&lock);
        record("original_error_delivered_callback_held");
        int barrier = open("/tmp/release-callback", O_RDONLY | O_CLOEXEC);
        char byte;
        if (barrier < 0 || read(barrier, &byte, 1) != 1 || byte != 'R') fail();
        close(barrier);
        record("original_error_callback_released");
    }
    errno = saved_errno;
    return result;
}

__attribute__((destructor)) static void process_end(void) {
    pthread_mutex_lock(&lock);
    unsigned valid = created == 1 && error_held == 1;
    pthread_mutex_unlock(&lock);
    if (!valid) fail();
    /* Stock CLI does not destroy its player before process exit. An event
     * notification is therefore deliberately still an occupied sub-lifetime. */
    record("original_cli_process_exit_still_occupied");
}
