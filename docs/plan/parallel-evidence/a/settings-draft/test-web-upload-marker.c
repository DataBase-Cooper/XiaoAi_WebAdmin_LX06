/* Real original HTTP/socket lifecycle with marker mutation at real fsync. */
#ifndef WEB_UPLOAD_HTTP_NO_MAIN
#define UPLOAD_MARKER_MAIN 1
#define WEB_UPLOAD_HTTP_NO_MAIN
#endif
#include "test-web-upload-http.c"
#include <stdarg.h>
static int um_capture_fault,um_unlink_fault;
#ifdef LX06_UPLOAD_REPORT_FIXTURE
static int ur_unlink_fault;
#endif
void um_faults(int capture,int remove) { um_capture_fault=capture;um_unlink_fault=remove; }
int __real_fcntl(int,int,...);
int __wrap_fcntl(int fd,int command,...) {
    if(command==F_GETFD||command==F_GETFL) return __real_fcntl(fd,command);
    va_list args;va_start(args,command);int arg=va_arg(args,int);va_end(args);
    if(command!=F_DUPFD_CLOEXEC&&command!=F_SETFD&&command!=F_SETFL) abort();
    if(um_capture_fault&&upload_marker_active&&command==F_DUPFD_CLOEXEC) {
        struct stat st;
        if(!fstat(fd,&st)&&S_ISREG(st.st_mode)) { errno=EMFILE;return -1; }
    }
    return __real_fcntl(fd,command,arg);
}
int __real_unlinkat(int,const char *,int);
int __wrap_unlinkat(int fd,const char *name,int flags) {
#ifdef LX06_UPLOAD_REPORT_FIXTURE
    if((ur_unlink_fault==1&&!strcmp(name,"upload.sh")&&upload_report_step()&&
        upload_report_active->phase==UR_REMOVE)||
       (ur_unlink_fault==2&&!strncmp(name,".webd-",6))) { errno=EIO;return -1; }
#endif
    if(um_unlink_fault&&upload_marker_active&&!strcmp(name,".deploy.lock")) { errno=EIO;return -1; }
    return __real_unlinkat(fd,name,flags);
}
#ifdef UPLOAD_MARKER_MAIN
static int um_fd_count(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
static int um_stage,um_kind,um_changed;
static void um_event(int stage) {
    if(stage!=um_stage||um_changed) return;
    um_changed=1;
    if(um_kind==1) {
        if(rename(WEB_META_DIR "/.deploy.lock",WEB_META_DIR "/.original-marker")) abort();
        int fd=open(LOCKFILE,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);
        if(fd<0||write(fd,"upload.sh\n",10)!=10||close(fd)) abort();
    } else if(um_kind==2) {
        if(chmod(LOCKFILE,0644)) abort();
    } else if(um_kind==3) {
        int fd=open(LOCKFILE,O_WRONLY|O_TRUNC|O_CLOEXEC);
        if(fd<0||write(fd,"other.sh\n",9)!=9||close(fd)) abort();
    } else abort();
}
static int um_attempt(void) {
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return -1;
    const char body[]="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n#!/bin/sh\r\nexit 2\r\n\r\n--synthetic--\r\n";
    char wire[1024];int n=snprintf(wire,sizeof(wire),"POST /api/apps HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s",sizeof(body)-1,body);
    if(write(sv[1],wire,(size_t)n)!=n) return -1;
    uh_receive();if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    char reply[2048];ssize_t got=read(sv[1],reply,sizeof(reply));close(sv[1]);
    return got<=0||uh_attempts!=1||uh_errors||uh_lock_errors||upload_marker_active||
        conns[0].fd!=-1||conns[0].buf||web_conn_dispatching||web_conn_owners[0].borrowed||
        web_conn_owners[0].slot.active||upload_preparing?-1:0;
}
static void um_clean(void) {
    um_faults(0,0);
    /* Only explicitly owned private TMP fixture nodes, never production. */
    unlink(LOCKFILE);unlink(WEB_META_DIR "/.original-marker");
    unlink(APPDIR "/upload.sh");unlink(APPPERSIST "/upload.sh");unlink(WEB_META_DIR "/.appmeta");
}
int main(void) {
    uh_first_init();int token=open(SESSFILE,O_WRONLY|O_CREAT|O_TRUNC,0600);
    if(token<0||write(token,"offline-session-a\n",18)!=18||close(token)) return 1;
    int before=um_fd_count(),cases=0;
    for(int round=0;round<20;round++) {
        uh_init();um_clean();
        if(um_attempt()||uh_out.managed_result||upload_marker_last_release_refused) return 2;
        int total=uh_syncs;
        for(int kind=1;kind<=3;kind++) for(int phase=0;phase<4;phase++) {
            uh_init();um_clean();um_kind=kind;um_changed=0;
            um_stage=phase==0?101:phase==1?102:phase==2?20:100+total-1;uh_event=um_event;
            if(um_attempt()||!um_changed||!upload_marker_last_release_refused||access(LOCKFILE,F_OK)) return 3;
            if(phase==3) { if(uh_out.writer_status||uh_out.managed_result) return 4; }
            else if(!uh_out.writer_status&&!uh_out.managed_result) return 5;
            uh_init();if(um_attempt()||uh_reviews||uh_out.writer_status!=-1||access(LOCKFILE,F_OK)) return 6;
            cases+=2;
        }
        for(int fault=1;fault<=total;fault++) {
            uh_init();um_clean();uh_fault=fault;
            if(um_attempt()||upload_marker_last_release_refused||!access(LOCKFILE,F_OK)) return 7;
            cases++;
        }
        for(int fault=1;fault<=3;fault++) {
            uh_init();um_clean();um_faults(fault==1,fault!=1);
            if(fault==3) uh_fault=1;
            if(um_attempt()||!upload_marker_last_release_refused||access(LOCKFILE,F_OK)) return 10;
            if(fault==2&&(uh_out.writer_status||uh_out.managed_result)) return 11;
            if(fault!=2&&uh_out.writer_status!=-1) return 12;
            cases++;
        }
        for(int sync=1;sync<total;sync++) for(int action=1;action<=5;action++) {
            uh_init();um_clean();uh_stage=100+sync;uh_action=action;
            if(um_attempt()||upload_marker_last_release_refused||!access(LOCKFILE,F_OK)) return 8;
            cases++;
        }
        uh_init();um_clean();if(um_fd_count()!=before) return 9;
    }
    printf("marker rounds=20 cases=%d fd_stable=1\n",cases);return 0;
}
#endif
