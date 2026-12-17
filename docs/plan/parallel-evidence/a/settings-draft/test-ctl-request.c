/* Host-only: pass native request gate DIRECTLY to actual locked transaction. */
#define _GNU_SOURCE
#include "ctl-config.h"
#include "ctl-request.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/socket.h>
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
static struct ctl_http_slot slot;
static struct ctl_http_request request,newer;
static struct timespec now={1,0},deadline={2,0};
static int peers[2],other[2],mode,fault,dependency_fault,clock_fault;
static int clock_now(void *ctx,struct timespec *out) {
    (void)ctx; *out=now; return clock_fault?-1:0;
}
static void inject(void) {
    switch(mode) {
    case 1: case 6: case 7: case 10: case 11: case 13: ctl_http_slot_cancel(&slot); break;
    case 2: case 8: now=deadline; break;
    case 3: assert(!close(peers[1])); peers[1]=-1; break;
    case 4: assert(dup2(other[0],peers[0])==peers[0]); break;
    case 5:
        assert(!ctl_http_request_begin(&newer,&slot,peers[0],&deadline,clock_now,NULL,NULL,NULL));
        break;
    case 9: break;
    case 12: clock_fault=1; break;
    default: abort();
    }
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    int rc=__real_fsync(fd);
    if(!rc&&fault&&((mode==6||mode==13)?S_ISDIR(st.st_mode):S_ISREG(st.st_mode))) {
        fault=0; inject();
        if(mode==13) { errno=EIO; return -1; } /* Real sync happened; inject reported error. */
    }
    return rc;
}
static int dependency(void *ctx) {
    (void)ctx;
    if(catalog&&dependency_fault) {
        dependency_fault=0; inject();
        if(mode==9) return -1;
    }
    return catalog?ctl_selection_current(catalog):0;
}
static int audit(const char *candidate,void *scope,void *ctx) {
    (void)ctx; assert(!catalog);
    catalog=ctl_selection_acquire_rooted(scope,roots,chains); assert(catalog);
    assert(strstr(candidate,"offline_unverified"));
    if(mode==10||mode==11) inject();
    return 0; /* Candidate semantics separately exercised by original matcher/K3. */
}
static int save(int base,const char *name,struct ctl_revision *revision,const char *body,int restoring,char *out) {
    assert(!ctl_http_request_begin(&request,&slot,peers[0],&deadline,clock_now,NULL,dependency,NULL));
    assert(!ctl_http_request_start(&request));
    int rc=ctl_owner_apply_anchored(roots[1].dir,base,"uploads",name,revision,body,strlen(body),restoring,
                                  audit,NULL,ctl_http_request_gate,&request,NULL,NULL,out);
    /* Release the same dependency owner/lock before the request object retires. */
    assert(catalog); ctl_selection_release(catalog); catalog=NULL;
    ctl_http_request_finish(&request);
    assert(ctl_http_request_start(&request)==CTL_REQUEST_USED);
    return rc;
}
int main(int argc,char **argv) {
    assert(argc==4); int selected=atoi(argv[3]); assert(selected>=1&&selected<=13);
    assert(!socketpair(AF_UNIX,SOCK_STREAM,0,peers));
    assert(!socketpair(AF_UNIX,SOCK_STREAM,0,other));
    int flags=O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW;
    int base=open(argv[1],flags); assert(base>=0);
    const char *entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],flags),base,entries[i]};
        assert(roots[i].dir>=0);
        char path[4096];
        assert(snprintf(path,sizeof(path),"%s/%s",argv[1],entries[i])<(int)sizeof(path));
        chains[i]=ctl_path_root_open(path,roots[i].dir); assert(chains[i]);
    }
    char out[CFG_BYTES+1],body[256]; struct ctl_revision *revision=NULL;
    assert(!ctl_owner_load_rooted(roots[1].dir,base,"uploads",argv[2],&revision,chains[1],out));
    for(int i=0;i<20;i++) {
        snprintf(body,sizeof(body),"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go%d => stop\"}}",i);
        assert(!save(base,argv[2],revision,body,0,out));
    }
    mode=selected;
    dependency_fault=mode>=7&&mode<=9;
    fault=!dependency_fault&&mode!=10&&mode!=11;
    strcpy(body,mode==11?"{\"version\":1,\"keys\":[\"LX06-DEMO-CTL\"]}":
                     mode==10?"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go19 => stop\"}}":
                              "{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"fault => stop\"}}");
    memset(out,'x',sizeof(out));
    int rc=save(base,argv[2],revision,body,mode==11,out);
    assert(!fault&&!dependency_fault);
    if(mode==6) { assert(!rc); assert(strstr(out,"fault => stop")); }
    else {
        assert(rc==(mode==13?1:-4)); /* Preserve original uncertain durability. */
        for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    }
    if(mode==5) { /* Old finish did not detach/retire a replacement request. */
        assert(slot.active==&newer); assert(!ctl_http_request_start(&newer));
        ctl_http_request_finish(&newer);
    }
    assert(!slot.active);
    assert(fcntl(peers[0],F_GETFD)>=0); /* Still borrowed even on refusal. */
    ctl_owner_release(revision);
    for(unsigned i=0;i<3;i++) { close(roots[i].dir); ctl_path_root_release(chains[i]); }
    close(base); close(peers[0]); if(peers[1]>=0) close(peers[1]);
    close(other[0]); close(other[1]);
    return 0;
}
