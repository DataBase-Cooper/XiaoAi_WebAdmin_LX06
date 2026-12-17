/* Real native owner + request + ORIGINAL session helpers, private TMP only. */
#include <assert.h>
#include <dirent.h>
#include <sys/socket.h>
static int rb_stage,rb_at,rb_mode,rb_calls,rb_reason,rb_finished,rb_erased,rb_atomic;
static struct timespec rb_now;
static struct ctl_http_request *rb_request;
static void (*rb_event)(int);
void rb_set_event(void (*event)(int)) { rb_event=event; }
static void rb_sessions(const char *text) {
    FILE *f=fopen(SESSFILE,"w");assert(f);
    assert(fputs(text,f)>=0);assert(!fclose(f));
}
static int rb_clock(void *ctx,struct timespec *out) { (void)ctx;*out=rb_now;return 0; }
static int rb_dependency(void *ctx) {
    (void)ctx;rb_calls++;
    if(rb_event) { int saved=errno;rb_event(rb_calls);errno=saved; }
    if(rb_calls==rb_at) {
        rb_stage=rb_calls;
        if(rb_mode==1) rb_sessions("offline-session-b\n");
        if(rb_mode==2) ctl_http_request_cancel(rb_request);
        if(rb_mode==3) rb_now.tv_sec=10;
        if(rb_mode==4) return -1;
    }
    return 0;
}
int rb_value(int index) {
    switch(index) {
    case 0:return rb_calls;case 1:return rb_stage;case 2:return rb_reason;
    case 3:return rb_finished;case 4:return rb_erased;case 5:return rb_atomic;
    default:return -99;
    }
}
int rb_read(int scripts,int parent,const char *entry,const char *name,int fd,
            const char *cookie,int mode,int stage,int rooted,char out[CFG_BYTES+1]) {
    struct ctl_http_slot slot={0};struct ctl_http_request request={0};
    struct web_session_gate session={0};struct timespec deadline={10,0};
    struct ctl_revision *revision=(struct ctl_revision *)&slot;
    struct ctl_store_root *root=NULL;
    rb_request=&request;rb_mode=mode;rb_at=stage;rb_now=(struct timespec){1,0};
    rb_calls=rb_stage=rb_reason=rb_finished=rb_erased=rb_atomic=0;
    memset(out,'x',CFG_BYTES+1);
    int rc=-4;
    if(web_session_gate_begin(&session,cookie,rb_dependency,NULL)) goto done;
    assert(!ctl_http_request_begin(&request,&slot,fd,&deadline,rb_clock,NULL,
                                   web_session_gate_current,&session));
    rc=ctl_http_request_start(&request);
    if(rc) { rc=-4;goto done; }
    if(rooted) {
        char path[4096],link[64];snprintf(link,sizeof(link),"/proc/self/fd/%d",scripts);
        ssize_t n=readlink(link,path,sizeof(path)-1);assert(n>0);path[n]=0;
        root=ctl_path_root_open(path,scripts);assert(root);
        rc=ctl_owner_load_guarded_rooted(scripts,parent,entry,name,&revision,root,
                                         ctl_http_request_gate,&request,out);
    } else rc=ctl_owner_load_guarded_at(scripts,parent,entry,name,&revision,
                                       ctl_http_request_gate,&request,out);
done:
    rb_reason=request.reason;
    if(!rc) ctl_owner_release(revision);
    else {
        rb_atomic=revision==(struct ctl_revision *)&slot;
        for(size_t i=0;i<CFG_BYTES+1;i++) if(out[i]!='x') rb_atomic=0;
    }
    ctl_store_root_release(root);
    ctl_http_request_finish(&request);rb_finished=!slot.active;
    web_session_gate_end(&session);
    rb_erased=!session.active&&!session.checking&&!session.dependency&&!session.context;
    for(size_t i=0;i<sizeof(session.cookie);i++) if(session.cookie[i]) rb_erased=0;
    rb_request=NULL;return rc;
}
#ifdef SETTINGS_READBACK_MAIN
static int rb_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==4);
    int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(parent>=0);
    int scripts=openat(parent,argv[2],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(scripts>=0);
    int pair[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
    int before=rb_fds();char out[CFG_BYTES+1];
    for(int round=0;round<20;round++) for(int rooted=0;rooted<2;rooted++) {
        rb_sessions("offline-session-a\n");
        assert(!rb_read(scripts,parent,argv[2],argv[3],pair[0],"webd=offline-session-a",0,0,rooted,out));
        assert(rb_calls==3&&rb_erased&&rb_finished);
        assert(strstr(out,"offline_unverified")&&!strstr(out,"fixture_opaque"));
        for(int mode=1;mode<=4;mode++) for(int stage=1;stage<=3;stage++) {
            rb_sessions("offline-session-a\n");
            assert(rb_read(scripts,parent,argv[2],argv[3],pair[0],"webd=offline-session-a",mode,stage,rooted,out)==-4);
            assert(rb_calls==stage&&rb_erased&&rb_finished&&rb_atomic);
            assert(rb_reason==(mode==2?CTL_REQUEST_CANCELLED:mode==3?CTL_REQUEST_DEADLINE:CTL_REQUEST_DEPENDENCY));
        }
        assert(rb_fds()==before);
    }
    close(pair[0]);close(pair[1]);close(scripts);close(parent);
    puts("guarded native reads: 520 attempts, outputs atomic, fd stable, sessions erased");return 0;
}
#endif
