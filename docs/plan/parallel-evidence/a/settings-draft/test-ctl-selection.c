/* Private synthetic lifecycle, ASan/UBSan and final-gate fault injection. */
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
struct ctl_revision; struct ctl_selection;
struct ctl_selection_root { int dir,parent; const char *entry; };
typedef int (*audit_fn)(const char *,void *,void *);
typedef int (*gate_fn)(void *);
typedef int (*declarations_fn)(const struct cfg *,void *);
int ctl_owner_load_at(int,int,const char *,const char *,struct ctl_revision **,char *);
int ctl_owner_apply_anchored(int,int,const char *,const char *,const struct ctl_revision *,
                           const char *,size_t,int,audit_fn,void *,gate_fn,void *,declarations_fn,void *,char *);
void ctl_owner_release(struct ctl_revision *);
int ctl_selection_target(const struct ctl_selection_root *,const char *);
struct ctl_selection *ctl_selection_acquire(void *,const struct ctl_selection_root *);
void ctl_selection_release(struct ctl_selection *);
int ctl_selection_current(const struct ctl_selection *);
size_t ctl_selection_count(const struct ctl_selection *);
const char *ctl_selection_name(const struct ctl_selection *,size_t);
int ctl_selection_public(const struct ctl_selection *,size_t,char *);
static struct ctl_selection_root roots[3];
static struct ctl_selection *catalog;
static int fault;
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    if(S_ISREG(st.st_mode)&&fault) {
        int mode=fault; fault=0;
        if(mode==3) {
            assert(!renameat(roots[2].parent,roots[2].entry,roots[2].parent,"retired-meta"));
            assert(!mkdirat(roots[2].parent,roots[2].entry,0700));
        } else {
            const char *name=mode==1?".appmeta":mode==2?"peer.sh":".meta-new";
            int dir=mode==2?roots[0].dir:roots[2].dir;
            int file=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);
            assert(file>=0);
            const char *text=mode==1?"peer.sh|2\n":mode==2?"# LX06-LOCAL-CHANNEL: priority\n":"peer.sh|1\n";
            assert(write(file,text,strlen(text))==(ssize_t)strlen(text)); close(file);
            if(mode==4) assert(!renameat(dir,name,dir,".appmeta"));
        }
    }
    return __real_fsync(fd);
}
static int audit(const char *candidate,void *scope,void *ctx) {
    (void)ctx; assert(!catalog);
    catalog=ctl_selection_acquire(scope,roots); assert(catalog);
    assert(strstr(candidate,"offline_unverified"));
    assert(ctl_selection_count(catalog)==2);
    char out[CFG_BYTES+1];
    for(size_t i=0;i<ctl_selection_count(catalog);i++) {
        const char *name=ctl_selection_name(catalog,i);
        if(!name) continue;
        assert(!strcmp(name,"peer.sh")); assert(!ctl_selection_public(catalog,i,out));
        assert(strstr(out,"offline_unverified")); assert(!strstr(out,"fixture_private"));
    }
    memset(out,'x',sizeof(out));
    assert(ctl_selection_public(catalog,SIZE_MAX,out)==-1);
    for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    assert(!ctl_selection_name(catalog,SIZE_MAX));
    return 0;
}
static int gate(void *ctx) { (void)ctx; return catalog?ctl_selection_current(catalog):0; }
int main(int argc,char **argv) {
    assert(argc==4);
    int base=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC); assert(base>=0);
    const char *entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);
    }
    assert(ctl_selection_target(roots,argv[2])==1);
    assert(!ctl_selection_acquire(NULL,roots)); ctl_selection_release(NULL);
    assert(ctl_selection_current(NULL)==-1); assert(!ctl_selection_count(NULL));
    assert(!ctl_selection_name(NULL,0));
    char out[CFG_BYTES+1],request[256]; struct ctl_revision *revision=NULL;
    assert(!ctl_owner_load_at(roots[1].dir,base,"uploads",argv[2],&revision,out));
    for(int i=0;i<20;i++) {
        snprintf(request,sizeof(request),"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go%d => stop\"}}",i);
        assert(!ctl_owner_apply_anchored(roots[1].dir,base,"uploads",argv[2],revision,request,strlen(request),0,
                                       audit,NULL,gate,NULL,NULL,NULL,out));
        assert(!ctl_selection_current(catalog)); ctl_selection_release(catalog); catalog=NULL;
    }
    fault=atoi(argv[3]); assert(fault>=1&&fault<=4);
    strcpy(request,"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"fault => stop\"}}");
    memset(out,'x',sizeof(out));
    assert(ctl_owner_apply_anchored(roots[1].dir,base,"uploads",argv[2],revision,request,strlen(request),0,
                                  audit,NULL,gate,NULL,NULL,NULL,out)==-4);
    for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    assert(ctl_selection_current(catalog)==-1); ctl_selection_release(catalog);
    ctl_owner_release(revision);
    for(unsigned i=0;i<3;i++) close(roots[i].dir);
    close(base); return 0;
}
