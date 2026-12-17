#include "listen_window_stub.h"
#include <stdio.h>
#include <string.h>
const char lx06_k2_fixture_only[] = "LX06_TEST_FIXTURE_ONLY:K2-rev1";

static int open_stub(void *ctx) {
    struct lx06_k2_asr_stub *s = ctx;
    s->opens++;
    if (s->unavailable || s->attached) return -1;
    s->attached = 1;
    s->window_readers++;
    return 0;
}
static void close_stub(void *ctx) {
    struct lx06_k2_asr_stub *s = ctx;
    if (!s->attached) return;
    s->attached = 0;
    s->window_readers--;
    s->closes++;
}
static int feed_stub(void *ctx, const void *pcm, size_t bytes, uint64_t now) {
    struct lx06_k2_asr_stub *s = ctx;
    (void)pcm; (void)bytes; (void)now;
    return s->feed_failure ? -1 : 0;
}
static int poll_stub(void *ctx, char *buf, size_t cap, uint64_t now) {
    struct lx06_k2_asr_stub *s = ctx;
    if (s->poll_failure) return -1;
    if (!s->final_text || s->consumed || now < s->final_at) return 0;
    if (strlen(s->final_text) >= cap) return -1; /* never truncate into a hit */
    snprintf(buf, cap, "%s", s->final_text);
    s->consumed = 1;
    return 1;
}
static int readers_stub(void *ctx) {
    return ((struct lx06_k2_asr_stub *)ctx)->window_readers;
}
static int speech_stub(void *ctx, uint64_t *at) {
    struct lx06_k2_asr_stub *s = ctx;
    if (s->speech) *at = s->speech_at;
    return s->speech;
}
struct lx06_listen_asr lx06_k2_callbacks(struct lx06_k2_asr_stub *s) {
    struct lx06_listen_asr result = {
        s, open_stub, close_stub, feed_stub, poll_stub, readers_stub, speech_stub
    };
    return result;
}
