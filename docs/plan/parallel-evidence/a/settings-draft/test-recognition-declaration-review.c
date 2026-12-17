/* Native ORIGINAL save/restore callbacks; no Python reviewer or real owner. */
#ifdef REC_SELECTION_RUNNER
static int rdn_mode,rdn_visits,rdn_finishes;
static void *rdn_scope;
static int rdn_kind(const char *script,const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;assert(script&&app);*kind=CFG_SESSION_SILENT;return 0;
}
static int rdn_visit(const char *script,const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t bytes,void *ctx) {
    (void)ctx;assert(script&&cfg&&table&&bytes==strlen(record));
    assert(!recognition_declaration_current());rdn_visits++;
    if(!strcmp(script,"target.sh")) {
        assert(!strcmp(cfg_value(cfg,"LX06-LOCAL-CHANNEL"),"播放{query}"));
        assert(!strstr(record,"fixture_rec")&&!strstr(record,"lx06_ctl_v1"));
        assert(strstr(record,"retained"));
    }
    if(rdn_mode==3) {
        struct rdn_summary ignored;
        assert(recognition_declaration_review(rdn_scope,"target.sh",NULL,NULL,NULL,NULL,&ignored));
        /* Deliberately ignore this nested refusal: outer MUST still fail. */
    }
    return 0;
}
static int rdn_finish_test(void *ctx) {(void)ctx;rdn_finishes++;return rdn_mode==1?-1:0;}
static int rdn_native_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&scope);rdn_scope=scope;
    if(rdn_mode==4) return 0; /* Omitting full review cannot pass the seam. */
    struct rdn_summary result;memset(&result,0x5a,sizeof(result));
    int rc=recognition_declaration_review(scope,"target.sh",rdn_kind,rdn_visit,rdn_finish_test,NULL,&result);
    if(rc) {
        const unsigned char *p=(const unsigned char *)&result;
        for(size_t i=0;i<sizeof(result);i++) assert(p[i]==0x5a);
    } else {
        assert(result.scripts==2&&result.apps==2&&result.channel_only==1&&result.projections==3);
    }
    if(rdn_mode==2) {
        assert(!rc);
        assert(recognition_declaration_review(scope,"target.sh",rdn_kind,rdn_visit,rdn_finish_test,NULL,&result));
        return 0; /* Ignoring duplicate review still poisons original audit. */
    }
    return rc;
}
static int rdn_apply_native(int parent,const struct ctl_selection_root roots[3],
        struct ctl_store_root *const chains[3],struct ctl_revision *r,int preview,char *a,char *b) {
    static const char changes[]="{\"$restore\":[\"local\"]}";
    static const char ctl[]="{\"version\":1,\"keys\":[\"LX06-LOCAL-CHANNEL\"]}";
    return rec_selection_apply_loaded(roots[1].dir,parent,roots[1].entry,"target.sh",r,
        "fixture_rec",NULL,changes,sizeof(changes)-1,ctl,sizeof(ctl)-1,1,preview,
        rr_resolve,rr_ready,NULL,rdn_native_audit,NULL,NULL,NULL,a,b,roots,chains);
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096];assert(strlen(argv[1])+60<sizeof(path));
    snprintf(path,sizeof(path),"%s/native-declaration",argv[1]);assert(!mkdir(path,0700)||errno==EEXIST);
    int base=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC),store=cfg_store_open(0);assert(base>=0&&store>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const entries[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        assert(!mkdirat(base,entries[i],0700)||errno==EEXIST);
        roots[i]=(struct ctl_selection_root){openat(base,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,entries[i]};
        assert(roots[i].dir>=0);
        snprintf(path,sizeof(path),"%s/native-declaration/%s",argv[1],entries[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);int fds=rs_fds();
    for(int loop=0;loop<20;loop++) {
        rs_write(roots[1].dir,"target.sh","# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n");
        rs_write(roots[0].dir,"peer.sh","# LX06-PHONE-APPS: first,last\n"
            "# LX06-FIRST-CTL: pause => pause\n# LX06-LAST-CTL: stop => stop\nexit 2\n");
        rs_write(store,"target.sh.json","{\"opaque\":\"retained\",\"fixture_rec\":\"{\\\"channels\\\":{\\\"local\\\":{\\\"mode\\\":\\\"off\\\"}}}\","
            "\"lx06_ctl_v1\":\"{\\\"LX06-LOCAL-CHANNEL\\\":\\\"\\\"}\"}");
        rr_config(1,0,0);wo_fault(0);ro_fault(0);
        struct ctl_revision *r=NULL;
        assert(!ctl_owner_load_rooted(roots[1].dir,base,entries[1],"target.sh",&r,chains[1],a));
        int loaded_fds=rs_fds(); /* Loaded original revision owns retained FDs. */
        for(rdn_mode=0;rdn_mode<=4;rdn_mode++) {
            rdn_visits=rdn_finishes=0;memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            int rc=rdn_apply_native(base,roots,chains,r,1,a,b);
            if(rdn_mode) {assert(rc==-3);rs_sentinels(a,b);}
            else {assert(!rc&&rdn_visits==3&&rdn_finishes==1);assert(strstr(b,"\"dispatch\":\"listen\""));}
            assert(recognition_declaration_current()==-1);
            assert(!ro_memory(1)&&!ro_memory(2)&&rs_fds()==loaded_fds);
        }
        rdn_mode=0;assert(!rdn_apply_native(base,roots,chains,r,0,a,b));
        char record[CFG_BYTES+1];assert(cfg_store_read(store,"target.sh",record)==1);
        assert(strstr(record,"retained")&&!strstr(record,"fixture_rec")&&!strstr(record,"lx06_ctl_v1"));
        ctl_owner_release(r);assert(!ro_memory(1)&&!ro_memory(2)&&rs_fds()==fds);
    }
    assert(!rec_test_calls());free(a);free(b);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);close(roots[i].dir);}
    close(store);close(base);
    puts("20 recognition declaration cycles; 120 original preview/save attempts; final candidate; 4 refusal modes; summary/output sentinels; FD stable");
    return 0;
}
#endif
