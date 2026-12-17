/* Synthetic consumer only; no CLI/HTTP registration. */
int rs_fixture_show(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,ctl_scoped_audit audit,ctl_owner_gate gate,
        const char *wake,const char *locks,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],char *public,char *ctl,char *rec) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_helper_show_loaded(scripts,parent,entry,name,revision,"fixture_rec",
        rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,wake,locks,&provider,public,ctl,rec);
}
#ifdef REC_HELPER_SHOW_ORIGINAL
int main(int argc,char **argv) {return rr_original_helper_main(argc,argv);}
#endif
#ifdef REC_HELPER_SHOW_RUNNER
#include <assert.h>
static int rs_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static void rs_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int rs_mode,rs_allowed=1;
static int rs_gate(void *ctx) {(void)ctx;return rs_allowed?0:-1;}
static int rs_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&!strstr(public,"fixture_private")&&rh_buffers_clear());
    struct ctl_owner_edit *o=scope;
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    fd=openat(rec_unbind_active->wake->mutation->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);
    assert(fd>=0&&flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    if(rs_mode==1) return -1;
    if(rs_mode==2) rs_allowed=0;
    if(rs_mode==3) rs_write(o->scripts,o->name,"# changed during audit\nexit 2\n");
    if(rs_mode==4) rs_write(o->store,"target.sh.json","{\"label\":\"newer\"}");
    return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    assert(strlen(argv[1])+40<sizeof(path));snprintf(path,sizeof(path),"%s/native-show",argv[1]);
    assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-show/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);rs_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-show/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-show/locks",argv[1]);
    const char *script="# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\n"
        "# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"Fixture\",\"fields\":["
        "{\"name\":\"label\",\"label\":\"Label\",\"type\":\"text\",\"default\":\"default\"},"
        "{\"name\":\"credential\",\"label\":\"Credential\",\"type\":\"password\"}],"
        "\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"label\",\"credential\"]}]}\n"
        "# LX06-EXTENSION-END\nexit 2\n";
    const char *saved="{\"credential\":\"fixture_private\",\"label\":\"saved\",\"opaque\":\"keep\"}";
    char *public=malloc(EXT_EVENT_CAP+1),*ctl=malloc(CFG_BYTES+1),*rec=malloc(CFG_BYTES+1);
    assert(public&&ctl&&rec);int fds=rs_fds(),count=0;
    for(unsigned loop=0;loop<20;loop++) for(rs_mode=0;rs_mode<5;rs_mode++) {
        unsigned selected=loop%2;unlinkat(roots[1-selected].dir,"target.sh",0);
        rs_write(roots[selected].dir,"target.sh",script);rs_write(store,"target.sh.json",saved);
        rs_write(wake,"official_bind","target.sh\n");rs_allowed=1;
        struct ctl_revision *r=NULL;wo_fault(0);ro_fault(0);rr_config(1,0,0);
        assert(!ctl_owner_load_rooted(roots[selected].dir,base,entries[selected],"target.sh",&r,chains[selected],ctl));
        memset(public,'Z',EXT_EVENT_CAP+1);memset(ctl,'Z',CFG_BYTES+1);memset(rec,'Z',CFG_BYTES+1);
        int rc=rs_fixture_show(roots[selected].dir,base,entries[selected],"target.sh",r,rs_audit,rs_gate,
            wake_path,lock_path,roots,chains,public,ctl,rec);
        assert(rs_mode?rc<0:rc==0);
        if(rs_mode) {
            for(size_t i=0;i<EXT_EVENT_CAP+1;i++) assert(public[i]=='Z');
            for(size_t i=0;i<CFG_BYTES+1;i++) assert(ctl[i]=='Z'&&rec[i]=='Z');
        } else assert(strstr(public,"saved")&&!strstr(public,"credential")&&!strstr(public,"opaque"));
        char record[CFG_BYTES+1];assert(cfg_store_read(store,"target.sh",record)==1);
        assert(!strcmp(record,rs_mode==4?"{\"label\":\"newer\"}":saved));
        struct stat st;assert(!fstatat(wake,"official_bind",&st,AT_SYMLINK_NOFOLLOW)&&st.st_size==10);
        ctl_owner_release(r);assert(rh_private_clear()&&rs_fds()==fds);
        assert(!ro_memory(1)&&!ro_memory(2)&&!rec_test_calls());count++;
    }
    free(public);free(ctl);free(rec);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 show cycles; cases=%d original_projection=1 same_joint_owner=1 both_locks=1 zero_matcher=1 fd_stable=1\n",count);
    return 0;
}
#endif
