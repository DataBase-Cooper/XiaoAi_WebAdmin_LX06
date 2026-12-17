/* TMP-only adapter. Model/caps/gate remain stubs, no production registration. */
int rb_fixture_read(int scripts,int parent,const char *entry,const char *name,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        ctl_scoped_audit audit,ctl_owner_gate gate,const char *wake,const char *locks,
        struct ctl_revision **loaded,char *a,char *b,struct rec_readback_observation *observation) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    int index=ctl_selection_target(roots,name);
    struct ctl_store_root *root=index>=0&&index<2?chains[index]:NULL;
    return rec_readback_rooted(scripts,parent,entry,name,root,"fixture_rec",rr_resolve,rr_ready,NULL,
        audit,NULL,gate,NULL,wake,locks,&provider,loaded,a,b,observation);
}
#ifdef REC_READBACK_RUNNER
#include <assert.h>
void ru_io_config(const char *,int);
void rc_io_fault(const char *,int);
static int rb_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;assert(!closedir(d));return n;
}
static void rb_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int rb_allowed(void *ctx) {(void)ctx;return 0;}
static int rb_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;struct ctl_owner_edit *o=scope;assert(public&&rec_unbind_active);
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    struct wake_mutation_scope *wake=rec_unbind_active->wake->mutation;
    fd=openat(wake->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    assert(strlen(argv[1])+40<sizeof(path));snprintf(path,sizeof(path),"%s/native-readback",argv[1]);
    assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-readback/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);rb_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-readback/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-readback/locks",argv[1]);
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);
    int fds=rb_fds(),observed=0,refused=0;
    for(unsigned loop=0;loop<20;loop++) for(unsigned mode=0;mode<4;mode++) {
        unsigned selected=loop%2;
        unlinkat(roots[1-selected].dir,"target.sh",0);unlinkat(store,"target.sh.json",0);
        rb_write(roots[selected].dir,"target.sh","# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\nexit 2\n");
        rb_write(wake,"official_bind","target.sh\n");
        struct ctl_revision *r=NULL;wo_fault(0);rr_config(1,0,0);rc_io_fault("",0);
        assert(!ctl_owner_load_rooted(roots[selected].dir,base,entries[selected],"target.sh",&r,chains[selected],a));
        ru_io_config(wake_path,(int)mode);struct rec_unbind_receipt receipt;
        int rc=ru_fixture_apply(roots[selected].dir,base,entries[selected],"target.sh",r,
            "{\"official.mode\":\"off\"}",NULL,0,0,rb_audit,rb_allowed,wake_path,lock_path,roots,chains,a,b,&receipt);
        assert(rc==(mode==0?0:mode==2?1:2));ctl_owner_release(r);r=NULL;
        ru_io_config(wake_path,0);
        struct stat before,after;assert(!fstatat(wake,"official_bind",&before,AT_SYMLINK_NOFOLLOW));
        struct rec_readback_observation observation={77,77,77,77};
        /* An unsafe residual node refuses without deleting or repairing it. */
        assert(!renameat(wake,"official_bind",wake,"saved"));assert(!mkfifoat(wake,"official_bind",0600));
        memset(a,'Z',CFG_BYTES+1);memset(b,'Z',CFG_BYTES+1);
        assert(rb_fixture_read(roots[selected].dir,base,entries[selected],"target.sh",roots,chains,
            rb_audit,rb_allowed,wake_path,lock_path,&r,a,b,&observation)<0);
        assert(!r&&observation.binding==77);for(size_t i=0;i<CFG_BYTES+1;i++)assert(a[i]=='Z'&&b[i]=='Z');
        refused++;assert(!unlinkat(wake,"official_bind",0));assert(!renameat(wake,"saved",wake,"official_bind"));
        assert(!rb_fixture_read(roots[selected].dir,base,entries[selected],"target.sh",roots,chains,
            rb_audit,rb_allowed,wake_path,lock_path,&r,a,b,&observation));
        assert(r&&r->record_ready&&observation.official_mode==REC_OFF);
        assert(observation.binding==((mode==1||mode==3)?REC_BIND_TARGET:REC_BIND_EMPTY));
        assert(observation.unbind_required==(mode==1||mode==3));
        assert(!fstatat(wake,"official_bind",&after,AT_SYMLINK_NOFOLLOW));
        assert(before.st_ino==after.st_ino&&before.st_size==after.st_size);
        ctl_owner_release(r);observed++;assert(!rec_unbind_active&&rb_fds()==fds);
    }
    assert(!rec_test_calls());free(a);free(b);
    for(unsigned i=0;i<3;i++){ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 readback cycles; observed=%d refused=%d both_locks=1 zero_matcher=1 fd_stable=1 no_repair=1\n",observed,refused);
    return 0;
}
#endif
