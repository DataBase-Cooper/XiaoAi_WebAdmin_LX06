/* T21/T24 opt-in HOST FIXTURE ONLY. Original directory stage before writer.
 * No new store, lock, parser, owner service or product route. Single caller. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_DIRECTORIES_FIXTURE)
#error "upload directories are fixture-only"
#endif
struct upload_directory_scope {
    struct ctl_http_request *request;
    struct ctl_store_root *roots[3];
    int fds[3];
    const char *paths[3];
    unsigned index;
};
static struct upload_directory_scope *upload_directories_active;
/* Synchronous host observation only. Must not retain borrowed objects. */
static void upload_directories_event(unsigned);
static int upload_directory_check(void *ctx) {
    struct upload_directory_scope *s=ctx;
    if(!s||s!=upload_directories_active) return -1;
    for(unsigned pass=0;pass<2;pass++) {
        for(unsigned i=0;i<3;i++)
            if(ctl_store_root_current(s->roots[i],s->fds[i])) { errno=ESTALE;return -1; }
        if(!pass&&ctl_http_request_gate(s->request)) { errno=ECANCELED;return -1; }
    }
    return 0;
}
static int upload_directory_mkdirat(int fd,const char *name,mode_t mode) {
    upload_directories_event(10+upload_directories_active->index);
    if(upload_directory_check(upload_directories_active)) return -1;
    return mkdirat(fd,name,mode);
}
static int upload_directory_fchmod(int fd,mode_t mode) {
    struct upload_directory_scope *s=upload_directories_active;
    upload_directories_event(20+s->index);
    if(upload_directory_check(s)) return -1;
    /* Verify this opened leaf is still named through its entire chain before
     * the original fchmod. Never chmod an unlinked/replaced directory fd. */
    struct ctl_store_root *r=ctl_path_root_open(s->paths[s->index],fd);
    if(!r) { errno=ESTALE;return -1; }
    ctl_path_root_release(r);
    if(fchmod(fd,mode)) return -1;
    /* Only our known fchmod changes the captured leaf mode. Do not rebase
     * ancestors, ownership or names after a dependency callback. */
    struct stat st;
    struct ctl_store_root *old=s->roots[s->index];
    if(fstat(fd,&st)) return -1;
    if(st.st_dev==old->stats[old->count].st_dev&&st.st_ino==old->stats[old->count].st_ino)
        old->stats[old->count].st_mode=(old->stats[old->count].st_mode&~07777)|(mode&07777);
    return upload_directory_check(s);
}
static int upload_original_trusted_dir(const char *,mode_t,int);
static int upload_directory_prepare_one(const char *path,mode_t mode,int create) {
    struct upload_directory_scope *s=upload_directories_active;
    if(s->index>=3||strcmp(path,s->paths[s->index])||create!=1) { errno=EINVAL;return -1; }
    upload_directories_event(1+s->index);
    if(upload_directory_check(s)) return -1;
    int fd=upload_original_trusted_dir(path,mode,create);
    if(fd<0) return -1;
    if(upload_directory_check(s)) { close(fd);return -1; }
    /* Re-pin after our own legitimate mode normalization. Ancestor identity
     * is still checked by the new chain. Other prepared roots stay pinned. */
    struct ctl_store_root *r=ctl_path_root_open(path,fd);
    if(!r) { close(fd);errno=ESTALE;return -1; }
    ctl_path_root_release(s->roots[s->index]); close(s->fds[s->index]);
    s->roots[s->index]=r; s->fds[s->index]=fd;
    upload_directories_event(30+s->index);
    if(upload_directory_check(s)) return -1;
    s->index++;
    /* Original stage owns and closes its reference; scope owns a separate fd. */
    return fcntl(fd,F_DUPFD_CLOEXEC,0);
}
#include "web-upload-directories.generated.h"
/* Pin nearest existing ancestor for a missing hierarchy. Original trusted
 * directory creation still enforces every component, owner and mode. This is
 * preparation, not rollback: created shared empty directories may remain. */
static int upload_directory_anchor(struct upload_directory_scope *s,unsigned i) {
    char path[4096];
    if(strlen(s->paths[i])>=sizeof(path)) return -1;
    strcpy(path,s->paths[i]);
    for(;;) {
        int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(fd>=0) {
            s->fds[i]=fd; s->roots[i]=ctl_path_root_open(path,fd);
            return s->roots[i]?0:-1;
        }
        if(errno!=ENOENT) return -1;
        char *slash=strrchr(path,'/');
        if(!slash||slash==path) return -1;
        *slash=0;
    }
}
static int web_upload_directories_request_run(struct ctl_http_request *request,int operation,
        const char *name,const unsigned char *data,size_t length,web_writer_review review,void *ctx,
        int *writer_status,int *managed_result) {
    if(upload_directories_active||operation!=1||!name||!app_name_safe(name)||!data||!length||!review||
       !writer_status||!managed_result||writer_status==managed_result)
        return CTL_REQUEST_CONTROL;
    int rc=ctl_http_request_start(request);
    if(rc==CTL_REQUEST_USED) return rc;
    struct upload_directory_scope s={.request=request,.fds={-1,-1,-1},
        .paths={APPDIR,APPPERSIST,APPLOGDIR}};
    if(!rc) {
        upload_directories_active=&s;
        *writer_status=-3; /* fixture preparation refusal, managed untouched */
        for(unsigned i=0;i<3;i++) if(upload_directory_anchor(&s,i)) goto done;
        if(upload_directory_check(&s)||upload_original_directories()) goto done;
        *writer_status=web_writer_run(operation,name,data,length,review,ctx,
                                      upload_directory_check,&s,managed_result);
    }
done: {
    int saved=errno;
    for(unsigned i=0;i<3;i++) {
        ctl_path_root_release(s.roots[i]);
        if(s.fds[i]>=0) close(s.fds[i]);
    }
    upload_directories_active=NULL;
    ctl_http_request_finish(request);
    errno=saved; return rc;
  }
}
