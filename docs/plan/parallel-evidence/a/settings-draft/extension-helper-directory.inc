/* HOST ONLY. Existing catalog + original wake mutation lock, under the
 * ORIGINAL helper settings lock. External owner remains mandatory for ALL
 * live/unrecorded duties. No parser, writer, retirement or production entry. */
#ifndef LX06_EXTENSION_HELPER_DIRECTORY_FIXTURE
#error "helper directory composition is fixture-only"
#endif
#include "ctl-catalog.inc"
#include "directory-web-reader.generated.h"
#include "ctl-wake-mutation.inc"
struct rhl_dependencies {
    struct rhd_dependencies source;
    const char *wake_locks; /* trusted canonical existing directory */
};
struct rhl_work {
    const struct rhl_dependencies *deps;
    struct ctl_catalog *catalog;
    struct wake_mutation_scope *wake;
    struct rhd_work *source;
    rhf_owner_check owner;
    void *ctx;
    int failed,checking;
};
static struct rhl_work *rhl_active;
static int rhl_current(struct rhl_work *w,int dir,int lock,const char *name) {
    if(!w||w!=rhl_active||w->failed||!w->source||w->source!=rhd_active||
       rhd_current(w->source,dir,lock,name)||!w->catalog||!w->wake||
       ctl_catalog_current(w->catalog)||wake_mutation_current(w->wake)) return -1;
    return 0;
}
static int rhl_owner(int dir,int lock,const char *name,void *ctx) {
    struct rhl_work *w=rhl_active;
    if(!w||ctx!=w||w->checking||w->failed) {
        if(w) w->failed=1;
        return -1;
    }
    w->checking=1;
    if(!w->source) {
        w->source=rhd_active;
        if(!w->source||rhd_current(w->source,dir,lock,name)) goto bad;
        /* Lock order settings -> original wake mutation; nonblocking. No
         * directory/lock bootstrap. Hold until the exact helper return. */
        w->wake=wake_mutation_acquire(w->deps->source.wake,w->deps->wake_locks);
        if(!w->wake) goto bad;
        struct ctl_owner_edit scope={0};
        scope.scripts=w->source->dirs[1];scope.store=dir;scope.lock=lock;
        scope.scripts_parent=-1;scope.scope_active=1;scope.name=name;
        scope.store_root=w->source->roots[0];scope.scripts_root=w->source->roots[1];
        /* Existing flat managed catalog: count/budget failure refuses whole
         * call. Target bytes count in the SAME 2MiB retained-script budget. */
        w->catalog=ctl_catalog_acquire_impl(&scope,w->source->script->size);
        if(!w->catalog) goto bad;
    }
    if(rhl_current(w,dir,lock,name)||w->owner(dir,lock,name,w->ctx)||
       rhl_current(w,dir,lock,name)||w->failed) goto bad;
    w->checking=0;return 0;
bad:
    w->checking=0;w->failed=1;return -1;
}
/* Private synchronous composition. No post-commit recheck, retry, source
 * advancement or success promotion. Original helper owns exact outcome. */
static int rhl_call(int argc,char **argv,const struct rhl_dependencies *deps,
        int (*original)(int,char **),rhf_owner_check owner,void *ctx) {
    if(rhl_active) {rhl_active->failed=1;return 2;}
    if(!deps||!deps->wake_locks||!owner||owner==rhl_owner||owner==rhd_owner||
       !original||!rhd_mutating(argc,argv)) return 2;
    struct rhl_work *w=calloc(1,sizeof(*w));if(!w) return 2;
    w->deps=deps;w->owner=owner;w->ctx=ctx;rhl_active=w;
    int rc=rhd_call(argc,argv,&deps->source,original,rhl_owner,w);
    /* Original release closes duplicates without LOCK_UN. The original
     * helper closes its own lock; these do not create a second lock file. */
    ctl_catalog_release(w->catalog);wake_mutation_release(w->wake);
    rhl_active=NULL;rki_wipe(w,sizeof(*w));free(w);return rc;
}
