/* HOST ONLY / PROVISIONAL(P-20261113-2110-A/2205-A).
 * Original run participant. No production owner binding or retirement. */
#ifndef LX06_EXTENSION_HELPER_RUN_FIXTURE
#error "helper run integration is fixture-only"
#endif
struct rhr_work {
    struct rhf_work owner;
    char **argv;
};
static int rhr_execute(const struct rkm_view *view,void *opaque) {
    struct rhr_work *w=opaque;
    if(view->operation!=RKM_RUN||strcmp(view->script,w->owner.name)||
       view->current(view)||read_stored(w->owner.dir,w->owner.name)<0||
       view->current(view)) return 2;
    /* The materializer inserts the ORIGINAL environment projection and exec.
     * Recheck after that projection, immediately before the original execvp.
     * On success exec closes the original CLOEXEC directory and lock; on any
     * return the caller closes both and rkm_run wipes its borrowed record. */
    /* ORIGINAL_RUN_BODY */
}
static int rhr_run(int dir,int lock,const char *name,char **argv) {
    if(!rhf_owner||dir<0||lock<0||!name||!settings_name(name)||!argv||!argv[0]) return 2;
    char *record=calloc(1,CFG_BYTES+1);if(!record) return 2;
    int rc=2;
    if(cfg_store_lock_valid(dir,lock)) goto done;
    int present=cfg_store_read(dir,name,record);if(present<0) goto done;
    struct rhr_work work={{dir,lock,name,rhf_owner,rhf_owner_ctx},argv};
    struct rkm_source source={dir,lock,present,name,record,rhf_guard,&work.owner};
    struct rkm_receipt receipt={0};
    if(!rkm_run(&source,RKM_RUN,rhr_execute,&work,&receipt)&&receipt.entered)
        rc=receipt.result;
done:
    rki_wipe(record,CFG_BYTES+1);free(record);return rc;
}
