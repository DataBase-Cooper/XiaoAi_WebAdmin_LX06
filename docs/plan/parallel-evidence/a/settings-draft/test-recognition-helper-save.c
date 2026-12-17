/* TMP-only entry; model/permission/session/caps callbacks remain stubs. */
int rh_fixture_apply(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *raw,size_t size,const char *patch,const char *ctl,
        int restoring,int preview,ctl_scoped_audit audit,ctl_owner_gate gate,
        const char *wake,const char *locks,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],char *a,char *b,struct rec_unbind_receipt *receipt) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_helper_save_loaded(scripts,parent,entry,name,revision,"fixture_rec",raw,size,
        patch,strlen(patch),ctl,ctl?strlen(ctl):0,restoring,preview,rr_resolve,rr_ready,NULL,
        audit,NULL,gate,NULL,wake,locks,&provider,a,b,receipt);
}
int rh_buffers_clear(void) {
    for(size_t i=0;i<sizeof(values);i++) if(((unsigned char *)values)[i]) return 0;
    for(size_t i=0;i<sizeof(present);i++) if(((unsigned char *)present)[i]) return 0;
    for(size_t i=0;i<sizeof(output);i++) if(((unsigned char *)output)[i]) return 0;
    return !used;
}
int rh_private_clear(void) {return rh_buffers_clear()&&!rec_unbind_active;}
#ifdef REC_HELPER_RUNNER
#include <assert.h>
void ru_io_config(const char *,int);
void rc_io_fault(const char *,int);
static int rh_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static void rh_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int rh_allowed(void *ctx) {(void)ctx;return 0;}
static int rh_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&!strstr(public,"fixture_private"));
    struct ctl_owner_edit *o=scope;
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    fd=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    assert(fd>=0&&flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    assert(strlen(argv[1])+40<sizeof(path));snprintf(path,sizeof(path),"%s/native-helper",argv[1]);
    assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-helper/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);rh_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-helper/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-helper/locks",argv[1]);
    const char *script="# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\n"
        "# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"Fixture\",\"fields\":["
        "{\"name\":\"label\",\"label\":\"Label\",\"type\":\"text\"},"
        "{\"name\":\"credential\",\"label\":\"Credential\",\"type\":\"password\"}],"
        "\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"label\",\"credential\"]}]}\n"
        "# LX06-EXTENSION-END\nexit 2\n";
    const char *request="{\"action\":\"save\",\"values\":{\"label\":\"edited\",\"credential\":\"\"}}";
    size_t size=strlen(request);char *raw=malloc(size),*a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);
    assert(raw&&a&&b);memcpy(raw,request,size);int count=0,fds=rh_fds();
    for(unsigned loop=0;loop<20;loop++) for(int mode=0;mode<6;mode++) {
        unsigned selected=loop%2;unlinkat(roots[1-selected].dir,"target.sh",0);
        rh_write(roots[selected].dir,"target.sh",script);
        rh_write(store,"target.sh.json","{\"credential\":\"fixture_private\",\"opaque\":\"keep\"}");
        rh_write(wake,"official_bind","target.sh\n");
        struct ctl_revision *r=NULL;wo_fault(0);ro_fault(0);rr_config(1,0,0);rc_io_fault("",0);ru_io_config(wake_path,0);
        assert(!ctl_owner_load_rooted(roots[selected].dir,base,entries[selected],"target.sh",&r,chains[selected],a));
        if(mode==1) wo_fault(1);else if(mode==2) wo_fault(2);else if(mode==3) ru_io_config(wake_path,1);
        else if(mode==4) ru_io_config(wake_path,2);
        struct rec_unbind_receipt receipt;memset(a,'Z',CFG_BYTES+1);memset(b,'Z',CFG_BYTES+1);
        int rc=rh_fixture_apply(roots[selected].dir,base,entries[selected],"target.sh",r,raw,size,
            "{\"official.mode\":\"off\"}",NULL,0,mode==5,rh_audit,rh_allowed,
            wake_path,lock_path,roots,chains,a,b,&receipt);
        assert(mode==1?rc<0:rc==(mode==2||mode==4?1:mode==3?2:0));
        char record[CFG_BYTES+1];assert(cfg_store_read(store,"target.sh",record)==1);
        assert(strstr(record,"fixture_private")&&strstr(record,"keep"));
        assert((strstr(record,"edited")!=NULL)==(mode!=1&&mode!=5));
        if(rc) for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]=='Z'&&b[i]=='Z');
        struct stat st;assert(!fstatat(wake,"official_bind",&st,AT_SYMLINK_NOFOLLOW));
        assert(st.st_size==((mode==0||mode==4)?0:10));
        ctl_owner_release(r);assert(rh_private_clear()&&rh_fds()==fds);
        assert(!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());count++;
    }
    free(raw);free(a);free(b);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 helper cycles; cases=%d original_validation=1 same_joint_owner=1 both_locks=1 zero_matcher=1 fd_stable=1\n",count);
    return 0;
}
#endif
