/* T21/T24 HOST FIXTURE ONLY. Original uninstall owner, no HTTP registration.
 * Include after ctl-web-writer/request, before the generated uninstall owner.
 * External owner hooks are supplied by the host; never execute user scripts.
 * Synchronous, single owner. No recursive event loop, rollback or auto retry. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "uninstall owner adapter is fixture-only"
#endif
struct web_uninstall_call {
    struct ctl_http_request *request;
    const char *name;
    web_writer_review review;
    void *review_ctx;
    struct ctl_store_root *roots[4];
    int dirs[4];
    const char *remove_dir,*remove_name;
    mode_t remove_mode;
    int finalizing,settings_removed,settings_sync_failed;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    struct uninstall_path_scope *paths;
#endif
};
static struct web_uninstall_call *uninstall_active;
#ifdef LX06_RECOGNITION_UNINSTALL_FIXTURE
static int rec_uninstall_begin(void *,struct web_uninstall_call *);
static int rec_uninstall_gate(void *);
static void rec_uninstall_end(void);
static int rec_uninstall_forget_unlink(int,const char *,int);
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
static int rec_uninstall_binding_finalize(void);
static int rec_uninstall_binding_release_failed(void);
#endif
#endif
static int uninstall_original_forget(int dir,const char *name);
static int uninstall_external_remove_at(const char *dir,mode_t mode,const char *name);
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
static int uninstall_paths_current(struct web_uninstall_call *);
static int uninstall_paths_dir(const char *,mode_t,int);
static int uninstall_paths_tree(int,const char *,unsigned,unsigned *);
static int uninstall_paths_unlinkat(int,const char *,int);
static void uninstall_paths_deploy_release(const char *);
#endif
static int uninstall_settings_fsync(int dir) {
    uninstall_active->settings_removed=1;
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    int rc=uninstall_report_sync(dir,1);
#else
    int rc=fsync(dir);
#endif
    if(rc) uninstall_active->settings_sync_failed=1;
    return rc;
}
static int uninstall_checkpoint(void) {
    struct web_uninstall_call *c=uninstall_active;
    if(!c||ctl_http_request_gate(c->request)) { errno=ECANCELED; return -1; }
    for(size_t i=0;i<4;i++)
        if(ctl_store_root_current(c->roots[i],c->dirs[i])) { errno=ESTALE; return -1; }
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    if(uninstall_paths_current(c)) { errno=ESTALE; return -1; }
#endif
    return 0;
}
/* Recursive private management-tree cleanup never holds the settings lock.
 * Original tree limits/no-follow/order retained; cancellation may be partial. */
static int uninstall_tree_unlinkat(int dir,const char *name,int flags) {
    if(uninstall_checkpoint()) return -1;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    int rc=uninstall_paths_unlinkat(dir,name,flags);
#else
    int rc=unlinkat(dir,name,flags);
#endif
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    return uninstall_report_unlinked(rc,0);
#else
    return rc;
#endif
}
static int uninstall_declared_cleanup(const char *script) {
    if(uninstall_checkpoint()) return -1;
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    int previous=uninstall_report_enter(DR_CLEANUP);
    uninstall_report_active->trace.cleanup_attempted=1;
    int rc=app_declared_uninstall(script);
    uninstall_report_active->trace.cleanup_result=rc;
    (void)uninstall_report_leave(previous,rc<0?-1:0);
    return rc;
#else
    return app_declared_uninstall(script);
#endif
}
static int uninstall_scoped(void *scope,void *ctx) {
    struct web_uninstall_call *c=ctx;
    if(uninstall_checkpoint()||ctl_writer_current(scope)) return -1;
#ifdef LX06_RECOGNITION_UNINSTALL_FIXTURE
    if(rec_uninstall_begin(scope,c)) return -1;
#endif
    int rc=-1;
    if(c->review(scope,2,c->name,NULL,0,c->review_ctx)||
       uninstall_checkpoint()||ctl_writer_current(scope)) goto done;
    /* Reuse original web guarded unlink/rename checks with this borrowed lock.
     * No nested writer_run or recursive settings helper under the shared lock. */
    struct web_writer_call writer={.scope=scope,.gate=ctl_http_request_gate,
                                   .gate_ctx=c->request};
#ifdef LX06_RECOGNITION_UNINSTALL_FIXTURE
    writer.gate=rec_uninstall_gate;
#endif
    for(size_t i=0;i<3;i++) { writer.dirs[i]=c->dirs[i]; writer.roots[i]=c->roots[i]; }
    web_active=&writer;
    if(c->finalizing) {
        int store=ctl_writer_store(scope);
        /* Existing helper forget operation: unlink -> best-effort fsync.
         * The helper CLI requires the script still exist; use its operation
         * under the borrowed original lock after scripts have been removed.
         * Record unconfirmed sync separately; do not claim durable absence. */
        if(store<0||web_writer_current()) goto done;
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
        int previous=uninstall_report_enter(DR_SETTINGS);
        int forget=uninstall_report_leave(previous,uninstall_original_forget(store,c->name));
        if(forget) goto done;
#else
        if(uninstall_original_forget(store,c->name)) goto done;
#endif
        if(web_writer_current()) goto done;
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
        if(rec_uninstall_binding_finalize()) goto done;
#endif
        rc=appmeta_remove(c->name); /* Original last mandatory managed step. */
    } else rc=app_remove_at(c->remove_dir,c->remove_mode,c->remove_name);
done:
    web_active=NULL;
#ifdef LX06_RECOGNITION_UNINSTALL_FIXTURE
    rec_uninstall_end();
#ifdef LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE
    if(rec_uninstall_binding_release_failed()) rc=-1;
#endif
#endif
    return rc;
}
static int uninstall_locked_step(void) {
    int result=-1;
    int rc=ctl_writer_run(uninstall_scoped,uninstall_active,ctl_http_request_gate,
                          uninstall_active->request,&result);
    return rc? -1:result;
}
static int uninstall_remove_at(const char *dir,mode_t mode,const char *name) {
    if(uninstall_checkpoint()) return -1;
    /* Logs stay outside settings scope; APPDIR legacy status files join it. */
    if(strcmp(dir,APPDIR)&&strcmp(dir,APPPERSIST)) return uninstall_external_remove_at(dir,mode,name);
    uninstall_active->remove_dir=dir; uninstall_active->remove_mode=mode;
    uninstall_active->remove_name=name; uninstall_active->finalizing=0;
    return uninstall_locked_step();
}
static int uninstall_finalize(const char *name) {
    if(uninstall_checkpoint()||strcmp(name,uninstall_active->name)) return -1;
    uninstall_active->finalizing=1;
    return uninstall_locked_step();
}
#include "web-uninstall.generated.h"
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
#include "ctl-web-uninstall-paths.inc"
#endif
/* Output flags describe observed progress, not rollback or durable success.
 * Handler response remains the original owner's result (host captures it).
 * Valid attempts consume request start exactly once and always finish after
 * original deploy cleanup. Reentrant/invalid calls leave request untouched. */
