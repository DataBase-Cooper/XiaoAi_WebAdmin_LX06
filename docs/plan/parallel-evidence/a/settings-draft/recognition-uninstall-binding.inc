/* A-05/A-06 HOST ONLY: compose the original uninstall and binding writer.
 * Included inside recognition-uninstall.inc after its step and globals.
 * Original external cleanup/keeper callbacks remain outside both locks.
 * No second parser/store/lock, runtime grant, rollback or automatic retry. */
#if !defined(LX06_RECOGNITION_UNINSTALL_BINDING_FIXTURE) || !defined(LX06_WAKE_REVIEW_FIXTURE)
#error "recognition uninstall binding is fixture-only"
#endif
struct rec_uninstall_binding_receipt {
    int snapshots,required,attempted,renamed,binding_result,sync_result,release_failed;
};
struct rec_uninstall_binding_call {
    const char *wake_path,*locks;
    struct rec_uninstall_binding_receipt receipt;
    struct stat temporary;
    int committing,temp_fd;
};
static struct rec_uninstall_binding_call *rec_uninstall_binding_active;
static int rec_uninstall_binding_acquire(struct rec_uninstall_step *s) {
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    if(!b) return -1;
    s->wake=wake_review_acquire(s->writer,b->wake_path,b->locks);
    if(!s->wake) return -1;
    b->receipt.snapshots++;
    if(s->call->finalizing)
        b->receipt.required=s->wake->binding_present==1&&!strcmp(s->wake->bound,s->call->name);
    return 0;
}
static void rec_uninstall_binding_release(struct rec_uninstall_step *s) {
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    /* Retain the original inode through writer cleanup and final observation,
     * including every partial/failure exit. A pathname is not ownership. */
    if(b&&b->temp_fd>=0) {close(b->temp_fd);b->temp_fd=-1;}
    if(wake_review_release(s->wake)&&rec_uninstall_binding_active)
        rec_uninstall_binding_active->receipt.release_failed=1;
    s->wake=NULL;
}
static int rec_uninstall_binding_release_failed(void) {
    return !rec_uninstall_binding_active||rec_uninstall_binding_active->receipt.release_failed;
}
/* Remember only the inode just exclusively created by the ORIGINAL writer.
 * Its failure cleanup must leave a replacement/symlink/foreign temp alone. */
static int ru_temp_opened(int fd,const char *path) {
    struct rec_uninstall_step *s=rec_uninstall_active;
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    char expected[132];struct stat st,named;
    if(!s||!b||!b->committing||!s->wake||b->temp_fd>=0) return -1;
    snprintf(expected,sizeof(expected),"/proc/self/fd/%d/official_bind.tmp",s->wake->mutation->wake);
    if(strcmp(path,expected)||fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_nlink!=1||st.st_size||
       fstatat(s->wake->mutation->wake,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)||
       !ctl_same_stat(&st,&named)) return -1;
    int held=fcntl(fd,F_DUPFD_CLOEXEC,3);
    if(held<0) {
        /* The original writer has not closed fd yet. Remove only that same
         * exclusively created inode, without allocating another descriptor.
         * Failed duplication must not poison the fixed temp name; foreign
         * replacements survive and the partial uninstall remains explicit. */
        int saved=errno;
        if(!fstat(fd,&named)&&S_ISREG(named.st_mode)&&
           named.st_dev==st.st_dev&&named.st_ino==st.st_ino&&
           !fstatat(s->wake->mutation->wake,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)&&
           S_ISREG(named.st_mode)&&named.st_dev==st.st_dev&&named.st_ino==st.st_ino)
            (void)unlinkat(s->wake->mutation->wake,"official_bind.tmp",0);
        errno=saved;return -1;
    }
    b->temporary=st;b->temp_fd=held;return 0;
}
static int ru_temp_unlink(const char *path) {
    struct rec_uninstall_step *s=rec_uninstall_active;
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    char expected[132];struct stat st,named;
    if(!s||!b||!s->wake||b->temp_fd<0) {errno=ESTALE;return -1;}
    snprintf(expected,sizeof(expected),"/proc/self/fd/%d/official_bind.tmp",s->wake->mutation->wake);
    if(strcmp(path,expected)||fstat(b->temp_fd,&st)||!S_ISREG(st.st_mode)||
       fstatat(s->wake->mutation->wake,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)||
       !S_ISREG(named.st_mode)||st.st_dev!=named.st_dev||st.st_ino!=named.st_ino) {
        errno=ESTALE;return -1;
    }
    return unlinkat(s->wake->mutation->wake,"official_bind.tmp",0);
}
/* The SAME minimally adapted original writer used by rec_unbind. Retain a
 * descriptor to the zero-length temp through rename. Only that known inode
 * may replace the old binding snapshot; never adopt arbitrary current bytes.
 * A successful rename stays a committed fact even if observation then fails. */
