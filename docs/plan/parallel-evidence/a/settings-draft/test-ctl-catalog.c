/* Synthetic native catalog lifecycle and post-temp-fsync change injection. */
#define _GNU_SOURCE
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "T24 fixture-only"
#endif
#include "ctl-config.h"
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
struct ctl_revision;
struct ctl_catalog;
typedef int (*scoped_audit)(const char *,void *,void *);
typedef int (*gate_fn)(void *);
typedef int (*declarations_fn)(const struct cfg *,void *);
int ctl_owner_load(int,const char *,struct ctl_revision **,char *);
int ctl_owner_load_at(int,int,const char *,const char *,struct ctl_revision **,char *);
void ctl_owner_release(struct ctl_revision *);
int ctl_owner_apply_scoped(int,const char *,const struct ctl_revision *,const char *,size_t,int,
                          scoped_audit,void *,gate_fn,void *,declarations_fn,void *,char *);
int ctl_owner_apply_anchored(int,int,const char *,const char *,const struct ctl_revision *,
                            const char *,size_t,int,scoped_audit,void *,gate_fn,void *,
                            declarations_fn,void *,char *);
struct ctl_catalog *ctl_catalog_acquire(void *);
void ctl_catalog_release(struct ctl_catalog *);
int ctl_catalog_current(const struct ctl_catalog *);
size_t ctl_catalog_count(const struct ctl_catalog *);
const char *ctl_catalog_name(const struct ctl_catalog *,size_t);
int ctl_catalog_public(const struct ctl_catalog *,size_t,char *);
static struct ctl_catalog *catalog;
static int scripts,fault,parent;
static char entry[256],retired[264];
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    if(S_ISREG(st.st_mode)&&fault) {
        int mode=fault; fault=0;
        if(mode>=5) {
            assert(!renameat(parent,entry,parent,retired));
            if(mode==6) assert(!mkdirat(parent,entry,0700));
            if(mode==7) assert(!symlinkat(retired,parent,entry));
            return __real_fsync(fd);
        }
        const char *name=mode==3?"added.sh":mode==4?".peer-new":"peer.sh";
        int f=openat(scripts,name,O_WRONLY|O_CREAT|O_NOFOLLOW|O_CLOEXEC|
                     (mode==1?O_APPEND:O_TRUNC),0600);
        assert(f>=0);
        char original[CFG_BYTES+1];
        const char *body=mode==1?"# tail\n":"# legacy\nexit 2\n";
        if(mode==4) {
            int source=openat(scripts,"peer.sh",O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
            assert(source>=0); ssize_t n=read(source,original,CFG_BYTES);
            assert(n>0&&n<CFG_BYTES); original[n]=0; close(source); body=original;
        }
        assert(write(f,body,strlen(body))==(ssize_t)strlen(body)); close(f);
        if(mode==4) assert(!renameat(scripts,".peer-new",scripts,"peer.sh"));
    }
    return __real_fsync(fd);
}
static int audit(const char *candidate,void *scope,void *ctx) {
    (void)ctx;
    assert(!catalog); catalog=ctl_catalog_acquire(scope); assert(catalog);
    assert(ctl_catalog_count(catalog)==2);
    assert(strstr(candidate,"offline_unverified"));
    assert(!strstr(candidate,"fixture_opaque"));
    char out[CFG_BYTES+1];
    for(size_t i=0;i<ctl_catalog_count(catalog);i++) {
        const char *name=ctl_catalog_name(catalog,i);
        if(!name) continue;
        assert(!strcmp(name,"peer.sh")); assert(!ctl_catalog_public(catalog,i,out));
        assert(strstr(out,"offline_unverified")); assert(!strstr(out,"fixture_opaque"));
    }
    memset(out,'x',sizeof(out));
    assert(ctl_catalog_public(catalog,SIZE_MAX,out)==-1);
    for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    assert(!ctl_catalog_name(catalog,SIZE_MAX));
    assert(ctl_catalog_public(catalog,0,NULL)==-1);
    return 0;
}
static int gate(void *ctx) { (void)ctx; return catalog?ctl_catalog_current(catalog):0; }
int main(int argc,char **argv) {
    assert(argc==4); scripts=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC); assert(scripts>=0);
    char path[4096]; assert(strlen(argv[1])<sizeof(path)); strcpy(path,argv[1]);
    char *slash=strrchr(path,'/'); assert(slash&&slash[1]&&strlen(slash+1)<sizeof(entry));
    strcpy(entry,slash+1); *slash=0;
    parent=open(*path?path:"/",O_RDONLY|O_DIRECTORY|O_CLOEXEC); assert(parent>=0);
    snprintf(retired,sizeof(retired),"%s.retired",entry);
    assert(!ctl_catalog_acquire(NULL)); assert(ctl_catalog_current(NULL)==-1);
    ctl_catalog_release(NULL); assert(ctl_catalog_count(NULL)==0); assert(!ctl_catalog_name(NULL,0));
    char out[CFG_BYTES+1],request[256]; struct ctl_revision *revision=NULL;
    assert(!ctl_owner_load_at(scripts,parent,entry,argv[2],&revision,out)); assert(revision);
    for(int i=0;i<20;i++) {
        snprintf(request,sizeof(request),"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go%d => stop\"}}",i);
        assert(!ctl_owner_apply_anchored(scripts,parent,entry,argv[2],revision,request,strlen(request),0,
                                      audit,NULL,gate,NULL,NULL,NULL,out));
        assert(!ctl_catalog_current(catalog));
        ctl_catalog_release(catalog); catalog=NULL;
    }
    int mode=atoi(argv[3]); assert(mode>=1&&mode<=7);
    strcpy(request,"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"fault => stop\"}}");
    fault=mode; memset(out,'x',sizeof(out));
    assert(ctl_owner_apply_anchored(scripts,parent,entry,argv[2],revision,request,strlen(request),0,
                                 audit,NULL,gate,NULL,NULL,NULL,out)==(mode>=5?-2:-4));
    for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    assert(ctl_catalog_current(catalog)==-1);
    ctl_catalog_release(catalog); ctl_owner_release(revision); close(scripts); close(parent);
    return 0;
}