static int web_uninstall_request_run_body_fd(struct ctl_http_request *request,int response_fd,const char *name,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed) {
    if(uninstall_active||web_active||!name||!body||!app_name_safe(name)||!review||
       !removed||!sync_failed||removed==sync_failed) return CTL_REQUEST_CONTROL;
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    if(uninstall_report_active) return CTL_REQUEST_CONTROL;
#endif
    int rc=ctl_http_request_start(request);
    if(rc==CTL_REQUEST_USED) return rc;
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    struct uninstall_report_scope report={.phase=-1};
    memset(&uninstall_report_last,0,sizeof(uninstall_report_last));
#endif
    if(rc) {
        ctl_http_request_finish(request);
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
        uninstall_report_last.request_result=rc;
#endif
        return rc;
    }
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    uninstall_paths_last_release_refused=0;
#endif
    struct web_uninstall_call c={.request=request,.review=review,.review_ctx=review_ctx,
                                 .dirs={-1,-1,-1,-1}};
    char owned_name[65],holder[128];
    strcpy(owned_name,name); c.name=owned_name;
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    uninstall_report_name=owned_name;
    uninstall_report_active=&report;
#endif
    const char *paths[]={APPDIR,APPPERSIST,WEB_META_DIR,LX06_SETTINGS_DIR};
    const mode_t modes[]={0700,0755,0755,0700};
    rc=-1;
    /* No same-name marker adoption by a fresh isolated request. A later
     * owner must explicitly reread/reconcile; this adapter never retries. */
    if(deploy_lock_active(holder,sizeof(holder))) { errno=EBUSY; goto done; }
    if(ctl_store_prepare(ctl_http_request_gate,request)) goto done;
    for(size_t i=0;i<4;i++) {
        c.dirs[i]=app_trusted_dir(paths[i],modes[i],0);
        if(c.dirs[i]<0) goto done;
        c.roots[i]=ctl_path_root_open(paths[i],c.dirs[i]);
        if(!c.roots[i]) goto done;
    }
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    if(uninstall_paths_open(&c)) goto done;
#endif
    /* Preparation calls owner gates. Re-read using the SAME parser before
     * entering the handler so a changed borrowed body cannot target a name
     * different from the fixed name supplied to each managed review. */
    char checked_name[65];
    if(app_json_str(body,"name",checked_name,sizeof(checked_name))||
       strcmp(checked_name,owned_name)) { errno=EINVAL;goto done; }
    uninstall_active=&c;
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    report.trace.owner_entered=1;
#endif
    h_apps_uninstall(response_fd,body); /* Borrowed fd; response remains the original owner's. */
    uninstall_active=NULL;
    *removed=c.settings_removed; *sync_failed=c.settings_sync_failed;
    rc=0;
done: {
    int saved=errno;
#ifdef LX06_UNINSTALL_PATHS_FIXTURE
    uninstall_paths_close(&c);
#endif
    for(size_t i=0;i<4;i++) {
        ctl_path_root_release(c.roots[i]);
        if(c.dirs[i]>=0) close(c.dirs[i]);
    }
    ctl_http_request_finish(request);
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    report.trace.request_result=rc;
    report.trace.marker_refused=uninstall_paths_last_release_refused;
    uninstall_report_active=NULL;uninstall_report_name=NULL;
    uninstall_report_last=report.trace;
#endif
    errno=saved;
    return rc;
  }
}
static int web_uninstall_request_run_body(struct ctl_http_request *request,const char *name,const char *body,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed) {
    return web_uninstall_request_run_body_fd(request,-1,name,body,review,review_ctx,removed,sync_failed);
}
/* Compatibility entry for existing name-only host fixtures. Their explicit
 * parser shim accepts a name; the HTTP fixture uses the original JSON parser
 * and passes its actual borrowed body to the same owner operation above. */
int web_uninstall_request_run(struct ctl_http_request *request,const char *name,
        web_writer_review review,void *review_ctx,int *removed,int *sync_failed) {
    return web_uninstall_request_run_body(request,name,name,review,review_ctx,removed,sync_failed);
}
