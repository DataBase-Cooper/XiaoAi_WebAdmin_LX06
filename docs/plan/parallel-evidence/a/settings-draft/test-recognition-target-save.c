/* Synthetic native save/restore with complete audit, no Python/device owner. */
#ifdef RTS_RUNNER
static int rts_apply(struct ctl_selection_root roots[3],struct ctl_store_root *chains[3],
        int base,const char *patch,size_t budget,int expected) {
    struct rtv_snapshot *loaded=NULL,*out=NULL;
    rtp_mode=0;rtv_test_fault(0);
    assert(!recognition_target_view_load(roots[1].dir,base,"uploads","target.sh",chains[1],
                                        rtp_gate,NULL,GSV_BYTES,&loaded));
    int initial=rtp_fds();rtp_mode=expected;rtp_visits=0;
    char a[CFG_BYTES+1],b[CFG_BYTES+1];memset(a,0x5a,sizeof(a));memset(b,0x5a,sizeof(b));
    rtv_test_fault(expected==3);
    int rc=recognition_target_save(roots[1].dir,base,"uploads","target.sh",loaded,
        "fixture_rec",NULL,patch,strlen(patch),NULL,0,0,0,rr_resolve,rr_ready,NULL,
        rtp_audit,NULL,rtp_gate,NULL,a,b,roots,chains,budget,&out);
    assert(!loaded->revision->record_ready);
    if(!expected) {
        assert(!rc&&out&&rtp_visits==1&&!strcmp(a,"{}"));
        size_t bytes=0;assert(recognition_target_preview_data(out,&bytes)&&bytes>CFG_BYTES);
        assert(!strstr(out->data,"synthetic_private")&&!strstr(out->data,"opaque_body"));
        assert(strstr(b,strstr(patch,"$restore")?"\"dispatch\":\"listen\"":"\"dispatch\":\"direct\""));
        recognition_target_view_close(out);out=NULL;
    } else {
        assert(rc&&!out);
        for(size_t i=0;i<sizeof(a);i++) assert(a[i]==0x5a&&b[i]==0x5a);
    }
    /* Same native handle cannot write again, including after rejection. */
    assert(recognition_target_save(roots[1].dir,base,"uploads","target.sh",loaded,
        "fixture_rec",NULL,patch,strlen(patch),NULL,0,0,0,rr_resolve,rr_ready,NULL,
        rtp_audit,NULL,rtp_gate,NULL,a,b,roots,chains,GSV_BYTES,&out)==-1&&!out);
    assert(rtv_test_live()==1&&rtp_fds()==initial&&!ro_memory(1)&&!ro_memory(2));
    assert(recognition_declaration_current()==-1);
    rtv_test_fault(0);recognition_target_view_close(loaded);assert(!rtv_test_live());
    return rc;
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
    int initial=rtp_fds();
    for(int loop=0;loop<20;loop++) {
        for(int mode=1;mode<5;mode++)
            assert(rts_apply(roots,chains,base,"{\"local.mode\":\"off\"}",mode==4?1:GSV_BYTES,mode));
        assert(!rts_apply(roots,chains,base,"{\"local.mode\":\"off\"}",GSV_BYTES,0));
        assert(!rts_apply(roots,chains,base,"{\"$restore\":[\"local\"]}",GSV_BYTES,0));
        assert(rtp_fds()==initial);
    }
    for(unsigned i=0;i<3;i++) {ctl_path_root_release(chains[i]);assert(!close(roots[i].dir));}
    assert(!close(base));
    puts("{\"loops\":20,\"saves\":20,\"restores\":20,\"refusals\":80,"
         "\"fd_stable\":true,\"wiped\":true,\"explicit_reread\":true}");
    return 0;
}
#endif
