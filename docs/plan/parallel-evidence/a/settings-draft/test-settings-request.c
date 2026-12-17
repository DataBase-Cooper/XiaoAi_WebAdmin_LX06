/* Private synthetic fixture: original session + request + native owner. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "settings request fixture-only"
#endif
#include <assert.h>
#include <dirent.h>
#include <sys/socket.h>
static struct ctl_http_request *sr_request;
static struct web_session_gate *sr_session;
static struct timespec sr_now;
static int sr_mode,sr_at,sr_fault,sr_fired,sr_calls,sr_audits,sr_declarations;
static int sr_syncs,sr_renames,sr_reason,sr_finished,sr_erased,sr_atomic,sr_nested;
static void (*sr_event)(int);
void sr_set_event(void (*event)(int)) { sr_event=event; }
static void sr_sessions(const char *text) {
    FILE *f=fopen(SESSFILE,"w");assert(f);
    assert(fputs(text,f)>=0);assert(!fclose(f));
}
static void sr_boundary(int point) {
    int saved=errno;
    if(sr_event) sr_event(point);
    if(point==sr_at&&!sr_fired) {
        sr_fired=1;
        if(sr_mode==1) sr_sessions("offline-session-b\n");
        if(sr_mode==2) ctl_http_request_cancel(sr_request);
        if(sr_mode==3) sr_now=(struct timespec){10,0};
        if(sr_mode==5) assert(ctl_http_request_gate(sr_request)==CTL_REQUEST_CONTROL);
        if(sr_mode==6) ctl_http_request_finish(sr_request);
        if(sr_mode==7) {
            web_session_gate_end(sr_session);
            assert(web_session_gate_begin(sr_session,"webd=offline-session-a",NULL,NULL));
        }
        if(sr_mode==8) {
            int status=987;char out[CFG_BYTES+1];memset(out,'x',sizeof(out));
            assert(ctl_settings_request_apply(sr_request,-1,-1,NULL,NULL,NULL,NULL,0,
                       0,NULL,NULL,NULL,NULL,&status,out)==CTL_REQUEST_USED);
            assert(status==987&&out[0]=='x'&&!ctl_http_request_finished(sr_request));
            sr_nested++;
        }
    }
    errno=saved;
}
static int sr_clock(void *ctx,struct timespec *out) { (void)ctx;*out=sr_now;return 0; }
static int sr_dependency(void *ctx) {
    (void)ctx;sr_calls++;sr_boundary(sr_calls);
    return sr_mode==4&&sr_calls==sr_at?-1:0;
}
static int sr_audit(const char *candidate,void *scope,void *ctx) {
    (void)ctx;assert(scope&&strstr(candidate,"offline_unverified"));
    assert(!strstr(candidate,"fixture_opaque"));sr_audits++;sr_boundary(101);
    return sr_mode==4&&sr_at==101?-1:0;
}
static int sr_declaration(const struct cfg *candidate,void *ctx) {
    (void)ctx;assert(candidate);sr_declarations++;sr_boundary(102);
    return sr_mode==4&&sr_at==102?-1:0;
}
int __real_fsync(int);
int __real_renameat(int,const char *,int,const char *);
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));sr_syncs++;
    int rc=__real_fsync(fd),saved=errno;
    sr_boundary(S_ISDIR(st.st_mode)?203:201);
    if((sr_fault==1&&S_ISREG(st.st_mode))||(sr_fault==2&&S_ISDIR(st.st_mode))) {
        errno=EIO;return -1;
    }
    errno=saved;return rc;
}
int __wrap_renameat(int a,const char *from,int b,const char *to) {
    sr_renames++;
    if(sr_fault==3) { errno=EIO;return -1; }
    int rc=__real_renameat(a,from,b,to),saved=errno;
    if(!rc) sr_boundary(202);
    errno=saved;return rc;
}
int sr_value(int index) {
    switch(index) {
    case 0:return sr_calls;case 1:return sr_audits;case 2:return sr_declarations;
    case 3:return sr_syncs;case 4:return sr_renames;case 5:return sr_reason;
    case 6:return sr_finished;case 7:return sr_erased;case 8:return sr_atomic;
    case 9:return sr_fired;case 10:return sr_nested;default:return -99;
    }
}
int sr_write(int scripts,int parent,const char *entry,const char *name,
        const struct ctl_revision *revision,int fd,const char *cookie,
        const char *body,size_t length,int restoring,int mode,int at,int fault,
        int *owner_status,char out[CFG_BYTES+1]) {
    struct ctl_http_slot slot={0};struct ctl_http_request request={0};
    struct web_session_gate session={0};struct timespec deadline={10,0};
    sr_request=&request;sr_session=&session;sr_now=(struct timespec){1,0};
    sr_mode=mode;sr_at=at;sr_fault=fault;
    sr_calls=sr_audits=sr_declarations=sr_syncs=sr_renames=sr_fired=sr_nested=0;
    sr_reason=sr_finished=sr_erased=sr_atomic=0;
    memset(out,'x',CFG_BYTES+1);*owner_status=987;
    int rc=CTL_REQUEST_DEPENDENCY;
    if(web_session_gate_begin(&session,cookie,sr_dependency,NULL)) goto done;
    rc=ctl_http_request_begin(&request,&slot,fd,&deadline,sr_clock,NULL,
                              web_session_gate_current,&session);
    if(rc) goto done;
    sr_boundary(100);
    /* Invalid output arguments must not consume the valid request. */
    assert(ctl_settings_request_apply(&request,scripts,parent,entry,name,revision,
             body,length,restoring,sr_audit,NULL,sr_declaration,NULL,NULL,out)==CTL_REQUEST_CONTROL);
    assert(ctl_settings_request_apply(&request,scripts,parent,entry,name,revision,
             body,length,restoring,sr_audit,NULL,sr_declaration,NULL,owner_status,NULL)==CTL_REQUEST_CONTROL);
    assert(!ctl_http_request_finished(&request));
    rc=ctl_settings_request_apply(&request,scripts,parent,entry,name,revision,
        body,length,restoring,sr_audit,NULL,sr_declaration,NULL,owner_status,out);
    assert(ctl_http_request_finished(&request));
    /* A finished attempt cannot replay the transaction or replace outputs. */
    int status=456;char again[CFG_BYTES+1];memset(again,'y',sizeof(again));
    assert(ctl_settings_request_apply(&request,scripts,parent,entry,name,revision,
        body,length,restoring,sr_audit,NULL,sr_declaration,NULL,&status,again)==CTL_REQUEST_USED);
    assert(status==456&&again[0]=='y');
