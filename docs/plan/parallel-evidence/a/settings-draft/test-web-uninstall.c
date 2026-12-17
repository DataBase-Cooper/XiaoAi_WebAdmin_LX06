/* Host harness around extracted owner; all paths belong to private TMP. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "uninstall tests are fixture-only"
#endif
void uninst_config(int ext,int keeper,int status,int jobs,int cleanup,int fault) {
    u_ext_errno=ext; u_keeper_errno=keeper; u_status_ok=status; u_jobs=jobs;
    u_cleanup=cleanup; u_fault=fault; u_syncs=u_lock_errors=u_status=0; *u_response=0;
}
void uninst_events(uninstall_test_event callback) { u_event=callback; }
void uninst_cancel(void) { ctl_http_request_cancel(&u_request); }
int uninst_begin(int fd) {
    ctl_http_request_finish(&u_request);
    memset(&u_request,0,sizeof(u_request)); memset(&u_slot,0,sizeof(u_slot));
    struct timespec now;
    if(clock_gettime(CLOCK_MONOTONIC,&now)) return -1;
    now.tv_sec+=60; /* synthetic owner deadline, not a product policy */
    return ctl_http_request_begin(&u_request,&u_slot,fd,&now,NULL,NULL,NULL,NULL);
}
int uninst_run(const char *name,web_writer_review review,int *removed,int *sync) {
    return web_uninstall_request_run(&u_request,name,review,NULL,removed,sync);
}
int uninst_status(void) { return u_status; }
const char *uninst_response(void) { return u_response; }
int uninst_syncs(void) { return u_syncs; }
int uninst_lock_errors(void) { return u_lock_errors; }
int uninst_active(void) { return u_slot.active!=NULL; }
static int u_review(void *scope,int operation,const char *name,
                    const unsigned char *data,size_t length,void *ctx) {
    (void)name; (void)data; (void)length; (void)ctx;
    return operation!=2||ctl_writer_current(scope);
}
static int u_write(const char *path,const char *data,mode_t mode) {
    int f=open(path,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,mode);
    if(f<0) return -1;
    int rc=write_all(f,data,strlen(data)); close(f); return rc;
}
static int u_fdcount(void) {
    DIR *dir=opendir("/proc/self/fd"); if(!dir) return -1;
    int n=0; while(readdir(dir)) n++; closedir(dir); return n;
}
static int u_seed(void) {
    if(u_write(APPDIR "/uninstall.sh","#!/bin/sh\nexit 2\n",0755)||
       u_write(APPPERSIST "/uninstall.sh","#!/bin/sh\nexit 2\n",0755)||
       u_write(WEB_META_DIR "/.appmeta","uninstall.sh|1\nkeep.sh|2\n",0600)||
       u_write(LX06_SETTINGS_DIR "/uninstall.sh.json","{\"model\":\"fixture\"}",0600)||
       u_write(APPLOGDIR "/uninstall.sh.log","synthetic",0600)||
       u_write(APPLOGDIR "/uninstall.sh.log.1","synthetic",0600)||
       u_write(LOGDIR "/uninstall.sh.log","synthetic",0600)||
       u_write(LOGDIR "/uninstall.sh.log.1","synthetic",0600)||
       u_write(APPDIR "/.uninstall.sh.pid","synthetic",0600)||
       u_write(APPDIR "/.uninstall.sh.st","synthetic",0600)||
       u_write(APPDIR "/.uninstall.sh.rc","synthetic",0600)) return -1;
    if(mkdir(BKDIR "/uninstall.sh",0700)&&errno!=EEXIST) return -1;
    if(mkdir(BKDIR "/uninstall.sh/child",0700)&&errno!=EEXIST) return -1;
    return u_write(BKDIR "/uninstall.sh/child/evidence","synthetic",0600);
}
static int u_cancel_stage;
static void u_cancel_event(int stage) { if(stage==u_cancel_stage) uninst_cancel(); }
static int u_case(int stage,int fault,int *sync_count) {
    if(u_seed()) return 10;
    int socks[2]; if(socketpair(AF_UNIX,SOCK_STREAM,0,socks)) return 11;
    uninst_config(0,0,1,0,0,fault);
    if(uninst_begin(socks[0])) return 12;
    u_cancel_stage=stage; u_event=u_cancel_event;
    int removed=777,sync=888;
    int rc=uninst_run("uninstall.sh",u_review,&removed,&sync);
    u_event=NULL;
    close(socks[0]); close(socks[1]);
    if(u_slot.active||u_lock_errors) return 13;
    if(rc!=0&&rc!=-1) return 14;
    if(!stage&&!fault&&(rc||!removed||sync||u_status!=200)) return 15;
    if(!access(WEB_META_DIR "/.deploy.lock",F_OK)) return 16;
    if(removed==1&&!access(LX06_SETTINGS_DIR "/uninstall.sh.json",F_OK)) return 17;
    if(sync==1&&removed!=1) return 18;
    *sync_count=u_syncs;
    return 0;
}
#ifndef WEB_UNINSTALL_NO_MAIN
int main(void) {
    int before=u_fdcount(),count=0;
    for(int i=0;i<20;i++) {
        int maximum=0,ignored=0,rc=u_case(0,0,&maximum); if(rc) return rc;
        count++;
        for(int stage=1;stage<=12;stage++) {
            rc=u_case(stage,0,&ignored); if(rc) return rc;
            count++; if(u_fdcount()!=before) return 20;
        }
        for(int at=1;at<=maximum;at++) {
            rc=u_case(1000+at,0,&ignored); if(rc) return rc;
            count++; if(u_fdcount()!=before) return 21;
            rc=u_case(0,at,&ignored); if(rc) return rc;
            count++; if(u_fdcount()!=before) return 22;
        }
        if(u_fdcount()!=before) return 23;
    }
    printf("20 original uninstall owners x boundary matrix = %d; external hooks unlocked; fd stable\n",count);
    return 0;
}
#endif
