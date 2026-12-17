/* Original receive + original uninstall, synthetic routing/external owners.
 * All managed files live in the test's private TemporaryDirectory. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "uninstall connection tests are fixture-only"
#endif
static conn_t *uc_current;
static struct ctl_http_request *uc_running;
static struct timespec uc_now,uc_deadline={10,0};
static int uc_at,uc_action,uc_seen,uc_errors,uc_routes,uc_result,uc_reason;
static int uc_removed,uc_sync_failed,uc_dependency_fail,uc_peer=-1;
static int uc_review_count,uc_reject_review,uc_maintenance[4];
static const webd_loop_callbacks uc_callbacks;
static void uc_tick0(void) { uc_maintenance[0]++; }
static void uc_tick1(void) { uc_maintenance[1]++; }
static void uc_tick2(void) { uc_maintenance[2]++; }
static void uc_tick3(void) { uc_maintenance[3]++; }
static const webd_loop_callbacks uc_callbacks={uc_tick0,uc_tick1,uc_tick2,uc_tick3};
static void ota_stream_free(ota_stream *p) { if(p) abort(); }
static void ota_http_data(conn_t *c,const char *p,size_t n) { (void)c;(void)p;(void)n;abort(); }
static int ota_http_begin(conn_t *c) { (void)c;return 0; }
static void send_err(int fd,int code,const char *title,const char *body) {
    (void)fd;(void)title;(void)body;u_status=code;
}
static int uc_clock(void *ctx,struct timespec *out) { (void)ctx;*out=uc_now;return 0; }
static int uc_dependency(void *ctx) { (void)ctx;return uc_dependency_fail; }
static void uc_inject(int stage) {
    if(stage!=uc_at||!uc_action||!uc_current) return;
    conn_t *c=uc_current;
    int fd=c->fd; char *buffer=c->buf;
    size_t n=c->buflen;
    /* Reuse the actual body throughout the callback, not a detached copy. */
    char body[65];
    if(c->bodywant<0||c->bodywant>=65) abort();
    memcpy(body,c->buf+c->head_end,(size_t)c->bodywant+1);
    uc_seen++;
    switch(uc_action) {
    case 1:conn_close(c);break;
    case 2:conn_reset(c);break;
    case 3:conn_expire_idle(c->last_act+CONN_IDLE_TIMEOUT+1);break;
    case 4:conn_reset(c);conn_close(c);conn_reset(c);break;
    case 5:uc_now=uc_deadline;break;
    case 6:uc_dependency_fail=1;break;
    case 7: {
        struct ctl_http_request nested={0};int a=777,b=888;
        if(web_conn_uninstall_run(c,&nested,&uc_deadline,uc_clock,NULL,NULL,NULL,
            body,u_review,NULL,&a,&b)!=CTL_REQUEST_CONTROL||a!=777||b!=888||nested.state) uc_errors++;
        /* Global synchronous borrowing also rejects another connection. */
        if(web_conn_writer_run(&conns[1],&nested,&uc_deadline,uc_clock,NULL,NULL,NULL,
            2,body,NULL,0,u_review,NULL,&a,&b)!=CTL_REQUEST_CONTROL||nested.state) uc_errors++;
        break;
    }
    case 8:if(web_conn_loop_once(c->fd,&uc_callbacks)!=CTL_REQUEST_CONTROL) uc_errors++;break;
    case 9:
        if(uc_peer<0||shutdown(uc_peer,SHUT_RDWR)) abort();
        break;
    case 10:ctl_http_slot_cancel(&web_conn_owner_for(c)->slot);break;
    default:abort();
    }
    if(c->fd!=fd||c->buf!=buffer||c->buflen!=n||fcntl(fd,F_GETFD)<0||
       memcmp(c->buf+c->head_end,body,(size_t)c->bodywant+1)) uc_errors++;
    if(uc_action<=4&&(!uc_running->reason||web_conn_owner_for(c)->slot.active)) uc_errors++;
}
static int uc_review(void *scope,int op,const char *name,const unsigned char *data,size_t n,void *ctx) {
    uc_review_count++;
    uc_inject(2000+uc_review_count);
    return u_review(scope,op,name,data,n,ctx)||uc_review_count==uc_reject_review;
}
static void route(conn_t *c) {
    /* Deliberate synthetic route: exact body is an already validated name.
     * Real production JSON/auth/dispatch remains a separate missing slice. */
    struct ctl_http_request request={0};
    uc_current=c;uc_running=&request;uc_routes++;
    uc_result=web_conn_uninstall_run(c,&request,&uc_deadline,uc_clock,NULL,
        uc_dependency,NULL,c->buf+c->head_end,uc_review,NULL,&uc_removed,&uc_sync_failed);
    uc_reason=request.reason;
    uc_running=NULL;uc_current=NULL;
}
void uc_init(void) {
    for(size_t i=0;i<MAXCONN;i++) conn_close(&conns[i]);
    uc_at=uc_action=uc_seen=uc_errors=uc_routes=uc_result=uc_reason=0;
    uc_removed=777;uc_sync_failed=888;uc_dependency_fail=0;uc_peer=-1;
    uc_review_count=uc_reject_review=0;uc_now=(struct timespec){0,0};
    memset(uc_maintenance,0,sizeof(uc_maintenance));
    uninst_config(0,0,1,0,0,0);u_event=uc_inject;http_buffer_budget=32768;
}
void uc_first_init(void) {
    for(size_t i=0;i<MAXCONN;i++) conns[i].fd=conns[i].ota_fd=conns[i].ota_lock_fd=-1;
    uc_init();
}
int uc_attach(int index,int fd,int peer) {
    if(index<0||index>=MAXCONN||conns[index].fd>=0) return -1;
    conn_reset(&conns[index]);conns[index].fd=fd;conns[index].last_act=time(NULL);uc_peer=peer;
    return 0;
}
void uc_config(int at,int action,int reject) { uc_at=at;uc_action=action;uc_reject_review=reject; }
void uc_receive(int index) { conn_receive_ready(&conns[index]); }
int uc_value(int key) {
    switch(key) {
    case 0:return uc_routes;case 1:return uc_result;case 2:return uc_removed;
    case 3:return uc_sync_failed;case 4:return uc_reason;case 5:return uc_seen;
    case 6:return uc_errors;case 7:return conns[0].fd;case 8:return conns[0].buf!=NULL;
    case 9:return web_conn_owners[0].slot.active!=NULL;
    case 10:return web_conn_owners[0].borrowed;case 11:return web_conn_owners[0].pending;
    case 12:return web_conn_dispatching;case 13:return uc_review_count;
    case 14:return uc_maintenance[0]+uc_maintenance[1]+uc_maintenance[2]+uc_maintenance[3];
    default:return -999;
    }
}
/* Invalid operation-specific arguments must not cancel an existing slot. */
int uc_invalid(void) {
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)) return -1;
    struct ctl_http_request existing={0},next={0};int a=777,b=888;
    if(uc_attach(0,sv[0],sv[1])||ctl_http_request_begin(&existing,&web_conn_owners[0].slot,
        sv[0],&uc_deadline,uc_clock,NULL,NULL,NULL)) abort();
    int rc=web_conn_uninstall_run(&conns[0],&next,&uc_deadline,uc_clock,NULL,NULL,NULL,
        "../bad",u_review,NULL,&a,&b);
    int ok=rc==CTL_REQUEST_CONTROL&&!next.state&&web_conn_owners[0].slot.active==&existing&&a==777&&b==888;
    rc=web_conn_uninstall_run(&conns[0],&next,&uc_deadline,uc_clock,NULL,NULL,NULL,
        "uninstall.sh",u_review,NULL,&a,&a);
    ok=ok&&rc==CTL_REQUEST_CONTROL&&!next.state&&web_conn_owners[0].slot.active==&existing;
    ctl_http_request_finish(&existing);conn_close(&conns[0]);close(sv[1]);
    return ok?0:-1;
}
#ifndef WEB_UNINSTALL_CONNECTION_NO_MAIN
static int uc_exists(const char *path) { return access(path,F_OK)==0; }
static int uc_cycle(int at,int action,int fault,int *syncs,int *removed,int *meta) {
    uc_init();if(u_seed()) return 10;
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)) return 11;
    if(uc_attach(0,sv[0],sv[1])) return 12;
    const char data[]="POST /synthetic HTTP/1.1\r\nContent-Length: 12\r\n\r\nuninstall.sh";
    if(write(sv[1],data,sizeof(data)-1)!=(ssize_t)sizeof(data)-1) return 13;
    uc_config(at,action,0);u_fault=fault;
    if(at==5) u_keeper_errno=ENOENT; /* reach original empty-slot reread */
    uc_receive(0);
    int ok=uc_routes==1&&(uc_result==0||uc_result==-1)&&uc_errors==0&&u_lock_errors==0&&
        conns[0].fd==-1&&!conns[0].buf&&!web_conn_owners[0].slot.active&&
        !web_conn_owners[0].borrowed&&!web_conn_owners[0].pending&&!web_conn_dispatching&&
        !uc_exists(WEB_META_DIR "/.deploy.lock");
    if(action) ok=ok&&uc_seen==1;
    if(!action&&!fault) ok=ok&&uc_removed==1&&!uc_sync_failed&&u_status==200;
    *syncs=u_syncs;*removed=uc_removed;*meta=uc_exists(WEB_META_DIR "/.appmeta");
    /* Original conn_reset does not own/close the old fd. The outer receive
     * closes c->fd=-1; retain original semantics and close this host reference. */
    if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    close(sv[1]);
    return ok?0:14;
}
int main(void) {
    uc_first_init();int before=u_fdcount(),count=0;
    for(int round=0;round<20;round++) {
        int maximum=0,removed=0,meta=0;
        if(uc_cycle(0,0,0,&maximum,&removed,&meta)) return 20;
        count++;
        for(int action=1;action<=10;action++) {
            for(int at=1;at<=12;at++) {
                int ignored;
                if(uc_cycle(at,action,0,&ignored,&removed,&meta)) return 21;
                count++;if(u_fdcount()!=before) return 22;
            }
            for(int at=1;at<=maximum;at++) {
                int ignored;
                if(uc_cycle(1000+at,action,0,&ignored,&removed,&meta)) return 23;
                count++;if(u_fdcount()!=before) return 24;
            }
            for(int at=1;at<=6;at++) {
                int ignored;
                if(uc_cycle(2000+at,action,0,&ignored,&removed,&meta)) return 28;
                count++;if(u_fdcount()!=before) return 29;
            }
        }
        for(int at=1;at<=maximum;at++) {
            int ignored;
            if(uc_cycle(0,0,at,&ignored,&removed,&meta)) return 25;
            count++;if(u_fdcount()!=before) return 26;
        }
        if(uc_invalid()||u_fdcount()!=before) return 27;
    }
    uc_init();printf("20 receive/uninstall/retirement matrices = %d cases; fd stable\n",count);
    return 0;
}
#endif
