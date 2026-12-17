/* Private owner projection; no new persisted declarations or public ABI. */
#ifndef LX06_PARAMETER_PROJECTION_DRAFT_H
#define LX06_PARAMETER_PROJECTION_DRAFT_H
#ifndef LX06_PARAMETER_PROJECTION_FIXTURE
#error "parameter projection is fixture-only"
#endif
#include "parameter-reply.h"
#include "recognition-policy.h"
#define PRP_RULES 64 /* host experiment budget, not a production limit */
struct prp_binding {
    char target[17], capture[17]; /* empty capture selects explicit constant */
    char constant[257];
};
struct prp_rule {
    int index, line, branch; /* original candidate/row and zero-based B */
    size_t count;
    struct prp_binding fields[PP_FIELDS];
};
struct rec_record;
/* Existing owner returns this request's SAME retained effective record and
 * enabled reply scope. It certifies mapping revision and owner/epoch/route,
 * never scans/reloads settings or chooses a new target. Called synchronously
 * before/after recognition. The record and callback contexts outlive close.
 * Callbacks may cancel, but must not mutate inputs or free/dispose objects. */
typedef const struct rec_record *(*prp_resolve)(void *,const struct pp_request *,int *);
struct prp_projection;
/* Rules are a private projection of the owner's effective mapping object.
 * Bound candidates require full B coverage; unrelated candidates are allowed
 * in the SAME table but cannot fill fields or start another command. */
static struct prp_projection *prp_open(struct pp_request *,const struct prp_rule *,size_t,
    prp_resolve,void *,rec_model_ready,void *);
/* Check the projection before/after the owner's real prompt completion, then
 * enter the existing once-only reply. No prompt/ASR or new allowance on open. */
static int prp_begin(struct prp_projection *,struct pr_reply *,int *,pr_play,void *,
    const struct lx06_listen_asr *,unsigned,unsigned,uint64_t);
static int prp_recognize(void *,const char *,const struct pp_request *,struct pr_answer *);
static int prp_close(struct prp_projection *);
#ifdef LX06_PARAMETER_REPLY_SOURCE_FIXTURE
/* Same-source original CTL mappings produce rules; callers supply no rule or
 * replacement plan. Only still-missing fields may be completed. */
static struct prp_projection *prp_open_ctl(struct pp_request *,const struct rec_record *,
    cfg_list_approve,void *,prp_resolve,void *,rec_model_ready,void *);
#endif
#endif
