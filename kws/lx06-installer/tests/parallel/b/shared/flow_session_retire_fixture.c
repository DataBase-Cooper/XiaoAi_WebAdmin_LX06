/* LX06_TEST_FIXTURE_ONLY: real success/drain/CTL close, tombstone + next WSS. */
#define main previous_log_fixture_main
#include "flow_session_log_fixture.c"
#undef main
static int release_proof=1,new_proof=1,callback_reentry,callback_calls;
static br_flow_session_log *handle;
static int released_owner(void *p,const br_flow_session_log_binding *b){
    (void)p;callback_calls++;
    assert(b->run==1&&b->session_run==91&&b->epoch==7&&b->generation==5);
    if(callback_reentry){
        assert(br_flow_session_log_retire(handle,released_owner,NULL)==-1);
        const br_flow_session_log *out=(void *)1;
        assert(br_flow_session_log_recovery(handle,&out)==-1&&!out);
        assert(br_session_close(&t.core.core.core.transport.session,
            t.core.core.core.transport.session.run,t.core.core.core.transport.session.epoch)<0);
        assert(br_flow_session_poll(&t.core.core.core.adapter,
            t.core.core.core.adapter.run,UINT64_MAX,1)==-1);
    }
    return release_proof;
}
static int both_owner(void *p,const br_flow_session_log_binding *b){
    if(b->run==1)return log_owner(p,b);
    return b->run==2&&b->session_run==92&&b->epoch==8&&b->generation==6?new_proof:0;
}
static int retire(void){return br_flow_session_log_retire(handle,released_owner,NULL);}
static void complete(void){
    first();assert(dispatch(1)==BR_FLOW_WAIT);assert(ready(1)==BR_FLOW_DRAINING);
    assert(tick(109)==BR_CTL_WORK);assert(t.core.core.core.flow.status==BR_FLOW_DONE);
}
static void closed_success(void){
    complete();br_ctl_flow_event e=envelope(BR_DRIVER_FINISH,110);
    assert(df_apply(&t.core,&e)==BR_CTL_WORK_DRAIN);
    /* demo.choose is the fixture's real session=end operation. */
    assert(tick(111)==BR_CTL_CLOSED);
    e=envelope(BR_DRIVER_DISCONNECT,112);(void)df_apply(&t.core,&e);
    assert(tick(113)==BR_CTL_CLOSED);
    assert(!t.core.core.ctl.work_owned&&!t.core.core.ctl.window_owned&&!t.core.core.core.adapter.active);
    assert(!t.core.core.core.transport.session.live&&!t.core.core.core.transport.session.owned);
    assert(t.core.core.core.flow.status==BR_FLOW_DONE);
}
static void clear_old(void){
    br_ctl_flow_event e=envelope(BR_DRIVER_CLEAR,114);assert(df_apply(&t.core,&e)==1);
    assert(!t.core.core.core.adapter.bound&&t.core.core.core.flow.status==BR_FLOW_IDLE);
}
static br_flow_session_log_binding next_binding(void){
    br_flow_session_log_binding b=original();b.run=2;b.session_run=92;b.epoch=8;b.generation=6;
    b.ctl_run=b.cycle=b.job=0;return b;
}
static void next_session(void){
    io_fixture *f=&t.core.core.core;
    assert(io_connect(f,8,200,caps_bytes,caps_size)==1);
    assert(io_session_begin(f,92,200)==1);
    assert(io_begin(f,&def,NULL,0,2,200,"local",NULL)==1);
    assert(io_bind(f,2,92,8,6)==1);
}
static int rebind(const br_flow_session_log_binding *b){
    int rc=br_flow_session_log_rebind(handle,b,&t.core.core.core.adapter,released_owner,NULL);
    erased();return rc;
}
static void reload(void){
    reopen();br_flow_session_log_binding b=original();
    assert(br_flow_session_log_open(&loaded,&t.store,&b,t.work,sizeof(t.work),both_owner,&t)==1);
    handle=&loaded;
}
static void same_disk(unsigned char *data,size_t *n){assert(br_store_read(&t.store,data,1536,n)==1);}
static void cases_retire(unsigned mode){
    if(mode==0){
        closed_success();assert(retire()==1);assert(handle->phase==BR_FLOW_SESSION_LOG_RETIRED);
        clear_old();next_session();br_flow_session_log_binding b=next_binding();assert(rebind(&b)==1);
        assert(handle->phase==BR_FLOW_SESSION_LOG_BOUND&&!handle->readonly);
        assert(io_dispatch(&t.core.core.core,2,3,201,cmds[2])==BR_FLOW_WAIT);
        assert(handle->phase==BR_FLOW_PREPARE&&handle->steps[0].ticket==3);
        assert(t.core.core.core.sends==3&&t.core.core.core.transport.session.epoch==8);
    }else if(mode==1){closed_success();assert(retire()==1);reload();assert(loaded.phase==6);
        clear_old();next_session();br_flow_session_log_binding b=next_binding();assert(rebind(&b)==1);
    }else if(mode>=2&&mode<=4){
        if(mode==2)first();else if(mode==3)complete();else{assert(dispatch(0)==BR_FLOW_WAIT);
            br_ctl_flow_event e=envelope(BR_DRIVER_DISCONNECT,105);(void)df_apply(&t.core,&e);(void)tick(106);}
        assert(retire()==-1&&!handle->blocked&&!callback_calls);
    }else if(mode==5){closed_success();reload();assert(retire()==-1&&!callback_calls);
    }else if(mode>=6&&mode<=8){closed_success();release_proof=mode==6?0:mode==7?2:-1;
        assert(retire()==-1&&!handle->blocked&&handle->phase==BR_FLOW_REAPED);release_proof=1;assert(retire()==1);
    }else if(mode==9){closed_success();callback_reentry=1;assert(retire()==1&&callback_calls==1);
    }else if(mode==10||mode==11){closed_success();fail_sync=mode==10?1:2;assert(retire()==-1&&handle->blocked);
        assert(t.store.poisoned==(mode==11));reload();assert(loaded.phase==(mode==10?BR_FLOW_REAPED:6));
        if(mode==10)assert(retire()==-1);
    }else if(mode==12){closed_success();size_t n;same_disk(saved_bytes,&n);saved_bytes[4]='x';
        assert(!br_store_write(&t.store,saved_bytes,n));assert(retire()==-1&&handle->blocked);
    }else if(mode>=13&&mode<=16){closed_success();assert(retire()==1);clear_old();next_session();
        br_flow_session_log_binding b=next_binding();if(mode==13)b.run=1;if(mode==14)b.session_run=91;
        if(mode==15)b.epoch=7;
        if(mode==16)b.generation=5;
        assert(rebind(&b)==-1&&!handle->blocked);b=next_binding();assert(rebind(&b)==1);
    }else if(mode>=17&&mode<=19){closed_success();assert(retire()==1);clear_old();next_session();
        br_flow_session_log_binding b=next_binding();release_proof=mode==17?0:mode==18?2:-1;
        assert(rebind(&b)==-1&&!handle->blocked&&handle->phase==6);release_proof=1;assert(rebind(&b)==1);
    }else if(mode>=20&&mode<=22){closed_success();assert(retire()==1);clear_old();next_session();
        br_flow_session_log_binding b=next_binding();new_proof=mode==20?0:mode==21?2:-1;
        assert(rebind(&b)==-1&&!handle->blocked&&handle->phase==6);new_proof=1;assert(rebind(&b)==1);
    }else if(mode==23||mode==24){closed_success();assert(retire()==1);clear_old();next_session();
        br_flow_session_log_binding b=next_binding();fail_sync=mode==23?1:2;
        assert(rebind(&b)==-1&&handle->blocked&&!t.core.core.core.flow.checkpoint);
        reopen();br_flow_session_log_binding disk=mode==23?original():next_binding();
        assert(br_flow_session_log_open(&loaded,&t.store,&disk,t.work,sizeof(t.work),both_owner,&t)==1);
        assert(loaded.phase==(mode==23?6:BR_FLOW_SESSION_LOG_BOUND)&&loaded.readonly);
    }else if(mode==25){closed_success();assert(retire()==1);clear_old();reload();next_session();
        callback_reentry=1;br_flow_session_log_binding b=next_binding();assert(rebind(&b)==1&&callback_calls==2);
    }else if(mode==26){closed_success();assert(retire()==1);assert(retire()==-1);
        br_flow_session_log_binding b=next_binding();assert(rebind(&b)==-1);
    }else if(mode==27){closed_success();assert(retire()==1);clear_old();next_session();
        unsigned char bad[4]={1,0,0,0};assert(!br_store_write(&t.store,bad,4));
        br_flow_session_log_binding b=next_binding();assert(rebind(&b)==-1&&handle->blocked);
        size_t n;same_disk(saved_bytes,&n);assert(n==4&&!memcmp(saved_bytes,bad,4));
    }else if(mode==28){closed_success();assert(retire()==1);clear_old();next_session();
        br_flow_session_log_binding b=next_binding();b.source=BR_LOG_SCHEDULED;
        assert(rebind(&b)==-1&&!handle->blocked);
    }else if(mode==29){closed_success();t.proof=2;assert(retire()==-1&&!callback_calls);t.proof=1;assert(retire()==1);
    }else if(mode==30){closed_success();t.core.core.core.flow.records[0].command[0]='x';assert(retire()==-1&&!callback_calls);
    }else if(mode==31){closed_success();assert(retire()==1);size_t n;same_disk(saved_bytes,&n);assert(n==543);
        for(size_t i=0;i<n;i++){assert(!br_store_write(&t.store,saved_bytes,i));
            br_flow_session_log_binding b=original();assert(load_binding(&b)==-1);}
        saved_bytes[452]=0;assert(!br_store_write(&t.store,saved_bytes,n));assert(load()==-1);
    }else if(mode==32){closed_success();assert(retire()==-1&&!callback_calls&&!handle->blocked);
    }else if(mode==33){closed_success();t.core.core.core.transport.discovery.epoch=8;
        assert(retire()==-1&&!callback_calls&&!handle->blocked);
    }else if(mode==34){closed_success();assert(retire()==1);clear_old();next_session();
        br_flow_session_log_binding b=next_binding();size_t n;same_disk(saved_bytes,&n);
        assert(unlinkat(t.store.directory,"flow-journal.v1",0)==0);
        assert(rebind(&b)==-1&&handle->blocked);assert(!t.core.core.core.flow.checkpoint);
    }else if(mode==35){closed_success();assert(retire()==1);clear_old();next_session();
        br_flow_session_log_binding b=next_binding();assert(io_dispatch(&t.core.core.core,2,3,201,cmds[2])==BR_FLOW_WAIT);
        assert(rebind(&b)==-1&&!handle->blocked);assert(t.core.core.core.sends==3);
    }else assert(0);
}
int main(int argc,char **argv){
    assert(argc==4);FILE *f=fopen(argv[3],"rb");assert(f);caps_size=fread(caps_bytes,1,sizeof(caps_bytes),f);fclose(f);
    for(unsigned i=0;i<16;i++)snprintf(cmds[i],sizeof(cmds[i]),"01939000-0000-7000-8000-%012u",i+1);
    unsigned mode=(unsigned)strtoul(argv[2],NULL,10);
    prime(argv[1],0);br_flow_session_log_binding b=original();
    if(mode==32){b.source=BR_LOG_SCHEDULED;t.core.core.core.flow.wake_source="scheduled";}
    assert(!br_flow_session_log_open(&t.log,&t.store,&b,t.work,sizeof(t.work),both_owner,&t));
    assert(br_flow_session_log_attach(&t.log,&t.core.core.core.adapter)==1);handle=&t.log;
    cases_retire(mode);erased();
    br_store_close(&t.store);close(t.dir);puts("fixed session retirement: pass");return 0;
}
