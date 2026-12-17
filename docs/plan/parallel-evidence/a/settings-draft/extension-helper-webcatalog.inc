/* HOST ONLY. Original web88 readonly catalog, original helper settings lock,
 * original wake lock. External owner still proves ALL live/unrecorded duties. */
#ifndef LX06_EXTENSION_HELPER_WEBCATALOG_FIXTURE
#error "helper webcatalog composition is fixture-only"
#endif
struct rhm_dependencies {
    struct rhd_dependencies source;
    const char *wake_locks,*temporary,*persistent,*metadata;
};
struct rhm_work {
    const struct rhm_dependencies *deps;
    struct rhd_work *source;
    struct wake_mutation_scope *wake;
    struct web_writer_call *view;
    struct ctl_revision *shadow;
    rhf_owner_check owner;
    void *ctx;
    int dir,lock,selected,failed,checking;
};
static struct rhm_work *rhm_active;
static int rhm_meta_dir(void);
static int rhm_store(void *);
static int rhm_view_current(void);
#define ctl_writer_store rhm_store
#define web_writer_current rhm_view_current
#include "webcatalog-core.generated.h"
#undef web_writer_current
#undef ctl_writer_store
static int rhm_meta_dir(void) {
    struct rhm_work *w=rhm_active;
    if(!w||!w->view||web_active!=w->view||
       ctl_store_root_current(w->view->roots[2],w->view->dirs[2])) return -1;
    return fcntl(w->view->dirs[2],F_DUPFD_CLOEXEC,0);
}
static int rhm_store(void *scope) {
    struct rhm_work *w=rhm_active;
    return !w||scope!=w||!w->source||
        rhd_current(w->source,w->dir,w->lock,w->source->name)?-1:w->dir;
}
static int rhm_view_current(void) {
    struct rhm_work *w=rhm_active;
    if(!w||w->failed||!w->source||w->view!=web_active||
       rhm_store(w)<0||!w->wake||wake_mutation_current(w->wake)) return -1;
    for(int i=0;i<3;i++)
        if(ctl_store_root_current(w->view->roots[i],w->view->dirs[i])) return -1;
    /* The selected source is authoritative: persistent wins, temp fallback.
     * Also retain/recheck an unselected target copy, including its absence. */
    int other=1-w->selected;
    if(rhd_revision(w->view->dirs[other],w->source->name,w->shadow)) return -1;
    return w->view->catalog?web_catalog_current(w->view->catalog):0;
}
static int rhm_begin(struct rhm_work *w,int dir,int lock,const char *name) {
    w->source=rhd_active;w->dir=dir;w->lock=lock;
    if(!w->source||rhd_current(w->source,dir,lock,name)) return -1;
    const char *paths[]={w->deps->temporary,w->deps->persistent,w->deps->metadata};
    w->view=calloc(1,sizeof(*w->view));if(!w->view) return -1;
    for(int i=0;i<3;i++) w->view->dirs[i]=-1;
    w->view->scope=w;w->view->name=w->source->name;w->view->operation=1;
    for(int i=0;i<3;i++) {
        w->view->dirs[i]=open(paths[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(w->view->dirs[i]<0) return -1;
        w->view->roots[i]=ctl_path_root_open(paths[i],w->view->dirs[i]);
        if(!w->view->roots[i]) return -1;
    }
    struct stat a,b;
    if(fstat(w->view->dirs[0],&a)||fstat(w->view->dirs[1],&b)||
       (a.st_dev==b.st_dev&&a.st_ino==b.st_ino)) return -1;
    w->selected=!strcmp(w->deps->source.scripts,w->deps->persistent)?1:0;
    if(strcmp(w->deps->source.scripts,paths[w->selected])) return -1;
    if(fstat(w->source->dirs[1],&a)||fstat(w->view->dirs[w->selected],&b)||
       !ctl_store_identity(&a,&b)) return -1;
    int other=1-w->selected;
    if(!fstatat(w->view->dirs[other],name,&a,AT_SYMLINK_NOFOLLOW)) {
        if(!w->selected) return -1; /* temp cannot override persistent */
        w->shadow=ctl_capture(w->view->dirs[other],name);
        if(!w->shadow) return -1;
    } else if(errno!=ENOENT) return -1;
    w->view->length=w->source->script->size+(w->shadow?w->shadow->size:0);
    if(w->view->length>WC_BYTES) return -1;
    w->wake=wake_mutation_acquire(w->deps->source.wake,w->deps->wake_locks);
    if(!w->wake) return -1;
    web_active=w->view;
    return web_catalog_begin(w);
}
static int rhm_owner(int dir,int lock,const char *name,void *ctx) {
    struct rhm_work *w=rhm_active;
    if(!w||ctx!=w||w->checking||w->failed) {
        if(w) w->failed=1;
        return -1;
    }
    w->checking=1;
    if((!w->source&&rhm_begin(w,dir,lock,name))||
       rhm_view_current()||w->owner(dir,lock,name,w->ctx)||rhm_view_current()||w->failed) {
        w->checking=0;w->failed=1;return -1;
    }
    w->checking=0;return 0;
}
static int rhm_call(int argc,char **argv,const struct rhm_dependencies *deps,
        int (*original)(int,char **),rhf_owner_check owner,void *ctx) {
    if(rhm_active) {rhm_active->failed=1;return 2;}
    if(web_active||!deps||!deps->temporary||!deps->persistent||!deps->metadata||
       !deps->wake_locks||!owner||owner==rhm_owner||owner==rhd_owner||
       !original||!rhd_mutating(argc,argv)) return 2;
    struct rhm_work *w=calloc(1,sizeof(*w));if(!w) return 2;
    w->deps=deps;w->owner=owner;w->ctx=ctx;rhm_active=w;
    int rc=rhd_call(argc,argv,&deps->source,original,rhm_owner,w);
    /* Preserve the exact helper outcome, including committed/uncertain. */
    if(w->view) {
        web_catalog_release(w->view->catalog);
        for(int i=0;i<3;i++) {
            ctl_path_root_release(w->view->roots[i]);
            if(w->view->dirs[i]>=0) close(w->view->dirs[i]);
        }
        rki_wipe(w->view,sizeof(*w->view));free(w->view);
    }
    ctl_owner_release(w->shadow);wake_mutation_release(w->wake);
    web_active=NULL;rhm_active=NULL;rki_wipe(w,sizeof(*w));free(w);return rc;
}
