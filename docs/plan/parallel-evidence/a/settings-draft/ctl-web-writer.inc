/* T21/T24 HOST FIXTURE ONLY. Include after ctl-owner, ctl-writer,
 * ctl-bootstrap and web-writers.generated.h. No handler registration.
 * User-uninstall/log/tree/resident/wake/bind operations stay outside.
 * Original upload legacy/keeper admission has an explicit host-only opt-in.
 * Owner MUST finish preparation and re-audit under the borrowed scope. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "web writer adapter is fixture-only"
#endif
#ifdef LX06_UPLOAD_MARKER_FIXTURE
#include "ctl-web-upload-marker.inc"
#endif
typedef int (*web_writer_review)(void *scope,int operation,const char *name,
                                 const unsigned char *data,size_t length,void *ctx);
#ifdef LX06_WEB_DECLARATION_CATALOG_FIXTURE
struct web_declaration_catalog;
static int web_catalog_current(const struct web_declaration_catalog *);
static void web_catalog_release(struct web_declaration_catalog *);
static void web_catalog_renamed(int,const char *);
#endif
struct web_writer_call {
    int operation;
    const char *name;
    const unsigned char *data;
    size_t length;
    web_writer_review review;
    void *review_ctx;
    ctl_owner_gate gate;
    void *gate_ctx;
    void *scope;
    int dirs[3];
    struct ctl_store_root *roots[3];
#ifdef LX06_WEB_DECLARATION_CATALOG_FIXTURE
    struct web_declaration_catalog *catalog;
    int catalog_acquiring;
#endif
};
/* Synchronous webd-style fixture only; never a global production owner. */
static struct web_writer_call *web_active;
#ifdef LX06_WEB_REVIEW_BUNDLE_FIXTURE
struct web_review_bundle;
static struct web_review_bundle *web_bundle;
static int web_review_bundle_current(void);
static int web_review_bundle_ready(void);
static void web_review_bundle_end(int);
#endif
#ifdef LX06_UPLOAD_PLAN_FIXTURE
static int web_upload_plan_ready(void *,const char *,const unsigned char *,size_t);
static int web_upload_plan_mutation_current(void) {
    struct web_writer_call *c=web_active;
    return !c||(c->operation==1&&web_upload_plan_ready(c->scope,c->name,c->data,c->length))?-1:0;
}
#endif
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
/* Private observation captured under the original writer scope. It does not
 * grant execution; a real external owner must validate and serialize it. */
struct web_upload_commit { struct stat file; int valid; };
static struct web_upload_commit web_upload_last_commit;
#endif
#ifdef LX06_UPLOAD_BACKUP_FIXTURE
static int upload_backup_current(void);
#endif
static int web_writer_current(void) {
    struct web_writer_call *c=web_active;
    if(!c||ctl_writer_current(c->scope)) { errno=ESTALE; return -1; }
    if(c->gate&&c->gate(c->gate_ctx)) { errno=ECANCELED; return -1; }
    if(ctl_writer_current(c->scope)) { errno=ESTALE; return -1; }
    for(size_t i=0;i<3;i++)
        if(ctl_store_root_current(c->roots[i],c->dirs[i])) { errno=ESTALE; return -1; }
#ifdef LX06_WEB_REVIEW_BUNDLE_FIXTURE
    if(web_review_bundle_current()) { errno=ESTALE; return -1; }
#endif
#ifdef LX06_WEB_DECLARATION_CATALOG_FIXTURE
    if(c->catalog&&web_catalog_current(c->catalog)) { errno=ESTALE; return -1; }
#endif
#ifdef LX06_UPLOAD_BACKUP_FIXTURE
    if(upload_backup_current()) { errno=ESTALE;return -1; }
#endif
    return 0;
}
#ifdef LX06_UPLOAD_ADMISSION_FIXTURE
#include "web-upload-admission.generated.h"
/* Observations are fixture-local, not a product response or lease. */
static unsigned upload_admission_passes;
static int upload_admission_status,upload_admission_errno;
static const char *upload_admission_error;
static int web_upload_admission(void) {
    if(!web_active||web_active->operation!=1||web_writer_current()) return -1;
    upload_admission_passes++;
    upload_admission_status=upload_admission_errno=0;upload_admission_error=NULL;
    int rc=upload_original_admission(web_active->name,&upload_admission_status,&upload_admission_error);
    if(rc) { upload_admission_errno=errno;return rc; }
    return web_writer_current();
}
#endif
static int web_guarded_renameat(int a,const char *from,int b,const char *to) {
    if(web_writer_current()) return -1;
#ifdef LX06_WEB_REVIEW_BUNDLE_FIXTURE
    if(web_review_bundle_ready()) return -1;
#endif
#ifdef LX06_UPLOAD_PLAN_FIXTURE
    if(web_upload_plan_mutation_current()) return -1;
#endif
    int rc=renameat(a,from,b,to);
#ifdef LX06_WEB_DECLARATION_CATALOG_FIXTURE
    if(!rc) web_catalog_renamed(b,to);
#endif
    return rc;
}
static int web_guarded_unlinkat(int dir,const char *name,int flags) {
    if(web_writer_current()) return -1;
#ifdef LX06_WEB_REVIEW_BUNDLE_FIXTURE
    if(web_review_bundle_ready()) return -1;
#endif
#ifdef LX06_UPLOAD_PLAN_FIXTURE
    if(web_upload_plan_mutation_current()) return -1;
#endif
    return unlinkat(dir,name,flags);
}
/* Optional native effective view for the REQUIRED owner review. Reuses the
 * existing parser/overlay/public projection on the exact normalized upload
 * and CURRENT record under the borrowed original lock; no recursive acquire.
 * No view survives as a commit credential. Output unchanged on refusal. */
