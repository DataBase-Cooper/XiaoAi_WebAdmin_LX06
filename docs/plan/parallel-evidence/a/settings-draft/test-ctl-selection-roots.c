/* HOST ONLY: native commit, actual fsync, then ancestor replacement. */
#define _GNU_SOURCE
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "T24 selection roots test is fixture-only"
#endif
#include "ctl-config.h"
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
struct ctl_revision; struct ctl_selection; struct ctl_store_root;
struct ctl_selection_root { int dir,parent; const char *entry; };
typedef int (*audit_fn)(const char *,void *,void *);
typedef int (*gate_fn)(void *);
typedef int (*declarations_fn)(const struct cfg *,void *);
struct ctl_store_root *ctl_path_root_open(const char *,int);
void ctl_path_root_release(struct ctl_store_root *);
int ctl_owner_load_rooted(int,int,const char *,const char *,struct ctl_revision **,struct ctl_store_root *,char *);
int ctl_owner_apply_anchored(int,int,const char *,const char *,const struct ctl_revision *,
                           const char *,size_t,int,audit_fn,void *,gate_fn,void *,declarations_fn,void *,char *);
void ctl_owner_release(struct ctl_revision *);
struct ctl_selection *ctl_selection_acquire_rooted(void *,const struct ctl_selection_root *,struct ctl_store_root *const *);
void ctl_selection_release(struct ctl_selection *);
int ctl_selection_current(const struct ctl_selection *);
static struct ctl_selection_root roots[3];
static struct ctl_store_root *chains[3];
static struct ctl_selection *catalog;
static int fault,mode;
static char ancestor[4096],retired[4096];
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    int rc=__real_fsync(fd);
    if(!rc&&S_ISREG(st.st_mode)&&fault) {
        fault=0;
        int kind=(mode-1)%4;
        if(kind==3) assert(!chmod(ancestor,0750));
        else {
            assert(!rename(ancestor,retired));
            if(kind==1) assert(!mkdir(ancestor,0700));
            if(kind==2) assert(!symlink(retired,ancestor));
        }
    }
    return rc;
}
static int audit(const char *candidate,void *scope,void *ctx) {
    (void)ctx; assert(!catalog);
    catalog=ctl_selection_acquire_rooted(scope,roots,chains); assert(catalog);
    assert(strstr(candidate,"offline_unverified"));
    return 0;
}
static int gate(void *ctx) { (void)ctx; return catalog?ctl_selection_current(catalog):0; }
int main(int argc,char **argv) {
    assert(argc==4); mode=atoi(argv[3]); assert(mode>=1&&mode<=8);
    int flags=O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW;
    int base=open(argv[1],flags); assert(base>=0);
    int meta=openat(base,"metadata-parent",flags); assert(meta>=0);
    const char *entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        int parent=i==2?meta:base;
        roots[i]=(struct ctl_selection_root){openat(parent,entries[i],flags),parent,entries[i]};
        assert(roots[i].dir>=0);
        char path[4096];
        assert(snprintf(path,sizeof(path),"%s/%s%s",argv[1],i==2?"metadata-parent/":"",entries[i])<(int)sizeof(path));
        chains[i]=ctl_path_root_open(path,roots[i].dir); assert(chains[i]);
    }
    assert(snprintf(ancestor,sizeof(ancestor),"%s%s",argv[1],mode>=5?"/metadata-parent":"")<(int)sizeof(ancestor));
    assert(snprintf(retired,sizeof(retired),"%s.retired",ancestor)<(int)sizeof(retired));
    char out[CFG_BYTES+1],request[256]; struct ctl_revision *revision=NULL;
    assert(!ctl_owner_load_rooted(roots[1].dir,base,"uploads",argv[2],&revision,chains[1],out));
    assert(!ctl_selection_acquire_rooted(NULL,roots,chains));
    for(int i=0;i<20;i++) {
        snprintf(request,sizeof(request),"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go%d => stop\"}}",i);
        assert(!ctl_owner_apply_anchored(roots[1].dir,base,"uploads",argv[2],revision,request,strlen(request),0,
                                       audit,NULL,gate,NULL,NULL,NULL,out));
        assert(!ctl_selection_current(catalog)); ctl_selection_release(catalog); catalog=NULL;
    }
    fault=1;
    strcpy(request,"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"fault => stop\"}}");
    memset(out,'x',sizeof(out));
    assert(ctl_owner_apply_anchored(roots[1].dir,base,"uploads",argv[2],revision,request,strlen(request),0,
                                  audit,NULL,gate,NULL,NULL,NULL,out)==(mode<=4?-2:-4));
    assert(!fault);
    for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    assert(ctl_selection_current(catalog)==-1);
    ctl_owner_release(revision);
    for(unsigned i=0;i<3;i++) { close(roots[i].dir); ctl_path_root_release(chains[i]); }
    close(meta); close(base);
    assert(ctl_selection_current(catalog)==-1); /* lease owns every chain/fd */
    ctl_selection_release(catalog);
    int kind=(mode-1)%4;
    if(kind==3) assert(!chmod(ancestor,0700));
    else {
        if(kind==1) assert(!rmdir(ancestor));
        if(kind==2) assert(!unlink(ancestor));
        assert(!rename(retired,ancestor));
    }
    return 0;
}
