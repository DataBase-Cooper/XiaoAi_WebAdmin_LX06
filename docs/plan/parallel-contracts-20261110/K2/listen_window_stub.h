#ifndef LX06_K2_ASR_STUB_H
#define LX06_K2_ASR_STUB_H
#ifndef LX06_TEST_FIXTURE_ONLY
#error "K2 ASR stub requires LX06_TEST_FIXTURE_ONLY; exclude from production"
#endif
#include "listen-window.h"
/* Only a callback fixture. No recognizer, socket, real microphone or clock.
 * Every timestamp is supplied through the existing listen-window API. */
struct lx06_k2_asr_stub {
    int window_readers, control_readers, question_readers;
    int opens, closes, attached;
    int unavailable, feed_failure, poll_failure;
    int speech;
    uint64_t speech_at, final_at;
    const char *final_text;
    int consumed;
};
struct lx06_listen_asr lx06_k2_callbacks(struct lx06_k2_asr_stub *);
#endif
