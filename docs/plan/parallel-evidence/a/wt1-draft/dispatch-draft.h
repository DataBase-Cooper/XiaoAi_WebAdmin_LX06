#ifndef LX06_WT1_DISPATCH_DRAFT_H
#define LX06_WT1_DISPATCH_DRAFT_H
#if !defined(LX06_TEST_FIXTURE_ONLY) && !defined(LX06_PHONE_PROFILE_RUNTIME)
#error "isolated T11 draft; requires T10/T14 review before integration"
#endif
#include "template-matcher.h"
#include <stdint.h>
#if defined(LX06_REV11_TEMPLATE_FIXTURE) || defined(LX06_PHONE_PROFILE_RUNTIME)
#define WT1_DISPATCH_CANDIDATES 1024
#else
#define WT1_DISPATCH_CANDIDATES 128
#endif
/* Caller owns candidates. Result is a deep value copy, never a command line.
 * Existing keeper adapter remains the sole execution sink. No Wire/caps here. */
struct wt1_dispatch {
    uint64_t owner, epoch;
    int consumed, line, legacy;
    char script[65], source[9], text[513];
    struct lx06_match_result match;
};
int wt1_dispatch_match(struct wt1_dispatch *, const char *, const struct lx06_match_candidate *, int,
                       const char *source, uint64_t owner, uint64_t epoch);
/* Consume the listen outcome's existing matcher result; never parse text again.
 * Candidate memory must still be the set used by that same listen window. */
int wt1_dispatch_result(struct wt1_dispatch *, const char *, const struct lx06_match_candidate *, int,
                        const struct lx06_match_result *, const char *source, uint64_t owner, uint64_t epoch);
int wt1_dispatch_legacy(struct wt1_dispatch *, const char *script, const char *text,
                        const char *source, uint64_t owner, uint64_t epoch);
int wt1_dispatch_take(struct wt1_dispatch *, uint64_t owner, uint64_t epoch,
                      int (*execute)(void *, const struct wt1_dispatch *), void *);
#endif
