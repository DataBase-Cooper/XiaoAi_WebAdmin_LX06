/* Private host composition; no product ABI, caps check, lease or execution. */
#ifndef LX06_EXPRESSION_WINDOW_DRAFT_H
#define LX06_EXPRESSION_WINDOW_DRAFT_H
#ifndef LX06_REV12_WINDOW_FIXTURE
#error "revision12 expression WINDOW is fixture-only"
#endif
#include "declaration-expression.h"
#include "listen-window.h"
struct decl_expr_window;
/* c is the SAME reviewed effective object. Retain unchanged during open only.
 * Snapshot original CTL phrases/rows and CTL-specific timing, never transport
 * secrets or a second matcher. No App is inferred; empty CTL refuses pre-ASR.
 * Caller owns the ASR ctx for the object's lifetime and supplies already
 * authorized session context. This isolated object grants no authority. */
struct decl_expr_window *decl_expr_window_open(const struct cfg *, const char *app,
    const char *script, const struct lx06_listen_asr *, uint64_t now);
int decl_expr_window_feed(struct decl_expr_window *, const void *, size_t, uint64_t);
/* Original WINDOW outcome, including the zero-based selected B (-1 exact or
 * no branch). No rematch: map ONLY the private outcome from this same poll.
 * Mapping failure is terminal, returns <0 and preserves caller output. */
int decl_expr_window_poll(struct decl_expr_window *, uint64_t, struct lx06_listen_outcome *);
int decl_expr_window_prompt_done(struct decl_expr_window *, int played, uint64_t);
/* Copy raw prepared params ONCE, not an execute call. Forged outcome copies
 * cannot affect the internal hit. Failure preserves *out. Cancel revokes it. */
int decl_expr_window_take(struct decl_expr_window *, struct decl_expr_control *out);
void decl_expr_window_cancel(struct decl_expr_window *, uint64_t);
void decl_expr_window_close(struct decl_expr_window *);
#endif
