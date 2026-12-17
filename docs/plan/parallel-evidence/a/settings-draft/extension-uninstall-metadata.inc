/* A-05 HOST ONLY. Request-long metadata source, ORIGINAL RMW and writer.
 * Retain the inode created by that writer and its intended complete bytes.
 * No new parser, writer, lock, recovery, retirement or product route. */
#ifndef LX06_EXTENSION_UNINSTALL_METADATA_FIXTURE
#error "uninstall metadata sources are fixture-only"
#endif
#define RKT_BYTES 16382u
struct rkt_work {
    struct wc_blob source,intended;
    struct stat created;
    char temporary[100];
    int fd,writing,renamed;
};
static void rkt_release(struct rkn_work *w) {
    if(!w||!w->metadata) return;
    struct rkt_work *m=w->metadata;
    if(m->fd>=0) close(m->fd);
    wc_blob_release(&m->source);wc_blob_release(&m->intended);
    rki_wipe(m,sizeof(*m));free(m);w->metadata=NULL;
}
static int rkt_current(struct rkn_work *w) {
    return !w||!w->metadata||w->failed||!w->scope||ctl_writer_current(w->scope)||
        ctl_store_root_current(w->call->roots[2],w->call->dirs[2])||
        wc_blob_current(w->call->dirs[2],".appmeta",&w->metadata->source)?-1:0;
}
static int rkt_begin(struct rkn_work *w) {
    if(w->metadata) return rkt_current(w); /* Never adopt a later phase. */
    struct rkt_work *m=calloc(1,sizeof(*m));if(!m) return -1;
    m->fd=-1;w->metadata=m;
    if(wc_blob_capture(w->call->dirs[2],".appmeta",RKT_BYTES,&m->source)||
       (m->source.present&&memchr(m->source.bytes,0,m->source.size))) return -1;
    return rkt_current(w);
}
static int rkt_same_dir(int dir) {
    struct rkn_work *w=rkn_active;struct stat a,b;
    return !w||fstat(dir,&a)||fstat(w->call->dirs[2],&b)||
        a.st_dev!=b.st_dev||a.st_ino!=b.st_ino?-1:0;
}
/* The original app_atomic has just created an EXCLUSIVE empty file. Keep a
 * descriptor BEFORE its first write/fsync or external test callback. */
static int rkt_opened(int fd,int dir,const char *name,const char *temporary) {
    struct rkn_work *w=rkn_active;struct rkt_work *m=w?w->metadata:NULL;
    struct stat st,named;
    if(!m||!m->writing||m->fd>=0||strcmp(name,".appmeta")||rkt_same_dir(dir)||
       strlen(temporary)>=sizeof(m->temporary)||fstat(fd,&st)||!S_ISREG(st.st_mode)||
       st.st_nlink!=1||st.st_size||st.st_uid||((st.st_mode&07777)!=0600)||
       fstatat(dir,temporary,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,&named)) return -1;
    m->created=st;strcpy(m->temporary,temporary);
    /* The original writer fd is O_WRONLY. Open a read descriptor while the
     * creating fd is still held, and prove it is that SAME empty inode. */
    m->fd=app_open_file(dir,temporary,O_RDONLY);
    if(m->fd<0||fstat(m->fd,&named)||!ctl_same_stat(&st,&named)) {
        int saved=errno;
        if(m->fd>=0) {close(m->fd);m->fd=-1;}
        if(!fstat(fd,&st)&&!fstatat(dir,temporary,&named,AT_SYMLINK_NOFOLLOW)&&
           ctl_same_stat(&st,&named)) (void)unlinkat(dir,temporary,0);
        errno=saved;return -1;
    }
    return 0;
}
static int rkt_temp_unlink(int dir,const char *name,int flags) {
    struct rkn_work *w=rkn_active;struct rkt_work *m=w?w->metadata:NULL;
    struct stat held,named;
    /* Failure cleanup may remove ONLY the inode created by this writer. */
    if(!m||!m->writing||m->fd<0||flags||strcmp(name,m->temporary)||rkt_same_dir(dir)||
       fstat(m->fd,&held)) {errno=ESTALE;return -1;}
    /* A successful rename leaves no temp. Preserve original ENOENT cleanup
     * semantics, without inventing an extra scratch failure after fsync. */
    if(fstatat(dir,name,&named,AT_SYMLINK_NOFOLLOW)) return -1;
    if(!S_ISREG(named.st_mode)||held.st_dev!=named.st_dev||held.st_ino!=named.st_ino) {
        errno=ESTALE;return -1;
    }
    return unlinkat(dir,name,flags);
}
static int rkt_bytes_current(int fd,const struct wc_blob *b) {
    unsigned char block[1024];
    for(size_t i=0;i<b->size;) {
        size_t n=b->size-i;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(fd,(char *)block,n,(off_t)i)||memcmp(block,b->bytes+i,n)) return -1;
        i+=n;
    }
    return 0;
}
/* Called AFTER the original writer's callback/gate chain. Pure readers only;
 * no new owner/request/model callback after its final identity check. */
