/* HOST FIXTURE: actual temp-fsync -> settings-root fault -> final guard. */
#define _GNU_SOURCE
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "T24 store root test is fixture-only"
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
typedef int (*audit_fn)(const char *,void *,void *);
typedef int (*gate_fn)(void *);
typedef int (*declarations_fn)(const struct cfg *,void *);
int ctl_owner_load(int,const char *,struct ctl_revision **,char *);
void ctl_owner_release(struct ctl_revision *);
int ctl_owner_apply_scoped(int,const char *,const struct ctl_revision *,const char *,size_t,int,
                          audit_fn,void *,gate_fn,void *,declarations_fn,void *,char *);
struct ctl_catalog *ctl_catalog_acquire(void *);
void ctl_catalog_release(struct ctl_catalog *);
int ctl_catalog_current(const struct ctl_catalog *);
static struct ctl_catalog *catalog;
static int fault,mode;
static char retired[4096],ancestor[4096],ancestor_retired[4096];
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    int rc=__real_fsync(fd);
    if(!rc&&S_ISREG(st.st_mode)&&fault) {
        fault=0;
        if(mode==4) {
            assert(!rename(ancestor,ancestor_retired));
            assert(!symlink(ancestor_retired,ancestor));
        } else {
            assert(!rename(LX06_SETTINGS_DIR,retired));
            if(mode==2) assert(!mkdir(LX06_SETTINGS_DIR,0700));
            if(mode==3) assert(!symlink(retired,LX06_SETTINGS_DIR));
        }
    }
    return rc;
}
static int audit(const char *candidate,void *scope,void *ctx) {
    (void)ctx;
    assert(!catalog); catalog=ctl_catalog_acquire(scope); assert(catalog);
    assert(strstr(candidate,"offline_unverified"));
    return 0;
}
static int gate(void *ctx) { (void)ctx; return catalog?ctl_catalog_current(catalog):0; }
int main(int argc,char **argv) {
    assert(argc==4); mode=atoi(argv[3]); assert(mode>=1&&mode<=4);
    assert(snprintf(retired,sizeof(retired),"%s.retired",LX06_SETTINGS_DIR)<(int)sizeof(retired));
    assert(strlen(LX06_SETTINGS_DIR)<sizeof(ancestor)); strcpy(ancestor,LX06_SETTINGS_DIR);
    char *slash=strrchr(ancestor,'/'); assert(slash&&slash!=ancestor); *slash=0;
    assert(snprintf(ancestor_retired,sizeof(ancestor_retired),"%s.retired",ancestor)<(int)sizeof(ancestor_retired));
    int scripts=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC); assert(scripts>=0);
    char out[CFG_BYTES+1],request[256]; struct ctl_revision *revision=NULL;
    assert(!ctl_owner_load(scripts,argv[2],&revision,out)); assert(revision);
    for(int i=0;i<20;i++) {
        snprintf(request,sizeof(request),"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go%d => stop\"}}",i);
        assert(!ctl_owner_apply_scoped(scripts,argv[2],revision,request,strlen(request),0,
                                     audit,NULL,gate,NULL,NULL,NULL,out));
        assert(!ctl_catalog_current(catalog)); ctl_catalog_release(catalog); catalog=NULL;
    }
    strcpy(request,"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"fault => stop\"}}");
    memset(out,'x',sizeof(out)); fault=1;
    assert(ctl_owner_apply_scoped(scripts,argv[2],revision,request,strlen(request),0,
                                audit,NULL,gate,NULL,NULL,NULL,out)==-2);
    assert(!fault);
    for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    assert(ctl_catalog_current(catalog)==-1);
    ctl_owner_release(revision); /* catalog retains anchor after revision free */
    assert(ctl_catalog_current(catalog)==-1);
    ctl_catalog_release(catalog); close(scripts);
    if(mode==4) { assert(!unlink(ancestor)); assert(!rename(ancestor_retired,ancestor)); }
    else {
        if(mode==2) assert(!rmdir(LX06_SETTINGS_DIR));
        if(mode==3) assert(!unlink(LX06_SETTINGS_DIR));
        assert(!rename(retired,LX06_SETTINGS_DIR));
    }
    return 0;
}
