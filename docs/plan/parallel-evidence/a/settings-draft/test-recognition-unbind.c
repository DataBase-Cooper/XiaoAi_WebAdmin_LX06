/* Native adapter for TMP-only tests. External audit/model/gate are stubs. */
int ru_fixture_apply(int scripts,int parent,const char *entry,const char *name,
        struct ctl_revision *revision,const char *patch,const char *ctl,int restoring,int preview,
        ctl_scoped_audit audit,ctl_owner_gate gate,const char *wake,const char *locks,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const chains[3],
        char *a,char *b,struct rec_unbind_receipt *receipt) {
    struct rec_selection_scope selected={roots,chains,NULL};
    struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
        rec_selection_scripts,rec_selection_release,&selected};
    return rec_unbind_apply_loaded(scripts,parent,entry,name,revision,"fixture_rec",patch,strlen(patch),
        ctl,ctl?strlen(ctl):0,restoring,preview,rr_resolve,rr_ready,NULL,audit,NULL,gate,NULL,
        wake,locks,&provider,a,b,receipt);
}
#ifdef REC_UNBIND_RUNNER
#include <assert.h>
void ru_io_config(const char *,int);
int ru_io_stat(int);
void rc_io_fault(const char *,int);
static int ru_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;assert(!closedir(d));return n;
}
static void ru_write(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int ru_allowed(void *ctx) {(void)ctx;return 0;}
struct ru_race {int kind,fired,wake;struct stat foreign;};
static struct ru_race *ru_racing_active;
static int ru_racing_gate(void *ctx) {
    (void)ctx;struct ru_race *q=ru_racing_active;struct rec_unbind_work *w=rec_unbind_active;
    if(!q->fired&&w&&w->committing&&w->temp_fd>=0) {
        q->fired=1;
        if(q->kind==0) ru_write(q->wake,"official_bind.tmp","other.sh\n");
        else {
            assert(!renameat(q->wake,"official_bind.tmp",q->wake,"displaced.tmp"));
            if(q->kind==1||q->kind==7) ru_write(q->wake,"official_bind.tmp","");
            else if(q->kind==2) ru_write(q->wake,"official_bind.tmp","foreign");
            else if(q->kind==3) assert(!symlinkat("official_bind",q->wake,"official_bind.tmp"));
            else if(q->kind==4) assert(!linkat(q->wake,"official_bind",q->wake,"official_bind.tmp",0));
            else if(q->kind==5) assert(!mkfifoat(q->wake,"official_bind.tmp",0600));
            else if(q->kind==6) assert(!mkdirat(q->wake,"official_bind.tmp",0700));
            assert(!fstatat(q->wake,"official_bind.tmp",&q->foreign,AT_SYMLINK_NOFOLLOW));
        }
    }
    return q->kind==7&&q->fired?-1:0;
}
static int ru_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;struct ctl_owner_edit *o=scope;assert(public&&rec_unbind_active);
    int fd=openat(o->store,".lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));
    struct wake_mutation_scope *wake=rec_unbind_active->wake->mutation;
    fd=openat(wake->locks,"lx06-ww-mutate.lock",O_RDWR|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);assert(!close(fd));return 0;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096],wake_path[4096],lock_path[4096];
    assert(strlen(argv[1])+40<sizeof(path));snprintf(path,sizeof(path),"%s/native-unbind",argv[1]);
    assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/native-unbind/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    assert(!mkdirat(base,"wake",0700)||errno==EEXIST);assert(!mkdirat(base,"locks",0700)||errno==EEXIST);
    int wake=openat(base,"wake",O_RDONLY|O_DIRECTORY|O_CLOEXEC),locks=openat(base,"locks",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(wake>=0&&locks>=0);ru_write(locks,"lx06-ww-mutate.lock","");
    snprintf(wake_path,sizeof(wake_path),"%s/native-unbind/wake",argv[1]);
    snprintf(lock_path,sizeof(lock_path),"%s/native-unbind/locks",argv[1]);
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);int fds=ru_fds(),success=0,partial=0,uncertain=0;
    for(unsigned loop=0;loop<20;loop++) for(unsigned mode=0;mode<4;mode++) {
        unsigned selected=loop%2;
        unlinkat(roots[1-selected].dir,"target.sh",0);unlinkat(store,"target.sh.json",0);
        ru_write(roots[selected].dir,"target.sh","# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\nexit 2\n");
        ru_write(wake,"official_bind","target.sh\n");
        struct ctl_revision *r=NULL;wo_fault(0);rr_config(1,0,0);rc_io_fault("",0);
        assert(!ctl_owner_load_rooted(roots[selected].dir,base,entries[selected],"target.sh",&r,chains[selected],a));
        ru_io_config(wake_path,(int)mode);struct rec_unbind_receipt receipt;
        memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
        int rc=ru_fixture_apply(roots[selected].dir,base,entries[selected],"target.sh",r,
            "{\"official.mode\":\"off\"}",NULL,0,0,ru_audit,ru_allowed,wake_path,lock_path,roots,chains,a,b,&receipt);
        assert(receipt.settings_result==0&&receipt.required&&receipt.attempted);
        char raw[CFG_BYTES+1];assert(cfg_store_read(store,"target.sh",raw)==1&&strstr(raw,"off"));
        if(mode==0) {assert(!rc&&!receipt.binding_result);success++;}
        else {
            assert(rc==(mode==2?1:2));assert(!r->record_ready);
            for(size_t i=0;i<CFG_BYTES+1;i++)assert(a[i]==0x5a&&b[i]==0x5a);
            if(mode==2)uncertain++;else partial++;
        }
        struct stat st;assert(!fstatat(wake,"official_bind",&st,AT_SYMLINK_NOFOLLOW));
        assert(st.st_size==((mode==1||mode==3)?10:0));
        assert(faccessat(wake,"official_bind.tmp",F_OK,0)&&errno==ENOENT);
        assert(ru_io_stat(0)==(mode==1?0:1));
        ru_io_config(wake_path,0);ctl_owner_release(r);r=NULL;
        assert(!ctl_owner_load_rooted(roots[selected].dir,base,entries[selected],"target.sh",&r,chains[selected],a));
        assert(!ru_fixture_apply(roots[selected].dir,base,entries[selected],"target.sh",r,"{}",NULL,0,0,
            ru_audit,ru_allowed,wake_path,lock_path,roots,chains,a,b,&receipt));
        assert(!fstatat(wake,"official_bind",&st,AT_SYMLINK_NOFOLLOW)&&!st.st_size);
        ctl_owner_release(r);assert(!rec_unbind_active&&ru_fds()==fds);
    }
    /* Exercise the actual held-descriptor hooks in ordinary AND sanitizer
     * builds. The original 80 durability cases above remain separately counted. */
    unsigned owned=0;
    unlinkat(roots[1].dir,"target.sh",0);
    ru_write(roots[0].dir,"target.sh","# LX06-OFFICIALWAKEUP: on\n# 小爱通道唤醒词: 暂停\nexit 2\n");
    for(unsigned loop=0;loop<20;loop++) for(int kind=0;kind<12;kind++) {
        unlinkat(store,"target.sh.json",0);
        ru_write(wake,"official_bind","target.sh\n");ru_io_config(wake_path,kind>=8?kind-4:0);
        struct ctl_revision *r=NULL;struct rec_unbind_receipt receipt;struct stat st;
        assert(!ctl_owner_load_rooted(roots[0].dir,base,entries[0],"target.sh",&r,chains[0],a));
        struct ru_race race={.kind=kind,.wake=wake};
        ru_racing_active=&race;
        memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
        int rc=ru_fixture_apply(roots[0].dir,base,entries[0],"target.sh",r,
            "{\"official.mode\":\"off\"}",NULL,0,0,ru_audit,kind<8?ru_racing_gate:ru_allowed,
            wake_path,lock_path,roots,chains,a,b,&receipt);
        ru_racing_active=NULL;
        assert(rc==(kind>=9?1:2)&&receipt.settings_result==0&&receipt.required&&receipt.attempted);
        assert(receipt.binding_result==(kind>=9?1:-1)&&!r->record_ready);
        for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]==0x5a&&b[i]==0x5a);
        if(kind<8) assert(race.fired);
        if(kind>=1&&kind<=7) {
            assert(!fstatat(wake,"official_bind.tmp",&st,AT_SYMLINK_NOFOLLOW));
            assert(st.st_dev==race.foreign.st_dev&&st.st_ino==race.foreign.st_ino&&st.st_mode==race.foreign.st_mode);
        } else if(kind==8) {
            int fd=openat(wake,"official_bind.tmp",O_RDONLY|O_NOFOLLOW|O_CLOEXEC);char raw[8]={0};
            assert(fd>=0&&read(fd,raw,8)==7&&!strcmp(raw,"foreign"));assert(!close(fd));
        } else assert(fstatat(wake,"official_bind.tmp",&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT);
        assert(!fstatat(wake,"official_bind",&st,AT_SYMLINK_NOFOLLOW));
        assert(st.st_size==(kind==10?9:kind>=9?0:10));
        assert(ru_io_stat(2)==(kind>=9?1:0));
        /* Explicit fixture cleanup, never coordinator repair/retry. */
        if(kind==6) assert(!unlinkat(wake,"official_bind.tmp",AT_REMOVEDIR));
        else unlinkat(wake,"official_bind.tmp",0);
        unlinkat(wake,"displaced.tmp",0);ctl_owner_release(r);
        assert(!rec_unbind_active&&ru_fds()==fds);owned++;
    }
    assert(!rec_test_calls());free(a);free(b);
    for(unsigned i=0;i<3;i++){ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(wake);close(locks);close(store);close(base);
    printf("20 unbind cycles; complete=%d partial=%d uncertain=%d explicit_reloads=80 both_locks=1 zero_matcher=1 fd_stable=1\n",success,partial,uncertain);
    printf("owned_temp_cases=%u held_inode=1 foreign_cleanup_refused=1 post_commit_sync=1 fd_stable=1\n",owned);
    return 0;
}
#endif