static int ru_guarded_rename(const char *from,const char *to) {
    struct rec_uninstall_step *s=rec_uninstall_active;
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    char target[128],temporary[132];struct stat st,named;
    if(!s||!b||!b->committing||!s->wake||b->temp_fd<0) {errno=ECANCELED;return -1;}
    snprintf(target,sizeof(target),"/proc/self/fd/%d/official_bind",s->wake->mutation->wake);
    snprintf(temporary,sizeof(temporary),"%s.tmp",target);
    if(strcmp(from,temporary)||strcmp(to,target)) {errno=ECANCELED;return -1;}
    if(fstat(b->temp_fd,&st)||!ctl_same_stat(&b->temporary,&st)||st.st_nlink!=1||st.st_size||
       fstatat(s->wake->mutation->wake,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)||
       !ctl_same_stat(&st,&named)||rec_uninstall_gate(s->call->request)||
       fstat(b->temp_fd,&named)||!ctl_same_stat(&st,&named)||
       fstatat(s->wake->mutation->wake,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)||
       !ctl_same_stat(&st,&named)) {errno=ECANCELED;return -1;}
    int rc=rename(from,to);
    if(!rc) {
        b->receipt.renamed=1;
        /* rename changes ctime: stat the HELD inode after the commit. */
        if(fstat(b->temp_fd,&st)||st.st_size||st.st_nlink!=1||
           st.st_mode!=b->temporary.st_mode||st.st_uid!=b->temporary.st_uid||st.st_gid!=b->temporary.st_gid||
           fstatat(s->wake->mutation->wake,"official_bind",&named,AT_SYMLINK_NOFOLLOW)||
           !ctl_same_stat(&st,&named)) s->wake->failed=1;
        else {
            wc_blob_release(&s->wake->binding);
            s->wake->binding=(struct wc_blob){.stat=st,.size=0,.bytes=NULL,.present=1};
            s->wake->binding_present=0;s->wake->bound[0]=0;
        }
    }
    return rc;
}
static int rec_uninstall_binding_finalize(void) {
    struct rec_uninstall_step *s=rec_uninstall_active;
    struct rec_uninstall_binding_call *b=rec_uninstall_binding_active;
    if(!s||!b||!s->call->finalizing||rec_uninstall_gate(s->call->request)) return -1;
    /* Original forget may have unlinked successfully but failed its fsync.
     * Never start a second commit on uncertain settings durability. */
    if(s->call->settings_sync_failed) {errno=EIO;return -1;}
    if(!b->receipt.required) return 0;
    b->receipt.attempted=1;b->committing=1;
    char path[128];snprintf(path,sizeof(path),"/proc/self/fd/%d/official_bind",s->wake->mutation->wake);
    b->receipt.binding_result=ru_original_write_at(path,"");b->committing=0;
    if(b->receipt.binding_result) {errno=EIO;return -1;}
    /* A cancellation AFTER rename cannot undo it or suppress durability work.
     * Subsequent metadata publication still uses the original request gate. */
    b->receipt.sync_result=fsync(s->wake->mutation->wake)?1:0;
    if(b->receipt.sync_result||s->wake->failed||wake_review_current(s->wake)) {errno=EIO;return -1;}
    return 0;
}
int rec_uninstall_request_run_body_fd(struct ctl_http_request *,int,const char *,const char *,
    web_writer_review,void *,int *,int *,const struct rec_uninstall_options *);
/* Outputs remain untouched on invalid/reentrant/used requests. Receipt is
 * internal metadata, separate from original handler status/settings progress.
 * No new HTTP/Wire fields. Two file commits are NOT crash-atomic. */
int rec_uninstall_binding_request_run_body_fd(struct ctl_http_request *request,int fd,
    const char *name,const char *body,web_writer_review review,void *ctx,int *removed,int *sync,
    const struct rec_uninstall_options *options,const char *wake,const char *locks,
    struct rec_uninstall_binding_receipt *receipt) {
    if(rec_uninstall_binding_active||rec_uninstall_active||rec_uninstall_options||
       !wake||!locks||!receipt) return CTL_REQUEST_CONTROL;
    struct rec_uninstall_binding_call b={.wake_path=wake,.locks=locks,.temp_fd=-1,
        .receipt={.binding_result=-1,.sync_result=-1}};
    rec_uninstall_binding_active=&b;
    int rc=rec_uninstall_request_run_body_fd(request,fd,name,body,review,ctx,removed,sync,options);
    rec_uninstall_binding_active=NULL;
    if(rc!=CTL_REQUEST_CONTROL&&rc!=CTL_REQUEST_USED) *receipt=b.receipt;
    rec_owner_wipe(&b,sizeof(b));return rc;
}
