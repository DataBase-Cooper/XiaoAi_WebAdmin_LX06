/* HOST ONLY. Reuse the pinned deadline client; no fallback or automatic retry. */
#ifndef LX06_KEEPER_STOP_EXPECTED_FIXTURE
#error "expected keeper stop client is fixture-only"
#endif
#define _GNU_SOURCE
#include "keeper_client.h"
int lkset_call(const struct lk_request *q,struct lk_reply *reply,int timeout) {
    return lk_call(q,reply,timeout);
}
