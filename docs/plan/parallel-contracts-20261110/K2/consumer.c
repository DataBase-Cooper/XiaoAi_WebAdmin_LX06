#include "listen_window_stub.h"
#include "channel-route.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static struct lx06_listen_window *start(struct lx06_k2_asr_stub *s,
                                       unsigned first, unsigned max, unsigned legacy) {
    static const struct lx06_match_candidate candidate = {"sample.sh", 1, "我要听{query}"};
    struct lx06_listen_config cfg = {0};
    cfg.cands = &candidate;
    cfg.cand_count = 1;
    cfg.start_ms = first;
    cfg.max_ms = max;
    cfg.window_ms = legacy;
    cfg.asr = lx06_k2_callbacks(s);
    s->control_readers = 2;
    s->question_readers = 1;
    return lx06_listen_open(&cfg, 0);
}
static void released(struct lx06_k2_asr_stub *s) {
    assert(s->window_readers == 0);
    assert(s->control_readers == 2 && s->question_readers == 1);
    assert(s->closes == (s->unavailable ? 0 : 1));
}
static void boundary(int speech, uint64_t at, uint64_t deadline,
                      unsigned first, unsigned max, unsigned legacy) {
    struct lx06_k2_asr_stub s = {0};
    struct lx06_listen_outcome out;
    struct lx06_listen_window *w = start(&s, first, max, legacy);
    assert(w && s.window_readers == 1);
    s.speech = speech; s.speech_at = at;
    assert(lx06_listen_poll(w, deadline - 1, &out) == 0);
    assert(lx06_listen_poll(w, deadline, &out) == 1);
    assert(out.status == LX06_LISTEN_TIMEOUT && out.readers_after_close == 0);
    lx06_listen_cancel(w, deadline);
    assert(lx06_listen_poll(w, deadline + 1, &out) == 1);
    lx06_listen_close(w);
    released(&s);
}
int main(void) {
    boundary(0, 0, 5000, 0, 0, 0); /* 4999/5000 */
    boundary(1, 2000, 12000, 0, 0, 0); /* 11999/12000 */
    boundary(1, 0, 10000, 0, 0, 0); /* timestamp zero is valid speech */
    boundary(0, 0, 1000, 500, 2000, 0);
    boundary(1, 2000, 5000, 0, 0, 2000);
    boundary(1, 2000, 8000, 0, 6000, 2000); /* explicit MAX beats legacy */
    boundary(0, 0, 15000, 20000, 20000, 0);
    for (int mode = 0; mode < 6; mode++) {
        struct lx06_k2_asr_stub s = {0};
        struct lx06_listen_outcome out;
        struct lx06_listen_window *w;
        if (mode == 0) s.unavailable = 1;
        w = start(&s, 0, 0, 0);
        assert(w);
        if (mode == 1) { s.feed_failure = 1; lx06_listen_feed(w, "", 0, 20); }
        if (mode == 2) s.poll_failure = 1;
        if (mode == 3) {
            s.speech = 1; s.speech_at = 100;
            s.final_at = 250; s.final_text = "我要听晴天";
        }
        if (mode == 4) {
            s.final_at = 100; s.final_text = "";
            assert(lx06_listen_poll(w, 100, &out) == 0);
            assert(lx06_listen_poll(w, 4999, &out) == 0);
        }
        if (mode == 5) {
            assert(lx06_preempt_allowed(0) == 0);
            assert(lx06_listen_busy(w));
            assert(lx06_preempt_allowed(1) == 1);
            lx06_listen_cancel(w, 250);
        }
        assert(lx06_listen_poll(w, mode == 4 ? 5000 : 250, &out) == 1);
        assert(out.status == (mode < 3 ? LX06_LISTEN_ASR_FAIL :
               mode == 3 ? LX06_LISTEN_HIT : mode == 4 ? LX06_LISTEN_TIMEOUT : LX06_LISTEN_CANCELLED));
        lx06_listen_close(w);
        released(&s);
    }
    /* Once-only reask is an event here, not audible T12 acceptance. */
    {
        struct lx06_k2_asr_stub s = {0};
        struct lx06_listen_outcome out;
        struct lx06_listen_window *w = start(&s, 0, 0, 0);
        s.final_at = 200; s.final_text = "我要听";
        assert(lx06_listen_poll(w, 200, &out) == 0);
        assert(!strcmp(out.prompt, LX06_PROMPT_REASK));
        s.consumed = 0; s.final_at = 300;
        assert(lx06_listen_poll(w, 300, &out) == 1);
        assert(out.status == LX06_LISTEN_MISS && !strcmp(out.prompt, LX06_PROMPT_REASK_END));
        lx06_listen_close(w);
        released(&s);
    }
    /* 20 normal process-local releases do not certify killed-child cleanup. */
    for (int i = 0; i < 20; i++) {
        struct lx06_k2_asr_stub s = {0};
        struct lx06_listen_window *w = start(&s, 0, 0, 0);
        assert(lx06_route_local(1, 0) == LX06_LOCAL_IGNORE);
        lx06_listen_cancel(w, 1);
        lx06_listen_cancel(w, 2);
        lx06_listen_close(w);
        released(&s);
    }
    assert(lx06_route_local(0, 0) == LX06_LOCAL_PASSTHROUGH);
    assert(lx06_route_local(0, 1) == LX06_LOCAL_LISTEN);
    assert(lx06_route_official(1, LX06_BIND_ARMED, 1) == LX06_OFFICIAL_LISTEN);
    assert(lx06_route_official(1, LX06_BIND_ARMED, 0) == LX06_OFFICIAL_PASSTHROUGH);
    puts("K2: 7 timing + 6 terminal + 1 reask + 20 normal release cases passed (host stub only)");
    return 0;
}
