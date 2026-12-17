/* HOST ONLY / PROVISIONAL(P-20261113-2110-A/2205-A).
 * Original helper forget participant. No retirement or production binding. */
#ifndef LX06_EXTENSION_HELPER_FORGET_FIXTURE
#error "helper forget integration is fixture-only"
#endif
/* Mandatory trusted original-owner seam, bound by the containing TU only.
 * It covers roots/script/cancellation and ALL live or unrecorded responsibility.
 * No CLI, environment, deadline or absent-record test can supply that authority. */
typedef int (*rhf_owner_check)(int,int,const char *,void *);
static rhf_owner_check rhf_owner;
static void *rhf_owner_ctx;
struct rhf_work { int dir,lock;const char *name;rhf_owner_check owner;void *ctx; };
static int rhf_guard(void *opaque) {
    struct rhf_work *w=opaque;
    if(!w->owner||w->owner!=rhf_owner||w->ctx!=rhf_owner_ctx) return -1;
    int rc=w->owner(w->dir,w->lock,w->name,w->ctx);
    return rc||w->owner!=rhf_owner||w->ctx!=rhf_owner_ctx?-1:0;
}
static int rhf_unlink(const struct rkm_view *view,void *opaque) {
    struct rhf_work *w=opaque;
    if(view->operation!=RKM_FORGET||strcmp(view->script,w->name)||view->current(view)) return -1;
    /* The original deletion, while retaining the ORIGINAL lock and directory.
     * No fresh lookup can turn pending into a retirement or replay permit. */
    char file[80];snprintf(file,sizeof(file),"%s.json",view->script);
    if(unlinkat(w->dir,file,0)) return errno==ENOENT?0:-1;
    /* Already unlinked: directory-fsync failure is uncertainty, NOT refusal. */
    return fsync(w->dir)?1:0;
}
/* 0=removed/already absent; 1=removed, durability uncertain; -1=refused/error.
 * Missing directory is deliberately refused: no original lock can be borrowed.
 * The caller closes its own descriptors and preserves the exact outcome. */
static int rhf_forget(int dir,int lock,const char *name) {
    if(!rhf_owner||dir<0||lock<0||!name||!settings_name(name)) {errno=EPERM;return -1;}
    char *record=calloc(1,CFG_BYTES+1);if(!record) return -1;
    int rc=-1;
    if(cfg_store_lock_valid(dir,lock)) goto done;
    int present=cfg_store_read(dir,name,record);if(present<0) goto done;
    struct rhf_work work={dir,lock,name,rhf_owner,rhf_owner_ctx};
    struct rkm_source source={dir,lock,present,name,record,rhf_guard,&work};
    struct rkm_receipt receipt={0};
    if(!rkm_run(&source,RKM_FORGET,rhf_unlink,&work,&receipt)&&receipt.entered)
        rc=receipt.result;
done:
    rki_wipe(record,CFG_BYTES+1);free(record);return rc;
}
