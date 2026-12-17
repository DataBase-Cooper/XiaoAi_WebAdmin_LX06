/* Private host composition. No product schema, TTS or capability service. */
#ifndef LX06_PARAMETER_REPLY_DRAFT_H
#define LX06_PARAMETER_REPLY_DRAFT_H
#ifndef LX06_PARAMETER_REPLY_FIXTURE
#error "parameter reply is fixture-only"
#endif
#include "parameter-preparation.h"
#include "listen-window.h"
struct pr_answer {
    struct lx06_match_result match;
    int branch;
    size_t count;
    struct {char name[17], value[257];} field[PP_FIELDS];
};
/* Owner consumes the SAME enabled recognition policy/declared answer patterns
 * and maps its original result/B to explicitly declared completion fields.
 * No global command reroute or raw-text-as-field fallback is allowed.
 * Prompt returns success only after existing TTS actually completes; writes
 * its monotonic completion time. These callbacks are synchronous and may
 * cancel, but must not free/dispose/change the borrowed request or inputs. */
typedef int (*pr_recognize)(void *,const char *,const struct pp_request *,struct pr_answer *);
typedef int (*pr_play)(void *,const char *,uint64_t *);
/* Optional original FINAL consumer. Runs only after WINDOW has closed and
 * reports zero readers. It prepares the same request, never a matcher row. */
typedef int (*pr_finalize)(void *,const char *,struct pp_request *);
typedef void (*pr_abort)(void *);
enum {PR_EMPTY=0,PR_LISTENING,PR_READY,PR_FAILED};
/* A typed owner supplies readiness/currentness; it has no scalar PP carrier.
 * consume grants exactly the existing shared allowance before prompt playback. */
struct pr_typed_owner {
    int (*current)(void *);
    int (*consume)(void *,int *);
    int (*ready)(void *);
    const char *prompt;
};
struct pr_reply {
    struct pr_typed_owner typed;
    struct pp_request *request;
    struct lx06_listen_window *window;
    struct lx06_listen_asr asr;
    pr_recognize recognize;
    pr_finalize finalize;
    pr_abort abort;
    void *context;
    struct pr_answer answer;
    char final_text[513];
    int final_seen;
    int state,busy,canceled;
};
/* Zero initialized object; shared_budget is original request's 0/1 reask
 * allowance, not a fresh per-role budget. Consumed BEFORE prompt playback.
 * Retain request/source and ASR context until pr_dispose, close reply first.
 * start/max are original entry's settings (CTL owner passes CTL timings). */
static int pr_begin(struct pr_reply *,struct pp_request *,int *shared_budget,
    pr_play,pr_recognize,void *,const struct lx06_listen_asr *,unsigned,unsigned,uint64_t);
static int pr_begin_final(struct pr_reply *,struct pp_request *,int *shared_budget,
    pr_play,pr_finalize,pr_abort,void *,const struct lx06_listen_asr *,unsigned,unsigned,uint64_t);
static int pr_begin_typed(struct pr_reply *,const struct pr_typed_owner *,int *,
    pr_play,pr_finalize,pr_abort,void *,const struct lx06_listen_asr *,unsigned,unsigned,uint64_t);
static int pr_feed(struct pr_reply *,const void *,size_t,uint64_t);
static int pr_poll(struct pr_reply *,uint64_t);
static void pr_cancel(struct pr_reply *,uint64_t);
static int pr_dispose(struct pr_reply *);
#endif
