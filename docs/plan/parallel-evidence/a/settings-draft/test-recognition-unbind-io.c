/* Inject binding-only faults; the existing settings faults retain their ABI. */
#define _GNU_SOURCE
#include "recognition-unbind-base-io.generated.h"
#include <stdio.h>
static char ru_wake_path[4096];
static int ru_mode,ru_renames,ru_file_syncs,ru_dir_syncs;
void ru_io_config(const char *path,int mode) {
    assert(strlen(path)<sizeof(ru_wake_path));strcpy(ru_wake_path,path);ru_mode=mode;
    ru_renames=ru_file_syncs=ru_dir_syncs=0;
}
int ru_io_stat(int n) {int v[]={ru_renames,ru_file_syncs,ru_dir_syncs};return n<0||n>2?-1:v[n];}
static int ru_is_wake_fd(int fd,int directory) {
    char proc[80],path[4096];snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    ssize_t n=readlink(proc,path,sizeof(path)-1);if(n<0)return 0;path[n]=0;
    size_t len=strlen(ru_wake_path);
    return !strncmp(path,ru_wake_path,len)&&
        (directory?path[len]==0:!strcmp(path+len,"/official_bind.tmp"));
}
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    int file=S_ISREG(st.st_mode)&&ru_is_wake_fd(fd,0);
    int dir=S_ISDIR(st.st_mode)&&ru_is_wake_fd(fd,1);
    ru_file_syncs+=file;ru_dir_syncs+=dir;
    if(ru_mode==7&&dir) {
        char tmp[4200],target[4200];
        snprintf(tmp,sizeof(tmp),"%s/late.tmp",ru_wake_path);
        snprintf(target,sizeof(target),"%s/official_bind",ru_wake_path);
        int other=open(tmp,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(other>=0);assert(!close(other));
        assert(!renameat(AT_FDCWD,tmp,AT_FDCWD,target));
    }
    if(ru_mode==4&&file) {
        /* Fail the original temp fsync after another writer has replaced its
         * pathname. Failure cleanup must leave that foreign inode intact. */
        char tmp[4200],held[4200];
        snprintf(tmp,sizeof(tmp),"%s/official_bind.tmp",ru_wake_path);
        snprintf(held,sizeof(held),"%s/displaced.tmp",ru_wake_path);
        assert(!renameat(AT_FDCWD,tmp,AT_FDCWD,held));
        int other=open(tmp,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(other>=0);
        assert(write(other,"foreign",7)==7);assert(!close(other));errno=EIO;return -1;
    }
    if((ru_mode==1&&file)||(ru_mode==2&&dir)) {errno=EIO;return -1;}
    return ru_prior_fsync(fd);
}
int __real_rename(const char *,const char *);
int __wrap_rename(const char *from,const char *to) {
    ru_renames++;
    if(ru_mode==3) {errno=EIO;return -1;}
    int rc=__real_rename(from,to);
    if(!rc&&(ru_mode==5||ru_mode==6)) {
        if(ru_mode==5) {
            char other[4200];snprintf(other,sizeof(other),"%s/replacement.tmp",ru_wake_path);
            int fd=open(other,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(fd>=0);assert(!close(fd));
            assert(!__real_rename(other,to));
        } else {
            int fd=open(to,O_WRONLY|O_CLOEXEC|O_NOFOLLOW);assert(fd>=0);
            assert(write(fd,"other.sh\n",9)==9);assert(!close(fd));
        }
    }
    return rc;
}
