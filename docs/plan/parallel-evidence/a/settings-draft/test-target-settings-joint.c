/* Complete joint entry under ASan/UBSan, synthetic original declaration audit. */
#ifdef RJT_RUNNER
static const char *rjt_wake,*rjt_locks;
static void rjt_seed(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
static int rjt_audit(const char *public,void *scope,void *ctx) {
    int store=cfg_store_open(0);assert(store>=0);
    int lock=openat(store,".lock",O_RDONLY|O_CLOEXEC);assert(lock>=0);
    assert(flock(lock,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);close(lock);close(store);
    char path[4096];assert(strlen(rjt_locks)+32<sizeof(path));
    snprintf(path,sizeof(path),"%s/lx06-ww-mutate.lock",rjt_locks);
    lock=open(path,O_RDONLY|O_CLOEXEC);assert(lock>=0);
    assert(flock(lock,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);close(lock);
    return rtp_audit(public,scope,ctx);
}
int main(int argc,char **argv) {
    assert(argc==4);rjt_wake=argv[2];rjt_locks=argv[3];
    int base=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(base>=0);
    int wake=open(argv[2],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(wake>=0);
    int store=cfg_store_open(0);assert(store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const names[]={"persistent","uploads","metadata"};char path[4096];
    for(unsigned i=0;i<3;i++) {
        roots[i]=(struct ctl_selection_root){openat(base,names[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,names[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/%s",argv[1],names[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    const char *patch="{\"official.mode\":\"off\"}";
    const char *ctl="{\"version\":1,\"values\":{\"LX06-QISHUI-CTL-TIMEOUT\":\"end\"}}";
    int initial=rtp_fds(),cases=0;
    /* Twenty complete lifecycles cover every outcome at least twice. The
     * functional HTTP suite separately repeats combined save/read/adopt. */
    for(int round=0;round<20;round++) {
        int mode=round%8;
        rtp_mode=0;rtv_test_fault(0);ru_io_config(rjt_wake,0);
        rjt_seed(store,"target.sh.json","{}");rjt_seed(wake,"official_bind","target.sh\n");
        struct rtv_snapshot *loaded=NULL,*out=NULL;struct rec_readback_observation obs;
        assert(!recognition_target_joint_read_selected(roots[1].dir,base,names[1],"target.sh",chains[1],
            "fixture_rec",rr_resolve,rr_ready,rjt_audit,rtp_gate,rjt_wake,rjt_locks,
            roots,chains,&loaded,&obs,GSV_BYTES));
        assert(obs.binding==REC_BIND_TARGET&&obs.official_mode==REC_REGEX&&loaded->bytes>CFG_BYTES);
        char a[CFG_BYTES+1],b[CFG_BYTES+1];struct rec_unbind_receipt receipt;
        assert(!recognition_target_joint_apply(roots[1].dir,base,names[1],"target.sh",loaded,
            "fixture_rec",NULL,patch,strlen(patch),ctl,strlen(ctl),0,1,rr_resolve,rr_ready,NULL,
            rjt_audit,NULL,rtp_gate,NULL,a,b,roots,chains,GSV_BYTES,&out,rjt_wake,rjt_locks,&receipt));
        assert(receipt.required&&!receipt.attempted&&loaded->revision->record_ready);
        assert(out->bytes>CFG_BYTES);recognition_target_view_close(out);out=NULL;
        memset(a,0x5a,sizeof(a));memset(b,0x5a,sizeof(b));
        if(mode<4) ru_io_config(rjt_wake,mode);
        if(mode==4) rtv_test_fault(1);
        if(mode==5) rtp_mode=1;
        if(mode==6) rtp_mode=2;
        int rc=recognition_target_joint_apply(roots[1].dir,base,names[1],"target.sh",loaded,
            "fixture_rec",NULL,patch,strlen(patch),ctl,strlen(ctl),0,0,rr_resolve,rr_ready,NULL,
            rjt_audit,NULL,rtp_gate,NULL,a,b,roots,chains,mode==7?1:GSV_BYTES,&out,rjt_wake,rjt_locks,&receipt);
        assert(!loaded->revision->record_ready);
        if(!mode) {assert(!rc&&out&&receipt.attempted);recognition_target_view_close(out);out=NULL;}
        else {
            assert(rc&&!out);
            if(mode<4) assert(rc==(mode==2?1:2)&&receipt.settings_result==0);
            else assert(rc<0);
            for(size_t i=0;i<sizeof(a);i++) assert(a[i]==0x5a&&b[i]==0x5a);
        }
        assert(recognition_target_joint_apply(roots[1].dir,base,names[1],"target.sh",loaded,
            "fixture_rec",NULL,patch,strlen(patch),NULL,0,0,0,rr_resolve,rr_ready,NULL,
            rjt_audit,NULL,rtp_gate,NULL,a,b,roots,chains,GSV_BYTES,&out,rjt_wake,rjt_locks,&receipt)==-1);
        recognition_target_view_close(loaded);loaded=NULL;
        rtp_mode=0;rtv_test_fault(0);ru_io_config(rjt_wake,0);
        struct stat before,after;assert(!fstatat(wake,"official_bind",&before,AT_SYMLINK_NOFOLLOW));
        assert(!recognition_target_joint_read_selected(roots[1].dir,base,names[1],"target.sh",chains[1],
            "fixture_rec",rr_resolve,rr_ready,rjt_audit,rtp_gate,rjt_wake,rjt_locks,
            roots,chains,&loaded,&obs,GSV_BYTES));
        assert(obs.binding==((mode==0||mode==2)?REC_BIND_EMPTY:REC_BIND_TARGET));
        assert(obs.unbind_required==(mode==1||mode==3));
        assert(!fstatat(wake,"official_bind",&after,AT_SYMLINK_NOFOLLOW)&&ctl_same_stat(&before,&after));
        recognition_target_view_close(loaded);
        assert(!rtv_test_live()&&!ro_memory(1)&&!ro_memory(2)&&!rec_unbind_active&&rtp_fds()==initial);cases++;
        fprintf(stderr,"joint round %d mode %d complete\n",round,mode);
    }
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(base);close(wake);close(store);
    printf("{\"loops\":20,\"joint_cases\":%d,\"fd_stable\":true,\"wiped\":true,\"no_replay\":true}\n",cases);
    return 0;
}
#endif
