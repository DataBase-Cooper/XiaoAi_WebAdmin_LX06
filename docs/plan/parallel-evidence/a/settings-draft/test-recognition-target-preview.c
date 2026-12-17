/* Synthetic native full preview lifecycle; no Python reviewer/device owner. */
#ifdef RTP_RUNNER
#include <assert.h>
#include <dirent.h>
static int rtp_mode,rtp_visits;
static int rtp_gate(void *ctx) {(void)ctx;return rtp_mode==2?-1:0;}
static int rtp_kind(const char *script,const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)ctx;assert(script&&app);*kind=CFG_SESSION_SILENT;return 0;
}
static int rtp_visit(const char *script,const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t bytes,void *ctx) {
    (void)ctx;assert(script&&cfg&&table&&bytes==strlen(record));
    assert(!recognition_declaration_current());rtp_visits++;return 0;
}
static int rtp_finish(void *ctx) {(void)ctx;return rtp_mode==1?-1:0;}
static int rtp_audit(const char *public,void *scope,void *ctx) {
    (void)ctx;assert(public&&scope&&strlen(public)>CFG_BYTES);
    assert(!strstr(public,"synthetic_private")&&!strstr(public,"opaque_body"));
    struct rdn_summary summary;
    int rc=recognition_declaration_review(scope,"target.sh",rtp_kind,rtp_visit,rtp_finish,NULL,&summary);
    if(!rc) assert(summary.scripts==1&&summary.apps==1&&summary.projections==1);
    return rc;
}
static int rtp_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==2);char path[4096];assert(strlen(argv[1])+20<sizeof(path));
    int base=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(base>=0);
    struct ctl_selection_root roots[3];struct ctl_store_root *chains[3];
    static const char *const names[]={"persistent","uploads","metadata"};
    for(unsigned i=0;i<3;i++) {
        roots[i]=(struct ctl_selection_root){openat(base,names[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC),base,names[i]};
        assert(roots[i].dir>=0);snprintf(path,sizeof(path),"%s/%s",argv[1],names[i]);
        chains[i]=ctl_path_root_open(path,roots[i].dir);assert(chains[i]);
    }
    int initial=rtp_fds();size_t payload=0;
    char *a=malloc(CFG_BYTES+1),*b=malloc(CFG_BYTES+1);assert(a&&b);
    for(int loop=0;loop<20;loop++) {
        rtp_mode=0;struct rtv_snapshot *loaded=NULL;
        assert(!recognition_target_view_load(roots[1].dir,base,names[1],"target.sh",chains[1],
                                            rtp_gate,NULL,GSV_BYTES,&loaded));
        int retained=rtp_fds();char record[CFG_BYTES+1];strcpy(record,loaded->revision->record);
        for(int mode=0;mode<5;mode++) {
            rtp_mode=mode;rtp_visits=0;struct rtv_snapshot *out=NULL;
            memset(a,0x5a,CFG_BYTES+1);memset(b,0x5a,CFG_BYTES+1);
            rtv_test_fault(mode==3);
            const char *patch="{\"local.mode\":\"off\"}";
            int rc=recognition_target_preview(roots[1].dir,base,names[1],"target.sh",loaded,
                "fixture_rec",NULL,patch,strlen(patch),NULL,0,0,1,rr_resolve,rr_ready,NULL,
                rtp_audit,NULL,rtp_gate,NULL,a,b,roots,chains,mode==4?1:GSV_BYTES,&out);
            if(!mode) {
                assert(!rc&&out&&rtp_visits==1&&!strcmp(a,"{}"));
                assert(strstr(b,"\"dispatch\":\"direct\""));
                size_t bytes=0;assert(recognition_target_preview_data(out,&bytes)&&bytes>CFG_BYTES);
                payload=bytes;recognition_target_view_close(out);
            } else {
                assert(rc&&!out);
                for(size_t i=0;i<CFG_BYTES+1;i++) assert(a[i]==0x5a&&b[i]==0x5a);
            }
            assert(!strcmp(loaded->revision->record,record));
            assert(rtv_test_live()==1&&rtp_fds()==retained&&!ro_memory(1)&&!ro_memory(2));
            assert(recognition_declaration_current()==-1);
        }
        rtv_test_fault(0);recognition_target_view_close(loaded);
        assert(!rtv_test_live()&&rtp_fds()==initial);
    }
    free(a);free(b);
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);assert(!close(roots[i].dir));}
    assert(!close(base));
    printf("{\"loops\":20,\"full_previews\":20,\"refusals\":80,\"public_bytes\":%zu,"
           "\"fd_stable\":true,\"wiped\":true,\"loaded_record_unchanged\":true}\n",payload);
    return 0;
}
#endif
