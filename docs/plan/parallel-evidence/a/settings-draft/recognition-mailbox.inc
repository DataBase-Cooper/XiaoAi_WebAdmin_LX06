/* A-06 HOST ONLY. Borrow the caller's settings -> wake locks. This reads the
 * original signal helper's single "script_id\n" mailbox, not a second route,
 * parser or queue. Claim before any start attempt: a failed unlink must not
 * cause execution followed by replay on the next poll. No retry after claim.
 * Cooperative writers must use the SAME locks. The final lstat/unlink gap is
 * not atomic against non-participating writers; inode/stat are not revisions.
 */
#ifndef LX06_RECOGNITION_CONSUMPTION_FIXTURE
#error "recognition consumption is fixture-only"
#endif
static int rec_mailbox_same(const struct stat *a,const struct stat *b) {
    return S_ISREG(b->st_mode)&&b->st_nlink==1&&a->st_dev==b->st_dev&&
        a->st_ino==b->st_ino&&a->st_size==b->st_size&&
        a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
        a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static int rec_mailbox_take_at(const char *path,char *id,size_t cap) {
    char line[66];struct stat before,after,named;
    if(!path||!id||cap<2) return -1;
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0) return -1;
    int ok=!fstat(fd,&before)&&S_ISREG(before.st_mode)&&before.st_nlink==1&&
        before.st_size>=2&&before.st_size<=65;
    ssize_t n=-1;
    if(ok) {
        n=read(fd,line,sizeof(line));
        ok=n==before.st_size&&!fstat(fd,&after)&&rec_mailbox_same(&before,&after);
    }
    /* Never retry ambiguous close; no descriptor is used after this point. */
    if(close(fd)) ok=0;
    if(!ok||n<2||line[n-1]!='\n'||memchr(line,0,(size_t)n)) return -1;
    line[n-1]=0;
    if((size_t)n>cap||!lx06_bind_name_ok(line)) return -1;
    if(lstat(path,&named)||!rec_mailbox_same(&before,&named)||unlink(path)) return -1;
    memcpy(id,line,(size_t)n);return 0;
}
