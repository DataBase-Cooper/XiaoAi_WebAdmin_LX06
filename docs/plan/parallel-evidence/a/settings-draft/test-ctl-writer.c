/* Host-only contention at the actual final guard -> rename boundary.
 * The child execs a new process; no inherited flock open description survives.
 * File mutations are synthetic primitives, not a replacement webd uploader. */
#define _GNU_SOURCE
#include "ctl-config.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
struct ctl_revision; struct ctl_selection; struct ctl_store_root;
struct ctl_selection_root { int dir,parent; const char *entry; };
typedef int (*gate_fn)(void *);
typedef int (*audit_fn)(const char *,void *,void *);
typedef int (*declarations_fn)(const struct cfg *,void *);
typedef int (*mutation_fn)(void *,void *);
int ctl_writer_run(mutation_fn,void *,gate_fn,void *,int *);
int ctl_writer_current(void *);
int ctl_writer_store(void *);
int ctl_writer_lock(void *);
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
static const char *program,*basepath,*operation,*script;
static int injected,armed;
static int record(const char *current,char next[CFG_BYTES+1],void *ctx) {
    (void)current; (void)ctx; strcpy(next,"{\"model\":\"writer\"}"); return 0;
}
static int mutation(void *scope,void *ctx) {
    (void)ctx;
    assert(!ctl_writer_current(scope));
    int store=ctl_writer_store(scope),lock=ctl_writer_lock(scope);
    assert(store>=0&&lock>=0);
    assert((fcntl(store,F_GETFD)&FD_CLOEXEC)&&(fcntl(lock,F_GETFD)&FD_CLOEXEC));
    if(!strcmp(operation,"record"))
        return cfg_store_transaction_locked(store,lock,"peer.sh",record,NULL);
    char path[4096];
    snprintf(path,sizeof(path),"%s/%s",basepath,!strcmp(operation,"metadata")?"metadata":"uploads");
    int dir=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC); assert(dir>=0);
    assert(!ctl_writer_current(scope));
    int rc=!strcmp(operation,"delete")?unlinkat(dir,"peer.sh",0):
        renameat(dir,"staged",dir,!strcmp(operation,"metadata")?".appmeta":"peer.sh");
    if(!rc) rc=fsync(dir);
    close(dir); return rc;
}
static int child(void) {
    pid_t pid=fork(); assert(pid>=0);
    if(!pid) { execl(program,program,"writer",basepath,operation,(char *)NULL); _exit(127); }
    int status;
    assert(waitpid(pid,&status,0)==pid&&WIFEXITED(status));
    return WEXITSTATUS(status);
}
int __real_renameat(int,const char *,int,const char *);
int __wrap_renameat(int a,const char *from,int b,const char *to) {
    char name[80]; snprintf(name,sizeof(name),"%s.json",script?script:"");
    if(armed&&!strcmp(to,name)) {
        armed=0; assert(strstr(from,".new"));
        /* All final native checks have returned. A cooperating writer must
         * still fail here, before the real target rename, without mutation. */
        assert(child()==75); injected++;
    }
    return __real_renameat(a,from,b,to);
}
static int audit(const char *candidate,void *scope,void *ctx) {
    (void)ctx; assert(!catalog&&strstr(candidate,"offline_unverified"));
    catalog=ctl_selection_acquire_rooted(scope,roots,chains); assert(catalog);
    assert(child()==75); /* native lock already held during audit */
    return 0; /* Semantic matcher/K3 audit tested separately by Python owner. */
}
static int gate(void *ctx) { (void)ctx; return catalog?ctl_selection_current(catalog):0; }
int main(int argc,char **argv) {
    assert(argc>=4); program=argv[0]; basepath=argv[2]; operation=argv[3];
    if(!strcmp(argv[1],"writer")) {
        int result=123,rc=ctl_writer_run(mutation,NULL,NULL,NULL,&result);
        if(rc) { assert(rc==-1&&result==123); return 75; }
        assert(!result); return 0;
    }
    assert(argc==5&&!strcmp(argv[1],"parent")); script=argv[4];
    int flags=O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC;
    int base=open(basepath,flags); assert(base>=0);
    const char *entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],flags),base,entries[i]};
        assert(roots[i].dir>=0);
        char path[4096]; snprintf(path,sizeof(path),"%s/%s",basepath,entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir); assert(chains[i]);
    }
    struct ctl_revision *revision=NULL; char out[CFG_BYTES+1],body[256];
    assert(!ctl_owner_load_rooted(roots[1].dir,base,"uploads",script,&revision,chains[1],out));
    for(int i=0;i<20;i++) {
        snprintf(body,sizeof(body),"{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go%d => stop\"}}",i);
        armed=1;
        assert(!ctl_owner_apply_anchored(roots[1].dir,base,"uploads",script,revision,body,strlen(body),0,
                                        audit,NULL,gate,NULL,NULL,NULL,out));
        assert(!armed&&injected==i+1&&strstr(out,"go"));
        /* Native apply returned; catalog still owns the original lock. */
        assert(child()==75);
        ctl_selection_release(catalog); catalog=NULL;
    }
    ctl_owner_release(revision);
    for(unsigned i=0;i<3;i++) { close(roots[i].dir); ctl_path_root_release(chains[i]); }
    close(base);
    /* Now, and only now, the exact same child mutation is allowed. */
    assert(!child());
    return 0;
}