done:
    sr_reason=request.reason;ctl_http_request_finish(&request);sr_finished=!slot.active;
    web_session_gate_end(&session);
    sr_erased=!session.active&&!session.checking&&!session.dependency&&!session.context;
    for(size_t i=0;i<sizeof(session.cookie);i++) if(session.cookie[i]) sr_erased=0;
    sr_atomic=1;
    for(size_t i=0;i<CFG_BYTES+1;i++) if(out[i]!='x') sr_atomic=0;
    sr_request=NULL;sr_session=NULL;return rc;
}
#ifdef SETTINGS_REQUEST_MAIN
static int sr_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==4);
    int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(parent>=0);
    int scripts=openat(parent,argv[2],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(scripts>=0);
    struct ctl_revision *revision=NULL;char out[CFG_BYTES+1];
    assert(!ctl_owner_load_at(scripts,parent,argv[2],argv[3],&revision,out));
    const char *body="{\"version\":1,\"values\":{\"LX06-DEMO-CTL-TIMEOUT\":\"end\"}}";
    int pair[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
    int store=cfg_store_open(0);assert(store>=0);char file[80];snprintf(file,sizeof(file),"%s.json",argv[3]);
    int before=sr_fds(),attempts=0;
    const int points[]={1,2,3,101,102,201,202,203};
    for(int round=0;round<10;round++) for(int mode=1;mode<=3;mode++)
        for(size_t p=0;p<sizeof(points)/sizeof(*points);p++) {
            assert(!unlinkat(store,file,0)||errno==ENOENT);
            sr_sessions("offline-session-a\n");int status;
            int rc=sr_write(scripts,parent,argv[2],argv[3],revision,pair[0],
                "webd=offline-session-a",body,strlen(body),0,mode,points[p],0,&status,out);
            assert(sr_fired&&sr_finished&&sr_erased);attempts++;
            if(points[p]>=202) assert(!rc&&!status&&sr_renames==1);
            else if(points[p]==1) assert(rc&&status==987&&sr_atomic);
            else assert(!rc&&status<0&&sr_atomic&&!sr_renames);
            assert(sr_fds()==before);
        }
    ctl_owner_release(revision);close(store);close(pair[0]);close(pair[1]);close(scripts);close(parent);
    printf("settings requests: %d attempts, fd stable, sessions erased\n",attempts);return 0;
}
#endif
