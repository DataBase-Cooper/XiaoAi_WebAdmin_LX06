/* Synthetic directory reviewer; real original full native read/locks/writer. */
#ifdef TOB_RUNNER
static const char *tob_test_wake,*tob_test_locks;
static int tob_test_audit(const char *public,void *scope,void *ctx) {
    int store=cfg_store_open(0);assert(store>=0);
    int fd=openat(store,".lock",O_RDONLY|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);close(fd);close(store);
    char path[4096];snprintf(path,sizeof(path),"%s/lx06-ww-mutate.lock",tob_test_locks);
    fd=open(path,O_RDONLY|O_CLOEXEC);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)&&errno==EWOULDBLOCK);close(fd);
    return rtp_audit(public,scope,ctx);
}
static void tob_test_seed(int dir,const char *name,const char *bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes));assert(!close(fd));
}
int main(int argc,char **argv) {
    assert(argc==4);tob_test_wake=argv[2];tob_test_locks=argv[3];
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
    int initial=rtp_fds(),confirmed=0,uncertain=0,refused=0;
    for(int round=0;round<20;round++) {
        int mode=round%4;rtp_mode=0;ru_io_config(tob_test_wake,0);
        tob_test_seed(store,"target.sh.json","{\"opaque\":\"synthetic_private\"}");
        tob_test_seed(wake,"official_bind","other.sh\n");
        struct rtv_snapshot *loaded=NULL;struct rec_readback_observation observation;
        assert(!recognition_target_joint_read_selected(roots[1].dir,base,names[1],"target.sh",chains[1],
            "fixture_rec",rr_resolve,rr_ready,tob_test_audit,rtp_gate,tob_test_wake,tob_test_locks,
            roots,chains,&loaded,&observation,GSV_BYTES));
        assert(loaded->bytes>CFG_BYTES);
        struct tob_review *review=NULL;struct tob_receipt receipt;
        assert(!target_official_binding(roots[1].dir,base,names[1],"target.sh",loaded,"fixture_rec",
            rr_resolve,rr_ready,NULL,tob_test_audit,NULL,rtp_gate,NULL,roots,chains,tob_test_wake,tob_test_locks,
            GSV_BYTES,&review,0,&receipt));
        assert(review&&!receipt.attempted&&review->binding_kind==REC_BIND_OTHER);
        struct stat before,after;assert(!fstatat(store,"target.sh.json",&before,AT_SYMLINK_NOFOLLOW));
        ru_io_config(tob_test_wake,mode);
        int rc=target_official_binding(roots[1].dir,base,names[1],"target.sh",loaded,"fixture_rec",
            rr_resolve,rr_ready,NULL,tob_test_audit,NULL,rtp_gate,NULL,roots,chains,tob_test_wake,tob_test_locks,
            GSV_BYTES,&review,1,&receipt);
        assert(receipt.attempted&&review->spent&&!loaded->revision->record_ready);
        if(!mode) {assert(!rc&&receipt.renamed&&!receipt.uncertain);confirmed++;}
        else if(mode==2) {assert(rc==1&&receipt.renamed&&receipt.uncertain);uncertain++;}
        else {assert(rc<0&&!receipt.renamed);refused++;}
        assert(!fstatat(store,"target.sh.json",&after,AT_SYMLINK_NOFOLLOW)&&ctl_same_stat(&before,&after));
        assert(target_official_binding(roots[1].dir,base,names[1],"target.sh",loaded,"fixture_rec",
            rr_resolve,rr_ready,NULL,tob_test_audit,NULL,rtp_gate,NULL,roots,chains,tob_test_wake,tob_test_locks,
            GSV_BYTES,&review,1,&receipt)==-1);
        target_official_binding_close(review);recognition_target_view_close(loaded);
        assert(!tob_active&&!rec_unbind_active&&!rtv_test_live()&&!ro_memory(1)&&!ro_memory(2)&&rtp_fds()==initial);
        fprintf(stderr,"official binding round %d mode %d complete\n",round,mode);
    }
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(base);close(wake);close(store);
    printf("{\"loops\":20,\"confirmed\":%d,\"uncertain\":%d,\"refused\":%d,\"fd_stable\":true,"
        "\"wiped\":true,\"settings_unchanged\":true,\"no_replay\":true}\n",confirmed,uncertain,refused);
    return 0;
}
#endif
