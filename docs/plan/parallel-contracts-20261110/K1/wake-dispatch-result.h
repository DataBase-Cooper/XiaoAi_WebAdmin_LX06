/* I0 contract sample. Not installed in X and never a production header. */
#ifndef LX06_K1_DISPATCH_SAMPLE_H
#define LX06_K1_DISPATCH_SAMPLE_H
#ifndef LX06_TEST_FIXTURE_ONLY
#error "K1 I0 sample requires LX06_TEST_FIXTURE_ONLY; exclude from production"
#endif
#include "template-matcher.h"
#include <stdint.h>

enum lx06_k1_source { LX06_K1_LOCAL, LX06_K1_OFFICIAL, LX06_K1_SCHEDULED };
/* Caller supplies a live owner identity + fresh epoch. These are local fences,
 * not a new Wire header or a replacement for B's OPEN/UUIDv7 contract.
 * script/text are borrowed until the synchronous consumer returns; match is
 * copied. A queued consumer must deep-copy before returning. No text logging.
 * params are match.vars (string captures). Literal/type mapping belongs to
 * A's effective settings, followed by B's sole caps validator. */
struct lx06_k1_dispatch_view {
    uint64_t owner;
    uint64_t epoch;
    enum lx06_k1_source source;
    const char *script;
    const char *text;
    int line;
    struct lx06_match_result match;
};
/* 0 filled (NONE/REJECT/INCOMPLETE are outcomes); -1 bad arguments.
 * Calls the original matcher, never a second pattern implementation.
 * count >128 is rejected here, never silently drops a conflicting candidate.
 * scheduled dispatch is not recognized speech and bypasses this entry. */
int lx06_k1_match_stub(const char *, const struct lx06_match_candidate *, int,
                      enum lx06_k1_source, uint64_t owner, uint64_t epoch,
                      struct lx06_k1_dispatch_view *);
/* A consumer may execute only an exact/template HIT with a matching fence. */
int lx06_k1_accept_stub(const struct lx06_k1_dispatch_view *, uint64_t, uint64_t);
#endif
