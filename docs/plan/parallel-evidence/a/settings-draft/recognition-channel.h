/* HOST ONLY: same bound WINDOW, selected channel and recognition callback. */
#ifndef LX06_RECOGNITION_CHANNEL_DRAFT_H
#define LX06_RECOGNITION_CHANNEL_DRAFT_H
#ifndef LX06_RECOGNITION_CHANNEL_FIXTURE
#error "recognition channel is fixture-only"
#endif
#include "bound-channel.h"
#include "ctl-list-approval.h"
/* Read the original unconsumed deterministic snapshot; never rematch. */
int bound_channel_preparation(struct bound_channel *,struct wt1_dispatch *);
#ifdef LX06_RECOGNITION_STARTUP_FIXTURE
int bound_channel_begin_preparation_reply(struct bound_channel *,uint64_t,uint64_t,int (*)(void *,int *),void *);
#endif
struct bound_channel *bound_channel_open_rec(const struct cfg *,int scope,int dispatch,
    const char *,const char *,const char *,uint64_t,uint64_t,bound_current,void *,
    const struct lx06_listen_asr *,uint64_t,
    int (*)(void *,const char *,struct lx06_match_result *,int *),void *);
struct bound_channel *bound_channel_open_rec_startup(const struct cfg *,int,int,
    const char *,const char *,const char *,uint64_t,uint64_t,bound_current,void *,
    const struct lx06_listen_asr *,uint64_t,
    int (*)(void *,const char *,struct lx06_match_result *,int *),void *,cfg_startup_approve,void *);
#endif
