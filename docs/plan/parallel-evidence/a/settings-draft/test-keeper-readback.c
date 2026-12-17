/* Private TMP only. ORIGINAL keeper RPC, sessions and request lifecycle. */
#include <assert.h>
#include <dirent.h>
static struct ctl_http_request *kr_request;
static struct timespec kr_now;
static int kr_mode,kr_at,kr_calls,kr_reason,kr_erased,kr_finished,kr_atomic,kr_nested;
static char kr_name[LK_NAME_LEN];
static void kr_sessions(const char *value) {
    FILE *f=fopen(SESSFILE,"w");assert(f);
    assert(fputs(value,f)>=0);assert(!fclose(f));
}
static int kr_clock(void *ctx,struct timespec *out) { (void)ctx;*out=kr_now;return 0; }
static int kr_allow(void *ctx) { (void)ctx;return 0; }
static int kr_dependency(void *ctx) {
    (void)ctx;kr_calls++;
    if(kr_calls==kr_at) {
        if(kr_mode==1) kr_sessions("offline-session-b\n");
        if(kr_mode==2) ctl_http_request_cancel(kr_request);
        if(kr_mode==3) kr_now.tv_sec=10;
        if(kr_mode==4) return -1;
        if(kr_mode==5) {
            struct ctl_keeper_view value,old;
            memset(&value,0x5a,sizeof(value));old=value;
            kr_nested=ctl_keeper_read_guarded("other",kr_allow,NULL,&value)==-4 &&
                      !memcmp(&value,&old,sizeof(value));
        }
        if(kr_mode==6) { memset(&keeper_cached,0,sizeof(keeper_cached));keeper_cached.jobs=8; }
        if(kr_mode==7) strcpy(kr_name,"other");
    }
    return 0;
}
int kr_value(int index) {
    switch(index) {
    case 0:return kr_calls;case 1:return kr_reason;case 2:return kr_erased;
    case 3:return kr_finished;case 4:return kr_atomic;case 5:return kr_nested;
    case 6:return ctl_keeper_reading;default:return -99;
    }
}
int kr_read(int fd,const char *cookie,const char *name,int mode,int at,char out[2049]) {
    struct ctl_http_slot slot={0};struct ctl_http_request request={0};
    struct web_session_gate session={0};struct timespec deadline={10,0};
    struct ctl_keeper_view value,old;
    kr_request=&request;kr_now=(struct timespec){1,0};kr_mode=mode;kr_at=at;
    kr_calls=kr_reason=kr_erased=kr_finished=kr_atomic=kr_nested=0;
    memset(out,'x',2049);memset(&value,0x5a,sizeof(value));old=value;
    snprintf(kr_name,sizeof(kr_name),"%s",name);
    int rc=-4;
    if(web_session_gate_begin(&session,cookie,kr_dependency,NULL)) goto done;
    assert(!ctl_http_request_begin(&request,&slot,fd,&deadline,kr_clock,NULL,
                                   web_session_gate_current,&session));
    if(ctl_http_request_start(&request)) goto done;
    rc=ctl_keeper_read_guarded(kr_name,ctl_http_request_gate,&request,&value);
    if(!rc) {
        int n=snprintf(out,2049,"{\"fixture_only\":true,\"available\":%s,\"safe\":%s,"
            "\"jobs\":%u,\"target_present\":%s,\"members\":%u,\"rss_kb\":%llu,\"budget_kb\":%llu}",
            value.available?"true":"false",value.safe?"true":"false",value.jobs,
            value.target_present?"true":"false",value.members,
            (unsigned long long)value.rss_kb,(unsigned long long)value.budget_kb);
        assert(n>0&&n<2049);
    }
done:
    kr_atomic=!memcmp(&old,&value,sizeof(value));
    if(rc) for(size_t i=0;i<2049;i++) if(out[i]!='x') kr_atomic=0;
    kr_reason=request.reason;
    ctl_http_request_finish(&request);kr_finished=!slot.active;
    web_session_gate_end(&session);
    kr_erased=!session.active&&!session.checking&&!session.dependency&&!session.context;
    for(size_t i=0;i<sizeof(session.cookie);i++) if(session.cookie[i]) kr_erased=0;
    kr_request=NULL;return rc;
}
#ifdef KEEPER_READBACK_MAIN
static int kr_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    int pair[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
    int before=kr_fds();char out[2049];
    for(int round=0;round<20;round++) {
        kr_sessions("offline-session-a\n");
        assert(!kr_read(pair[0],"webd=offline-session-a","demo",0,0,out));
        assert(strstr(out,"\"available\":true")&&strstr(out,"\"target_present\":true"));
        for(int mode=1;mode<=4;mode++) for(int stage=1;stage<=2;stage++) {
            kr_sessions("offline-session-a\n");
            assert(kr_read(pair[0],"webd=offline-session-a","demo",mode,stage,out)==-4);
            assert(kr_calls==stage&&kr_atomic&&kr_erased&&kr_finished&&!ctl_keeper_reading);
        }
        for(int mode=5;mode<=7;mode++) for(int stage=1;stage<=2;stage++) {
            kr_sessions("offline-session-a\n");
            assert(!kr_read(pair[0],"webd=offline-session-a","demo",mode,stage,out));
            assert(strstr(out,"\"jobs\":1")&&strstr(out,"\"target_present\":true"));
            assert(kr_erased&&kr_finished&&!ctl_keeper_reading);
            if(mode==5) assert(kr_nested);
        }
        assert(kr_fds()==before);
    }
    close(pair[0]);close(pair[1]);puts("300 guarded reads, 220 original status RPCs, fd stable, sessions erased");
    return 0;
}
#endif
