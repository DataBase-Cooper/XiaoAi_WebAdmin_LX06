/* T21/T24 HOST FIXTURE ONLY. Metadata path lease around ORIGINAL admission.
 * No lock/store/parser/RPC implementation. Single synchronous caller only. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_BACKUP_FIXTURE) || !defined(LX06_UPLOAD_ADMISSION_FIXTURE)
#error "upload backup is fixture-only"
#endif
struct upload_backup_scope {
    struct ctl_store_root *roots[2];
    int fds[2];
    const char *paths[2];
    char leaf[4096];
};
static struct upload_backup_scope *upload_backup_active;
static void upload_backup_event(unsigned);
static int upload_backup_current(void) {
    struct upload_backup_scope *s=upload_backup_active;
    if(!s) return 0;
    for(unsigned i=0;i<2;i++)
        if(ctl_store_root_current(s->roots[i],s->fds[i])) return -1;
    return 0;
}
static int upload_backup_checkpoint(unsigned event) {
    if(!upload_backup_active) { errno=ESTALE;return -1; }
    upload_backup_event(event);
    return web_writer_current();
}
static int upload_backup_borrowed(unsigned index,int fd) {
    struct upload_backup_scope *s=upload_backup_active;
    if(!s||index>=2||ctl_store_root_current(s->roots[index],fd)) { errno=ESTALE;return -1; }
    return 0;
}
static void upload_backup_end(struct upload_backup_scope *s) {
    int saved=errno;
    if(upload_backup_active==s) upload_backup_active=NULL;
    for(unsigned i=0;i<2;i++) {
        ctl_path_root_release(s->roots[i]);s->roots[i]=NULL;
        if(s->fds[i]>=0) close(s->fds[i]);
        s->fds[i]=-1;
    }
    errno=saved;
}
static int upload_backup_adopt(unsigned index,int fd) {
    struct upload_backup_scope *s=upload_backup_active;
    if(!s||index>=2||web_writer_current()) return -1;
    struct ctl_store_root *r=ctl_path_root_open(s->paths[index],fd);
    if(!r) { errno=ESTALE;return -1; }
    int owned=fcntl(fd,F_DUPFD_CLOEXEC,0);
    if(owned<0) { ctl_path_root_release(r);return -1; }
    ctl_path_root_release(s->roots[index]);close(s->fds[index]);
    s->roots[index]=r;s->fds[index]=owned;
    return web_writer_current();
}
static int upload_backup_chmod(unsigned index,int fd,mode_t mode,unsigned event) {
    struct upload_backup_scope *s=upload_backup_active;
    if(upload_backup_checkpoint(event)) return -1;
    /* Prove the opened fd is still named before changing its permissions. */
    struct ctl_store_root *r=ctl_path_root_open(s->paths[index],fd);
    if(!r) { errno=ESTALE;return -1; }
    struct stat before;
    if(fstat(fd,&before)) { ctl_path_root_release(r);return -1; }
    ctl_path_root_release(r);
    if(fchmod(fd,mode)) return -1;
    /* Only this successful original chmod may update captured modes. Keep
     * ancestor/name/uid/gid identities, including the other retained chain. */
    for(unsigned i=0;i<2;i++) for(size_t j=0;j<=s->roots[i]->count;j++) {
        struct stat *st=&s->roots[i]->stats[j];
        if(ctl_store_identity(st,&before)) st->st_mode=(st->st_mode&~07777)|(mode&07777);
    }
    return web_writer_current();
}
static int upload_backup_root_chmod(int fd,mode_t mode) { return upload_backup_chmod(0,fd,mode,12); }
static int upload_backup_leaf_chmod(int fd,mode_t mode) { return upload_backup_chmod(1,fd,mode,23); }
static int upload_backup_root_mkdirat(int fd,const char *name,mode_t mode) {
    return upload_backup_checkpoint(11)?-1:mkdirat(fd,name,mode);
}
static int upload_backup_mkdirat(int fd,const char *name,mode_t mode) {
    return upload_backup_checkpoint(20)||upload_backup_borrowed(0,fd)?-1:mkdirat(fd,name,mode);
}
static int upload_backup_original_trusted_dir(const char *,mode_t,int);
static int upload_backup_trusted_dir(const char *path,mode_t mode,int create) {
    if(strcmp(path,BKDIR)||mode!=0700||create!=1) { errno=EINVAL;return -1; }
    if(upload_backup_checkpoint(10)) return -1;
    int fd=upload_backup_original_trusted_dir(path,mode,create);
    if(fd<0) return -1;
    if(upload_backup_adopt(0,fd)||upload_backup_checkpoint(13)) { close(fd);return -1; }
    return fd;
}
static int upload_backup_openat(int parent,const char *name,int flags) {
    if(upload_backup_checkpoint(21)||upload_backup_borrowed(0,parent)) return -1;
    int fd=openat(parent,name,flags);
    if(fd<0) return -1;
    /* Retain the newly opened leaf BEFORE original parent fsync, which can
     * call a fixture dependency and cancel/replace it. Never adopt afterward. */
    if(upload_backup_adopt(1,fd)) { close(fd);return -1; }
    return fd;
}
static int upload_backup_fsync(int fd) {
    if(upload_backup_checkpoint(22)||upload_backup_borrowed(0,fd)) return -1;
    if(fsync(fd)) return -1;
    return web_writer_current();
}
static int upload_backup_statat(int dir,const char *name,struct stat *st,int flags) {
    if(upload_backup_checkpoint(30)||upload_backup_borrowed(1,dir)) return -1;
    int rc=fstatat(dir,name,st,flags),saved=errno;
    if(web_writer_current()) return -1;
    errno=saved;return rc;
}
#include "web-upload-backup.generated.h"
static int upload_backup_begin(struct upload_backup_scope *s,const char *name) {
    if(upload_backup_active||!app_name_safe(name)) return -1;
    int n=snprintf(s->leaf,sizeof(s->leaf),"%s/%s",BKDIR,name);
    if(n<0||(size_t)n>=sizeof(s->leaf)) return -1;
    s->paths[0]=BKDIR;s->paths[1]=s->leaf;
    for(unsigned i=0;i<2;i++) if(upload_backup_anchor(s,i)) return -1;
    upload_backup_active=s;
    return upload_backup_checkpoint(1);
}
