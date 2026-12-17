/* HOST ONLY. Complete named source/catalog -> SAME generated settings store.
 * Existing source/catalog readers and settings->wake lock order only. */
#ifndef LX06_GENERATED_SETTINGS_NAMED_FIXTURE
#error "named generated settings is fixture-only"
#endif
#include "directory-web-reader.generated.h"
#include "extension-helper-source.inc"
#include "ctl-wake-mutation.inc"
#include "extension-helper-webcatalog.inc"

struct gsn_request {
    const struct rhm_dependencies *dependencies;
    const char *script,*field,*policy;
    enum gs_operation operation;
    const struct gs_expected *expected;
    rec_resolve_prompt resolve;
    rec_model_ready ready;
    rhf_owner_check owner;
    void *ctx;
};
struct gsn_work {
    const struct gsn_request *request;
    int dir,lock,entered,result;
};
static struct gsn_work *gsn_active;
static int gsn_resolve(void *opaque,int scope,const char *connection,const char *prompt,
        char out[CFG_BYTES+1]) {
    struct gsn_work *w=opaque;
    return w->request->resolve(w->request->ctx,scope,connection,prompt,out);
}
static int gsn_ready(void *opaque,int scope,const struct rec_channel *channel) {
    struct gsn_work *w=opaque;
    return w->request->ready(w->request->ctx,scope,channel);
}
static int gsn_guard(void *opaque) {
    struct gsn_work *w=opaque;
    if(!w||w!=gsn_active||!rhd_active||!rhf_owner) return -1;
    return rhf_owner(w->dir,w->lock,rhd_active->name,rhf_owner_ctx);
}
/* rhm_call installs the original source owner before this adapter is entered.
 * The rkm gate invokes it under the SAME settings lock, before parsing and
 * at the original final store check (after file fsync, before rename). */
static int gsn_original(int argc,char **argv) {
    struct gsn_work *w=gsn_active;
    if(!w||!rhd_active||argc!=3||strcmp(argv[2],w->request->script)) return 2;
    const struct gsn_request *q=w->request;
    int fd=-1;
    w->dir=cfg_store_open(0);
    if(w->dir<0) goto done;
    /* No bootstrap. This participant requires the existing original lock. */
    w->lock=openat(w->dir,".lock",O_WRONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(w->lock<0||cfg_store_lock_valid(w->dir,w->lock)) goto done;
    fd=ctl_revision_open(rhd_active->dirs[1],rhd_active->name,rhd_active->script);
    if(fd<0) goto done;
    w->entered=1;
    w->result=gs_save_locked(w->dir,w->lock,rhd_active->name,fd,q->field,
        q->operation,q->policy,q->expected,q->resolve?gsn_resolve:NULL,
        q->ready?gsn_ready:NULL,gsn_guard,w);
done:
    if(fd>=0) close(fd);
    if(w->lock>=0) close(w->lock);
    if(w->dir>=0) close(w->dir);
    w->lock=w->dir=-1;
    return 0; /* exact store outcome is retained separately, never remapped */
}
/* Trusted, serialized, immutable request and expected arrays for this entire
 * synchronous call. External owner proves permissions/ALL live duties, not
 * just catalog identity. No launch or automatic retirement is performed.
 * -1 refusal/error, 0 original commit/no-op, 1 original durability uncertain.
 * No post-commit guard, retry, readback or cancellation-based reclassification.
 * Existing full reader admits <=64KiB TOTAL script bytes in this host slice;
 * no header truncation or attempt to interpret a larger executable here. */
static int gsn_save(const struct gsn_request *q) {
    if(gsn_active) {
        if(rhm_active) rhm_active->failed=1;
        if(rhd_active) rhd_active->failed=1;
        return -1;
    }
    if(!q||!q->dependencies||!q->script||!q->field||!q->policy||!q->expected||
       !q->owner||q->operation<GS_POLICY||q->operation>GS_REUPLOAD) return -1;
    struct gsn_work w={.request=q,.dir=-1,.lock=-1,.result=-1};
    char *args[]={"generated-settings-named",
        q->operation==GS_CTL_SAVE?"ctl-save":q->operation==GS_CTL_RESTORE?"ctl-restore":"save",
        (char *)q->script,NULL};
    gsn_active=&w;
    int rc=rhm_call(3,args,q->dependencies,gsn_original,q->owner,q->ctx);
    gsn_active=NULL;
    int result=!rc&&w.entered?w.result:-1;
    rki_wipe(&w,sizeof(w));return result;
}
