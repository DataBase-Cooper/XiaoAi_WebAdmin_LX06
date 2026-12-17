/* Synthetic LK_STATUS only. Original policy/deploy/status readers execute.
 * NEVER connects to keeper, starts/stops jobs or runs a user script. */
static int rex_available=1,rex_running,rex_calls,rex_bad;
static int64_t lk_now_ms(void) {return 100;}
static int lk_call(const struct lk_request *q,struct lk_reply *r,int timeout) {
    rex_calls++;
    if(q->magic!=LK_MAGIC||q->action!=LK_STATUS||q->flags||q->argc||q->name[0]||timeout!=500)
        {rex_bad++;return -1;}
    if(!rex_available) {errno=ETIMEDOUT;return -1;}
    memset(r,0,sizeof(*r));r->magic=LK_MAGIC;
    if(rex_running) {
        r->jobs=1; /* members/pid=0 still denotes a live keeper job */
        if(rex_running==1) ext_job("target.sh",r->job[0].name);
        else if(rex_running==2) ext_job("other.sh",r->job[0].name);
        else strcpy(r->job[0].name,"target.sh");
    }
    return 0;
}
void rex_config(int available,int running) {rex_available=available;rex_running=running;}
void rex_reset(void) {
    assert(!rec_extension_admission_active);
    rex_available=1;rex_running=rex_calls=rex_bad=0;
    memset(&keeper_cached,0,sizeof(keeper_cached));memset(&keeper_last,0,sizeof(keeper_last));
    keeper_ever_ok=keeper_cached_ok=0;keeper_batch=1;keeper_cached_until=10000;
    if(mkdir(REX_POLICY_DIR,0755)) assert(errno==EEXIST);
    assert(!chmod(REX_POLICY_DIR,0755));
    assert(!unlink(REX_POLICY_DIR "/autostart")||errno==ENOENT);
    assert(!unlink(REX_POLICY_DIR "/.deploy.lock")||errno==ENOENT);
}
int rex_value(int key) {
    switch(key) {
    case 0:return rex_calls;case 1:return rex_bad;case 2:return keeper_ever_ok;
    case 3:return keeper_cached_ok;case 4:return !!rec_extension_admission_active;
    default:return -999;
    }
}
int rex_fixture(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *raw,size_t length,int preview,
        ctl_scoped_audit audit,ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        rec_extension_consume consume,void *ctx,struct rec_extension_handoff_receipt *receipt,
        int dynamic) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_extension_admission_loaded(scripts,parent,entry,name,revision,"fixture_rec",raw,length,
        preview,rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,
        consume,ctx,receipt,dynamic);
}
int rex_original(const char *name) {return rex_original_admission(name);}
void rex_job(const char *name,char job[40]) {ext_job(name,job);}
#ifdef REC_EXTENSION_ADMISSION_RUNNER
static int rex_native_consume(const struct rec_extension_handoff *v,void *ctx) {
    assert(!rah_check_view(v));memcpy(ctx,v->action,33);return 0;
}
static int rex_native_invoke(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *r,const char *raw,size_t size,ctl_scoped_audit audit,
        ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char action[33],int dynamic) {
    struct rec_extension_handoff_receipt receipt={77,77,77,77};char observed[33]={0};
    int rc=rex_fixture(scripts,parent,entry,name,r,raw,size,0,audit,gate,wake,locks,roots,chains,
        rex_native_consume,observed,&receipt,dynamic);
    if(!rc) {assert(receipt.entered&&!receipt.consumer_result&&!receipt.current_failed);
        memcpy(action,observed,33);}
    else assert(receipt.entered==77);
    assert(!rec_extension_admission_active&&!rec_extension_handoff_active&&!rec_unbind_active&&!rex_bad);
    return rc;
}
#include "admission-native.generated.h"
#endif
