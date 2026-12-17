/* Private synchronous host adapter. Never a production binding/lease API. */
#ifndef LX06_BOUND_CHANNEL_DRAFT_H
#define LX06_BOUND_CHANNEL_DRAFT_H
#if !defined(LX06_BOUND_CHANNEL_FIXTURE) || !defined(LX06_REV11_TEMPLATE_FIXTURE)
#error "bound channel delivery is fixture-only"
#endif
#include "declaration-reader.h"
#include "dispatch-draft.h"
#include "listen-window.h"
struct bound_channel;
/* The caller has already selected/authorized the actual wake target. This
 * callback rechecks that SAME selection/config revision and owner+epoch,
 * scripts permission, official KWS switch (official source), and task gate.
 * 0 = current; any other value refuses. It supplies no caps or lease here. */
typedef int (*bound_current)(void *, const char *, uint64_t, uint64_t);
/* Borrow the caller's SAME reviewed effective object for this synchronous
 * call only. All settings/deployment dependencies must already be retained:
 * this callback must not acquire settings while the caller holds wake. */
typedef int (*bound_resolve)(void *, const char *, uint64_t, uint64_t,
                             const struct cfg **);
struct bound_channel *bound_channel_resolve_open(bound_resolve, void *,
    const char *script, const char *source, const char *wake_text,
    uint64_t owner, uint64_t epoch, bound_current, void *,
    const struct lx06_listen_asr *, uint64_t now);
/* effective is the caller's SAME reviewed native object, retained unchanged
 * throughout this synchronous prepare. Snapshot only its channel projections
 * and timing; do not retain secrets, transport settings or a first App.
 * Empty LOCAL-CHANNEL uses legacy dispatch and never attaches ASR. Both wake
 * sources use LOCAL candidates; official alias values are not merged. */
struct bound_channel *bound_channel_open(const struct cfg *effective,
    const char *script, const char *source, const char *wake_text,
    uint64_t owner, uint64_t epoch, bound_current, void *,
    const struct lx06_listen_asr *, uint64_t now);
int bound_channel_feed(struct bound_channel *, const void *, size_t, uint64_t);
/* 0 open, 1 terminal, -1 invalid. outcome is the original WINDOW value.
 * Legacy ready has no WINDOW outcome. Prompt is consumed by the existing
 * prompt owner; this adapter does not play, queue or acknowledge audio. */
int bound_channel_poll(struct bound_channel *, uint64_t, struct lx06_listen_outcome *);
int bound_channel_prompt_done(struct bound_channel *, int played, uint64_t,
                              uint64_t owner, uint64_t epoch);
int bound_channel_take(struct bound_channel *, uint64_t owner, uint64_t epoch,
                       int (*execute)(void *, const struct wt1_dispatch *), void *);
void bound_channel_cancel(struct bound_channel *, uint64_t);
void bound_channel_close(struct bound_channel *);
#endif
