/* T21/T24 HOST FIXTURE ONLY. Explicit owner preparation BEFORE loading a
 * revision; no implicit mkdir from a read, writer or reviewed transaction.
 * Include after ctl-owner.inc. Reuse its ancestor and original lock checks. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "T21 store bootstrap is fixture-only"
#endif

/* Private host results: 0 = ready and synced, 1 = sync failed (uncertain);
 * -1 = unsafe/unavailable/busy, -2 = owner gate refused before readiness.
 * Failure/cancellation may leave an empty directory or original .lock.
 * Never remove these shared nodes: another initializer may already use them.
 * No settings record is created, changed or deleted, and no automatic retry.
 * On ANY refusal/uncertainty the caller must not proceed to save. */
int ctl_store_prepare(ctl_owner_gate gate,void *ctx) {
    char path[4096];
    const char *configured=LX06_SETTINGS_DIR;
    size_t n=strlen(configured);
    if(n<2||n>=sizeof(path)||configured[0]!='/'||configured[n-1]=='/') return -1;
    memcpy(path,configured,n+1);
    char *leaf=strrchr(path,'/');
    if(!leaf||!leaf[1]||strlen(leaf+1)>255||!strcmp(leaf+1,".")||!strcmp(leaf+1,"..")) return -1;
    char entry[256]; strcpy(entry,leaf+1);
    if(leaf==path) path[1]=0; else *leaf=0;
    if(gate&&gate(ctx)) return -2;
    int flags=O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC;
    int parent=open(path,flags),store=-1,lock=-1,rc=-1;
    struct ctl_store_root *ancestor=NULL,*root=NULL;
    if(parent<0) goto done;
    ancestor=ctl_path_root_open(path,parent);
    if(!ancestor) goto done;
    if(gate&&gate(ctx)) { rc=-2; goto done; }
    if(ctl_store_root_current(ancestor,parent)) goto done;
    /* Parent must already exist. EEXIST is expected for concurrent or repeat
     * initialization; never chmod/chown a pre-existing node or mkdir -p. */
    if(mkdirat(parent,entry,0700)&&errno!=EEXIST) goto done;
    store=openat(parent,entry,flags);
    if(store<0) goto done;
    root=ctl_store_root_open(store);
    if(!root||ctl_store_root_current(ancestor,parent)) goto done;
    if(gate&&gate(ctx)) { rc=-2; goto done; }
    if(ctl_store_root_current(root,store)||ctl_store_root_current(ancestor,parent)) goto done;
    lock=openat(store,".lock",O_WRONLY|O_CREAT|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600);
    if(lock<0||cfg_store_lock_valid(store,lock)) goto done;
    if(gate&&gate(ctx)) { rc=-2; goto done; }
    if(ctl_store_root_current(root,store)||ctl_store_root_current(ancestor,parent)||
       cfg_store_lock_valid(store,lock)) goto done;
    /* Sync even EEXIST: a second initializer may observe nodes whose creator
     * was cancelled before syncing. Hold the SAME lock throughout readiness. */
    if(fsync(lock)||fsync(store)||fsync(parent)) { rc=1; goto done; }
    if(gate&&gate(ctx)) { rc=-2; goto done; }
    if(ctl_store_root_current(root,store)||ctl_store_root_current(ancestor,parent)||
       cfg_store_lock_valid(store,lock)) goto done;
    rc=0;
done:
    if(lock>=0) close(lock); /* No LOCK_UN or unlink of shared nodes. */
    ctl_store_root_release(root);
    ctl_store_root_release(ancestor);
    if(store>=0) close(store);
    if(parent>=0) close(parent);
    return rc;
}