int web_writer_candidate_view(void *scope,char out[CFG_BYTES+1]) {
    struct web_writer_call *c=web_active;
    if(!c||scope!=c->scope||!out||c->operation!=1||web_writer_current()) return -1;
    struct web_candidate {
        struct cfg defaults,effective;
        struct ctl_map map;
        char current[CFG_BYTES+1],public_json[CFG_BYTES+1];
    } *candidate=calloc(1,sizeof(*candidate));
    if(!candidate) return -1;
    int rc=-1,store=ctl_writer_store(scope);
    if(store<0||cfg_parse((const char *)c->data,c->length,&candidate->defaults)||
       cfg_store_read(store,c->name,candidate->current)<0||
       ctl_stored_map(candidate->current,&candidate->map)||
       ctl_effective(&candidate->defaults,&candidate->map,&candidate->effective)||
       ctl_public(&candidate->effective,&candidate->map,candidate->public_json)||
       web_writer_current()) goto done;
    strcpy(out,candidate->public_json); rc=0;
done:
    { volatile unsigned char *p=(volatile unsigned char *)candidate;
      for(size_t i=0;i<sizeof(*candidate);i++) p[i]=0; }
    free(candidate); return rc;
}
static int web_writer_mutate(void *scope,void *ctx) {
    struct web_writer_call *c=ctx;
    const char *paths[]={APPDIR,APPPERSIST,WEB_META_DIR};
    const mode_t modes[]={0700,0755,0755};
    int result=-1;
#ifdef LX06_UPLOAD_BACKUP_FIXTURE
    struct upload_backup_scope backup={.fds={-1,-1}};
#endif
    c->scope=scope;
    for(size_t i=0;i<3;i++) {
        c->dirs[i]=app_trusted_dir(paths[i],modes[i],0);
        if(c->dirs[i]<0) goto done;
        c->roots[i]=ctl_path_root_open(paths[i],c->dirs[i]);
        if(!c->roots[i]) goto done;
    }
    web_active=c;
    if(web_writer_current()) goto done;
#ifdef LX06_UPLOAD_BACKUP_FIXTURE
    if(c->operation==1&&upload_backup_begin(&backup,c->name)) goto done;
#endif
#ifdef LX06_UPLOAD_ADMISSION_FIXTURE
    if(c->operation==1&&web_upload_admission()) goto done;
#endif
    if(c->review(scope,c->operation,c->name,c->data,c->length,c->review_ctx)||
       web_writer_current()) goto done;
#ifdef LX06_WEB_REVIEW_BUNDLE_FIXTURE
    if(web_review_bundle_ready()) goto done;
#endif
#ifdef LX06_UPLOAD_PLAN_FIXTURE
    if(c->operation==1&&web_upload_plan_ready(scope,c->name,c->data,c->length)) goto done;
#endif
#ifdef LX06_UPLOAD_ADMISSION_FIXTURE
    /* Required owner review may call external dependencies. Re-read original
     * legacy/forced keeper status after it; no stale approval crosses it. */
    if(c->operation==1&&web_upload_admission()) goto done;
#endif
    if(c->operation==1) {
        /* Original h_apps_upload managed order. Buffer is the original
         * app_upload_crstrip result consumed by the required fresh audit. */
        if(app_atomic(c->dirs[0],c->name,(const char *)c->data,c->length,0755)||
           app_copy_from_tmp(c->dirs[1],c->name,c->length)||
           appmeta_append(c->name)||app_remove_at(APPDIR,0700,c->name)) goto done;
    } else {
        /* Managed candidate removal + final metadata RMW. Original external
         * cleanup/log/tree work is excluded; no recursion/helper under lock.
         * This slice does not implement the whole uninstall handler. */
        if(app_remove_at(APPDIR,0700,c->name)||app_remove_at(APPPERSIST,0755,c->name)||
           appmeta_remove(c->name)) goto done;
    }
    result=0;
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    if(c->operation==1) {
        struct stat st;
        if(!fstatat(c->dirs[1],c->name,&st,AT_SYMLINK_NOFOLLOW)&&
           S_ISREG(st.st_mode)&&st.st_nlink==1&&st.st_size==(off_t)c->length)
            web_upload_last_commit=(struct web_upload_commit){.file=st,.valid=1};
        /* Failure only denies optional execution, never rewrites the save. */
    }
#endif
done: {
    int saved=errno;
#ifdef LX06_UPLOAD_BACKUP_FIXTURE
    upload_backup_end(&backup);
#endif
#ifdef LX06_WEB_DECLARATION_CATALOG_FIXTURE
    web_catalog_release(c->catalog); c->catalog=NULL;
#endif
#ifdef LX06_WEB_REVIEW_BUNDLE_FIXTURE
    web_review_bundle_end(result);
#endif
    web_active=NULL;
    for(size_t i=0;i<3;i++) {
        ctl_path_root_release(c->roots[i]); c->roots[i]=NULL;
        if(c->dirs[i]>=0) close(c->dirs[i]);
        c->dirs[i]=-1;
    }
    errno=saved;
    return result;
  }
}
/* Private API: op 1 upload, 2 remove managed candidates/meta. Mandatory fresh
 * review is a consumer hook, NOT a second matcher/caps/keeper implementation.
 * 0 means callback ran; *result is original managed outcome, possibly partial.
 * Nonzero means no managed callback ran; *result unchanged. No auto retry or
 * rollback. Bootstrap may leave shared empty nodes; failures need reread.
 * Do not cancel after final commit or turn fsync uncertainty into no-change. */
