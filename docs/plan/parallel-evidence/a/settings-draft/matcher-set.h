/* A-04 isolated implementation candidate. No product ABI or execution permit.
 * Requires the explicit original-TU patch; not linked before T10. */
#ifndef LX06_MATCHER_SET_H
#define LX06_MATCHER_SET_H
#ifndef LX06_REV12_MATCHER_SET_FIXTURE
#error "compiled matcher object is fixture-only"
#endif
#include "template-matcher.h"
#include "template-runtime.h"
#include <stdint.h>

#define EXPR_SET_MAX_BYTES (256u*1024u)
#define EXPR_SET_MAX_ROWS 1024
enum { EXPR_SOURCE_STALE=-4 };
struct expr_set;
struct expr_set_usage {
    size_t reserved_bytes, used_bytes, match_scratch_bytes;
    unsigned candidates, programs, branches;
};
/* valid must check the caller's immutable source/config revision, not caps.
 * Must be bounded and side-effect free. No product lock is held by this code.
 * Caller owns its source lock while building; never free a set while borrowed.
 * Matching is reentrant: scratch/result are per call; set stays read-only.
 * Revision 0, NULL callback, empty/oversized arena and unsupported list reject.
 * A failed build leaves *out unchanged. All caller strings are deep copied.
 * Arena is a private resource budget, NOT a larger settings-record limit.
 * Build briefly holds arena+compiler scratch+compact copy; only used bytes
 * remain on success. Usage reports the retained object and match heap scratch,
 * excluding stack/libc/allocator metadata and caller memory. */
typedef int (*expr_set_valid_fn)(void *, uint64_t);
int lx06_expr_set_build(const struct lx06_match_candidate *, int, uint64_t,
                       size_t, struct expr_set **);
int lx06_expr_set_usage(const struct expr_set *, struct expr_set_usage *);
/* Same result/B semantics as original entry. Explicit residual declarations
 * can match; a missing slot never infers an intent or grants a reask.
 * Source checked before work, per pattern candidate, and before publication.
 * Stale source, exhausted visit budget or bad input leaves BOTH outputs intact.
 * Caller must recheck revision under its dispatch lock at eventual take/OPEN;
 * the last callback here cannot close a later cross-owner race. */
int lx06_expr_set_match(const struct expr_set *, const char *, uint64_t,
                       expr_set_valid_fn, void *, struct lx06_match_result *,
                       int *, unsigned);
void lx06_expr_set_free(struct expr_set *);
#endif
