/* Private HOST ONLY callback composition. No production ABI/owner permission. */
#ifndef LX06_RECOGNITION_WINDOW_DRAFT_H
#define LX06_RECOGNITION_WINDOW_DRAFT_H
#ifndef LX06_RECOGNITION_WINDOW_FIXTURE
#error "recognition WINDOW is fixture-only"
#endif
#include "expression-guard.h"
typedef int (*rec_window_match)(void *,const char *,struct lx06_match_result *,int *);
struct decl_expr_window *decl_expr_window_open_rec(const struct cfg *,const char *,
    const char *,const struct lx06_listen_asr *,uint64_t,rec_window_match,void *);
struct decl_expr_guard *decl_expr_guard_open_rec(bound_resolve,void *,const char *,
    const char *,const char *,const char *,uint64_t,uint64_t,bound_current,void *,
    const struct lx06_listen_asr *,uint64_t,rec_window_match,void *);
/* Explicit model-list composition; old scalar WINDOW APIs keep refusing lists. */
struct decl_expr_window *decl_expr_window_open_rec_rows(const struct cfg *,const char *,
    const char *,const struct lx06_listen_asr *,uint64_t,rec_window_match,void *,cfg_list_approve,void *);
struct decl_expr_guard *decl_expr_guard_open_rec_rows(bound_resolve,void *,const char *,
    const char *,const char *,const char *,uint64_t,uint64_t,bound_current,void *,
    const struct lx06_listen_asr *,uint64_t,rec_window_match,void *,cfg_list_approve,void *);
#endif
