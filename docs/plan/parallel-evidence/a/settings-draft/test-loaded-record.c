/* A-05 private host lifecycle and unmodified-output assertions. */
#define _GNU_SOURCE
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "loaded record fixture-only"
#endif
#include "ctl-config.h"
#include <assert.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
struct ctl_revision;
int ctl_owner_load_at(int,int,const char *,const char *,struct ctl_revision **,char *);
int ctl_owner_apply_loaded_anchored(int,int,const char *,const char *,struct ctl_revision *,
    const char *,size_t,int,int (*)(const char *,void *,void *),void *,int (*)(void *),void *,
    int (*)(const struct cfg *,void *),void *,char *);
void ctl_owner_release(struct ctl_revision *);
void lr_fault(long);
long lr_count(void);
void lr_watch(struct ctl_revision *);
int lr_clear_count(void);
static int mode,audits;
int __real_fsync(int);
int __real_renameat(int,const char *,int,const char *);
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if((mode==1&&S_ISREG(st.st_mode))||(mode==2&&S_ISDIR(st.st_mode))) { errno=EIO;return -1; }
    return __real_fsync(fd);
}
int __wrap_renameat(int a,const char *b,int c,const char *d) {
    if(mode==3) { errno=EIO;return -1; }
    return __real_renameat(a,b,c,d);
}
static int audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(scope);assert(strstr(public,"offline_unverified"));
    assert(!strstr(public,"fixture_opaque"));audits++;return 0;
}
static int fd_count(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    closedir(d);return n;
}
static void unchanged(const char *out) {
    for(size_t i=0;i<CFG_BYTES+1;i++) assert(out[i]=='x');
}
int main(int argc,char **argv) {
    assert(argc==3);
    char path[4096];assert(strlen(argv[1])<sizeof(path));strcpy(path,argv[1]);
    char *entry=strrchr(path,'/');assert(entry&&entry!=path);*entry++=0;
    int parent=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    int scripts=openat(parent,entry,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    assert(parent>=0&&scripts>=0);int baseline=fd_count();
    const char *a="{\"version\":1,\"values\":{\"LX06-DEMO-CTL-TIMEOUT\":\"end\"}}";
    const char *b="{\"version\":1,\"values\":{\"LX06-DEMO-CTL-TIMEOUT\":\"resume\"}}";
    char out[CFG_BYTES+1];
    for(int i=0;i<40;i++) {
        struct ctl_revision *first=NULL,*second=NULL;
        mode=0;assert(!ctl_owner_load_at(scripts,parent,entry,argv[2],&first,out));
        assert(!ctl_owner_apply_loaded_anchored(scripts,parent,entry,argv[2],first,a,strlen(a),0,
                                               audit,NULL,NULL,NULL,NULL,NULL,out));
        assert(!ctl_owner_load_at(scripts,parent,entry,argv[2],&second,out));
        assert(!ctl_owner_apply_loaded_anchored(scripts,parent,entry,argv[2],first,b,strlen(b),0,
                                               audit,NULL,NULL,NULL,NULL,NULL,out));
        int n=audits;memset(out,'x',sizeof(out));
        assert(ctl_owner_apply_loaded_anchored(scripts,parent,entry,argv[2],second,a,strlen(a),0,
                                              audit,NULL,NULL,NULL,NULL,NULL,out)==-2);
        assert(audits==n);unchanged(out);
        for(mode=1;mode<=3;mode++) {
            memset(out,'x',sizeof(out));
            assert(ctl_owner_apply_loaded_anchored(scripts,parent,entry,argv[2],first,a,strlen(a),0,
                                                  audit,NULL,NULL,NULL,NULL,NULL,out)==(mode==2?1:-1));
            unchanged(out);
            if(mode==2) {
                n=audits;memset(out,'x',sizeof(out));
                assert(ctl_owner_apply_loaded_anchored(scripts,parent,entry,argv[2],first,b,strlen(b),0,
                                                      audit,NULL,NULL,NULL,NULL,NULL,out)==-2);
                assert(audits==n);unchanged(out);
                ctl_owner_release(first);first=NULL;mode=0;
                assert(!ctl_owner_load_at(scripts,parent,entry,argv[2],&first,out));
                /* Change away from a so the rename-failure path is not no-op. */
                assert(!ctl_owner_apply_loaded_anchored(scripts,parent,entry,argv[2],first,b,strlen(b),0,
                                                       audit,NULL,NULL,NULL,NULL,NULL,out));
                mode=2;
            }
        }
        lr_watch(first);ctl_owner_release(first);assert(lr_clear_count()==3);
        lr_watch(second);ctl_owner_release(second);assert(lr_clear_count()==3);
        assert(fd_count()==baseline);
    }
    struct ctl_revision *loaded=NULL;
    lr_fault(-1);assert(!ctl_owner_load_at(scripts,parent,entry,argv[2],&loaded,out));
    long allocations=lr_count();assert(allocations>=4);ctl_owner_release(loaded);
    for(long index=0;index<allocations;index++) {
        struct ctl_revision *sentinel=NULL;
        lr_fault(index);memset(out,'x',sizeof(out));
        assert(ctl_owner_load_at(scripts,parent,entry,argv[2],&sentinel,out)<0);
        assert(!sentinel);unchanged(out);assert(fd_count()==baseline);
    }
    lr_fault(-1);
    close(scripts);close(parent);return 0;
}