static int rkt_rename(int a,const char *from,int b,const char *to) {
    struct rkn_work *w=rkn_active;struct rkt_work *m=w?w->metadata:NULL;
    struct stat held,named,after;
    if(!m||!m->writing||m->renamed||m->fd<0||strcmp(to,".appmeta")||
       strcmp(from,m->temporary)||rkt_same_dir(a)||rkt_same_dir(b)||rks_commit_current()||
       fstat(m->fd,&held)||held.st_dev!=m->created.st_dev||held.st_ino!=m->created.st_ino||
       held.st_mode!=m->created.st_mode||held.st_uid!=m->created.st_uid||
       held.st_gid!=m->created.st_gid||held.st_nlink!=1||held.st_size!=(off_t)m->intended.size||
       fstatat(a,from,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&held,&named)||
       rkt_bytes_current(m->fd,&m->intended)||fstat(m->fd,&after)||!ctl_same_stat(&held,&after)||
       fstatat(a,from,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&after,&named)) {
        if(w) w->failed=1;
        errno=ECANCELED;return -1;
    }
    int rc=renameat(a,from,b,to);
    if(!rc) {
        m->renamed=1; /* Successful syscall stays a fact on observation failure. */
        if(fstat(m->fd,&after)||after.st_dev!=held.st_dev||after.st_ino!=held.st_ino||
           after.st_mode!=held.st_mode||after.st_uid!=held.st_uid||after.st_gid!=held.st_gid||
           after.st_nlink!=1||after.st_size!=held.st_size||
           fstatat(b,to,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&after,&named)||
           rkt_bytes_current(m->fd,&m->intended)||fstat(m->fd,&named)||!ctl_same_stat(&after,&named)||
           fstatat(b,to,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&after,&named))
            w->failed=1;
        else {
            /* Transfer ONLY preallocated intended bytes + held writer inode.
             * No arbitrary pathname capture or allocation after commit. */
            wc_blob_release(&m->source);m->source=m->intended;
            memset(&m->intended,0,sizeof(m->intended));m->source.stat=after;m->source.present=1;
        }
    }
    return rc;
}
static int rkt_write(const char *data,size_t size) {
    struct rkn_work *w=rkn_active;struct rkt_work *m=w?w->metadata:NULL;
    if(!m||m->writing||m->renamed||!w->view||!w->call->finalizing||!web_active||
       web_active->scope!=w->scope||!data||size>RKT_BYTES||memchr(data,0,size)||rks_commit_current()) {
        if(w) w->failed=1;
        errno=ECANCELED;return -1;
    }
    m->intended.bytes=calloc(size+1,1);if(!m->intended.bytes) return -1;
    memcpy(m->intended.bytes,data,size);m->intended.size=size;m->writing=1;
    int rc=rkt_original_write((const char *)m->intended.bytes,size),saved=errno;
    /* Original app_atomic has finished its fsync/cleanup even if post-rename
     * observation failed. Do not add post-commit cancellation or roll back. */
    m->writing=0;if(m->fd>=0) {close(m->fd);m->fd=-1;}
    wc_blob_release(&m->intended);
    if(!rc&&w->failed) {errno=EIO;return -1;}
    errno=saved;return rc;
}
