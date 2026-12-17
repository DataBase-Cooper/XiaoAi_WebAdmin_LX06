/* Synchronous HOST composition of existing owner callbacks and CTL WINDOW.
 * No product ABI, execution permission, caps validator or lease service. */
#ifndef LX06_EXPRESSION_GUARD_DRAFT_H
#define LX06_EXPRESSION_GUARD_DRAFT_H
#ifndef LX06_REV12_GUARD_FIXTURE
#error "expression guard is fixture-only"
#endif
#include "expression-window.h"
#include "bound-channel.h"
struct decl_expr_guard;
/* The original bound resolver borrows the SAME reviewed effective cfg while
 * its owner retains all settings/deployment dependencies. Acquire settings
 * before wake, never inside resolve. The caller authorizes a CTL interruption
 * for this explicit App; this adapter does not open an undeclared window.
 * guard rechecks script/config/owner/epoch and entry permission. Nonzero is
 * sticky revocation. Callback context and ASR context outlive this object. */
struct decl_expr_guard *decl_expr_guard_open(bound_resolve, void *,
    const char *app, const char *script, const char *source, const char *wake_text,
    uint64_t owner, uint64_t epoch, bound_current, void *,
    const struct lx06_listen_asr *, uint64_t now);
int decl_expr_guard_feed(struct decl_expr_guard *, const void *, size_t, uint64_t);
int decl_expr_guard_poll(struct decl_expr_guard *, uint64_t, struct lx06_listen_outcome *);
int decl_expr_guard_prompt_done(struct decl_expr_guard *, int played, uint64_t,
                                uint64_t owner, uint64_t epoch);
/* Both values come from the ONE trusted WINDOW hit. The existing dispatch
 * take consumes before calling sink; failure/reentry never retries the sink.
 * Params are raw strings, not validated caps or an authorization to execute.
 * sink must perform the external owner's remaining checks. */
int decl_expr_guard_take(struct decl_expr_guard *, uint64_t owner, uint64_t epoch,
    int (*sink)(void *, const struct wt1_dispatch *, const struct decl_expr_control *), void *);
void decl_expr_guard_cancel(struct decl_expr_guard *, uint64_t);
/* Single-threaded synchronous owner only. Close after the active call returns,
 * never from a callback. Reentrant operations refuse; cancel is deferred until
 * the current callback returns so borrowed sink values stay valid. */
void decl_expr_guard_close(struct decl_expr_guard *);
#endif
