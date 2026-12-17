/* Include after the original recognition-model.h. Link the same executable's
 * private original-webd adapter TU; /proc/self/exe --extension-run stays valid. */
#include "recognition-model-io.h"
static int rmio_target_from(const struct rm_connection *c,struct rmio_target *t) {
    /* The original action and exact-job cleanup share this absolute budget.
     * Configuration uses the formal 500..10000 ms range; remaining-budget
     * admission is checked before START by the same original local adapter. */
    if(!c||c->type!=RM_LOCAL||!c->enabled||c->timeout<500||c->timeout>10000)return 0;
    memset(t,0,sizeof(*t));strcpy(t->id,c->id);strcpy(t->script,c->script);
    t->capabilities=(unsigned)c->capabilities;return 1;
}
static uint64_t rmio_cb_now(void *p){return rmio_now(p);}
static int rmio_cb_current(void *p,uint64_t e,uint64_t r){return rmio_current(p,e,r);}
static int rmio_cb_available(void *p,const struct rm_connection *c) {
    struct rmio_target t;return rmio_target_from(c,&t)&&rmio_available(p,&t);
}
static int rmio_cb_invoke(void *p,const struct rm_connection *c,const char *q,
        const char *prompt,unsigned timeout,uint64_t deadline,char out[RM_BYTES+1],size_t *size) {
    struct rmio_target t;if(!rmio_target_from(c,&t))return -1;
    return rmio_invoke(p,&t,q,prompt,timeout,deadline,out,size);
}
static void rmio_cb_cancel(void *p,const char *id){rmio_cancel(p,id);}
static int rmio_cb_refresh(void *p,const struct rm_connection *c,const char *id,unsigned timeout,uint64_t until) {
    struct rmio_target t;return rmio_target_from(c,&t)?rmio_refresh(p,&t,id,timeout,until):-1;
}
static struct rm_io rmio_callbacks(struct rmio_context *p) {
    return (struct rm_io){rmio_cb_now,rmio_cb_current,rmio_cb_available,
        rmio_cb_invoke,rmio_cb_cancel,p,rmio_cb_refresh,rmio_reference_clock(p)};
}
static int rmio_observe_connection(struct rmio_context *p,const struct rm_connection *c,uint64_t until) {
    struct rmio_target t;return rmio_target_from(c,&t)?rmio_observe(p,&t,until):-1;
}