int web_writer_run(int operation,const char *name,const unsigned char *data,size_t length,
                   web_writer_review review,void *review_ctx,ctl_owner_gate gate,
                   void *gate_ctx,int *result) {
    if(web_active||!name||!app_name_safe(name)||!review||!result||
       (operation!=1&&operation!=2)||(operation==1&&(!data||!length))) return -1;
#ifdef LX06_UPLOAD_MARKER_FIXTURE
    if(upload_marker_active) return -1;
#endif
    if(gate&&gate(gate_ctx)) return -2;
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    if(operation==1) memset(&web_upload_last_commit,0,sizeof(web_upload_last_commit));
#endif
    struct web_writer_call c={.operation=operation,.name=name,.data=data,.length=length,
        .review=review,.review_ctx=review_ctx,.gate=gate,.gate_ctx=gate_ctx,.dirs={-1,-1,-1}};
    unsigned char *normalized=NULL;
    if(operation==1) {
        normalized=app_upload_crstrip(data,length,&c.length);
        if(!normalized) return -1;
        c.data=normalized;
    }
    int rc=-1;
#ifdef LX06_UPLOAD_MARKER_FIXTURE
    struct upload_marker_call marker;
    struct upload_marker_state marker_state;
    if(upload_marker_begin(&marker,&marker_state,name,gate,gate_ctx)) goto marker_done;
    c.gate=upload_marker_gate;c.gate_ctx=&marker;
    gate=upload_marker_gate;gate_ctx=&marker;
#endif
    /* Fixed original lock ordering: deploy management -> settings. Never
     * steal/resume an existing deploy marker, including the same name. */
    if(deploy_lock_take(name)) goto done;
    rc=ctl_store_prepare(gate,gate_ctx);
    if(!rc) rc=ctl_writer_run(web_writer_mutate,&c,gate,gate_ctx,result);
    { int saved=errno;
#ifdef LX06_UPLOAD_MARKER_FIXTURE
      upload_marker_deploy_release(name);
#else
      deploy_lock_release(name);
#endif
      errno=saved; }
done:
#ifdef LX06_UPLOAD_MARKER_FIXTURE
marker_done:
    upload_marker_end(&marker);
#endif
    if(normalized&&normalized!=data) free(normalized);
    return rc;
}
