/* HOST ONLY / PROVISIONAL(P-20261113-2110-A/2205-A).
 * CTL edits borrow the original record/lock/writer. No production binding. */
#ifndef LX06_EXTENSION_HELPER_CTL_FIXTURE
#error "helper CTL integration is fixture-only"
#endif
static int rhctl_bound(void) { return rhf_owner!=NULL; }
struct rhctl_work {
    struct rhf_work owner;
    const char *expected;
    struct ctl_edit *edit;
    const struct rkm_view *view;
};
static int rhctl_current(void *opaque) {
    struct rhctl_work *w=opaque;
    return !w->view?-1:w->view->current(w->view);
}
static int rhctl_edit(const char *current,char next[CFG_BYTES+1],void *opaque) {
    struct rhctl_work *w=opaque;
    if(strcmp(current,w->expected)||rhctl_current(w)) return -1;
    /* Original merge owns targeted restore, order, dormant keys, effective
     * view validation and the complete encoded 8192B record budget. */
    return ctl_edit_record(current,next,w->edit);
}
static int rhctl_commit(const struct rkm_view *view,void *opaque) {
    struct rhctl_work *w=opaque;
    int operation=w->edit->restoring?RKM_CTL_RESTORE:RKM_CTL_SAVE;
    if(view->operation!=operation||strcmp(view->script,w->owner.name)||view->current(view)) return -1;
    w->view=view;
    int rc=cfg_store_guarded_locked(w->owner.dir,w->owner.lock,w->owner.name,
                                   rhctl_edit,rhctl_current,w);
    w->view=NULL;return rc;
}
/* -1=refused/error; 0=committed/no-op; 1=renamed, durability uncertain.
 * No post-commit recheck, retry, recovery or inferred retirement. */
static int rhctl_mutate(int dir,const char *name,struct ctl_edit *edit) {
    SETTINGS_STAT st;
    if(!rhf_owner||dir<0||!name||!settings_name(name)||!edit||
       SETTINGS_FSTAT(dir,&st)||!S_ISDIR(st.st_mode)||st.st_uid!=getuid()||
       (st.st_mode&0777)!=0700) return -1;
    char *record=calloc(1,CFG_BYTES+1);if(!record) return -1;
    int rc=-1,lock=openat(dir,".lock",O_WRONLY|O_CREAT|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600);
    if(lock<0||cfg_store_lock_valid(dir,lock)) goto done;
    int present=cfg_store_read(dir,name,record);if(present<0) goto done;
    struct rhctl_work work={{dir,lock,name,rhf_owner,rhf_owner_ctx},record,edit,NULL};
    struct rkm_source source={dir,lock,present,name,record,rhf_guard,&work.owner};
    struct rkm_receipt receipt={0};
    int operation=edit->restoring?RKM_CTL_RESTORE:RKM_CTL_SAVE;
    if(!rkm_run(&source,operation,rhctl_commit,&work,&receipt)&&receipt.entered)
        rc=receipt.result;
done:
    if(lock>=0) close(lock);
    rki_wipe(record,CFG_BYTES+1);free(record);return rc;
}
