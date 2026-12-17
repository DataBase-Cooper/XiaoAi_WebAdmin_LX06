/* Real original HTTP/send/writers; private display of synthetic run results.
 * No product response schema, listener, execution, retry or rollback. */
#ifndef WEB_UPLOAD_HTTP_NO_MAIN
#define UPLOAD_REPORT_MAIN 1
#define WEB_UPLOAD_HTTP_NO_MAIN
#endif
#include "test-web-upload-postrun.c"
#include "ctl-web-upload-summary.inc"
static struct upload_report_view ur_view;
static struct upload_report_trace ur_trace;
static int ur_sinks;
static void ur_complete(int fd,int rc,const struct web_upload_outcome *out) {
    if(upload_report_active||(rc&&out)) abort();
    ur_sinks++;
    if(out) ur_trace=out->report;
    ur_view=web_upload_report_view(out,up_rc==0?&up_out:NULL);
    char body[1024];
    int n=snprintf(body,sizeof(body),"{\"fixture_only\":true,\"fixture_saved\":%s,"
        "\"managed_changed\":%s,\"sync_uncertain\":%s,\"cleanup_needs_check\":%s,"
        "\"needs_reread\":%s,\"run_state\":%d,\"run_status\":%d,\"run_refused\":%d,\"synthetic_pid_observed\":%ld,"
        "\"resident_attempted\":%d,\"resident_result\":%d,\"run_executed\":false,\"message\":\"%s\"}",
        ur_view.saved?"true":"false",ur_view.changed?"true":"false",
        ur_view.sync_uncertain?"true":"false",ur_view.cleanup_needs_check?"true":"false",
        ur_view.needs_reread?"true":"false",ur_view.run_state,ur_view.run_status,ur_view.run_refused,ur_view.pid,
        ur_view.resident_attempted,ur_view.resident_result,ur_view.message);
    if(n<0||(size_t)n>=sizeof(body)) abort();
    uh_attempts++;
    response_original_send_simple(fd,ur_view.saved?200:503,ur_view.saved?"OK":"Service Unavailable",
        "application/json; charset=utf-8",body,(size_t)n,NULL);
}
void ur_init(void) {
    if(upload_report_active) abort();
    up_init();ur_unlink_fault=0;ur_sinks=0;
    memset(&ur_trace,0,sizeof(ur_trace));memset(&ur_view,0,sizeof(ur_view));
}
void ur_fault(int kind) { ur_unlink_fault=kind; }
const char *ur_run_error(void) { return ur_view.run_error; }
long ur_value(int phase,int key) {
    if(phase<0) {
        switch(key) { case 0:return ur_sinks;case 1:return upload_report_active!=NULL;
        case 2:return ur_view.needs_reread;case 3:return ur_trace.marker_refused;
        case 4:return upload_report_active?upload_report_active->phase:-1;
        case 5:return upload_report_step()?upload_report_step()->published:0;
        case 6:return upload_report_step()?upload_report_step()->file_sync:0;default:return -999; }
    }
    if(phase>=UR_PHASES) return -999;
    const struct upload_report_step *s=&ur_trace.steps[phase];
    switch(key) {
    case 0:return s->entered;case 1:return s->returned;case 2:return s->result;case 3:return s->error;
    case 4:return s->published;case 5:return s->removed;case 6:return s->absent;
    case 7:return s->file_sync;case 8:return s->parent_sync;case 9:return s->sync_error;
    case 10:return s->scratch_error;default:return -999;
    }
}
#ifdef UPLOAD_REPORT_MAIN
static void ur_scratch_event(int stage) {
    if(stage>=101&&upload_report_active&&upload_report_active->phase==UR_TMP) uh_fault=uh_syncs;
}
static int ur_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
static int ur_attempt(void) {
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return -1;
    const char body[]="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n#!/bin/sh\r\nexit 2\r\n\r\n--synthetic--\r\n";
    char wire[1024];int n=snprintf(wire,sizeof(wire),"POST /api/apps?run=1&profile=resident HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s",sizeof(body)-1,body);
    if(write(sv[1],wire,(size_t)n)!=n) return -1;
    uh_receive();if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    char response[2048];ssize_t got=read(sv[1],response,sizeof(response));close(sv[1]);
    return (got<=0&&uh_action!=6)||ur_sinks!=1||upload_report_active||up_errors||up_held||
        upload_post_receipt||uh_errors||uh_lock_errors||conns[0].fd!=-1||conns[0].buf||
        web_conn_owners[0].borrowed||web_conn_owners[0].slot.active?-1:0;
}
int main(void) {
    uh_first_init();
    int token=open(SESSFILE,O_WRONLY|O_CREAT|O_TRUNC,0600);
    if(token<0||write(token,"offline-session-a\n",18)!=18||close(token)) return 1;
    ur_init();if(ur_attempt()||!ur_view.saved||ur_view.needs_reread) return 2;
    int syncs=uh_syncs,before=ur_fds(),cases=0;
    for(int round=0;round<20;round++) for(int fault=0;fault<=syncs;fault++) {
        ur_init();uh_config(0,0,fault,0);
        if(ur_attempt()||ur_fds()!=before) return 3;
        if(!fault&&(!ur_view.saved||ur_view.needs_reread||ur_view.run_state!=UR_PID_OBSERVED)) return 4;
        if(fault&&!ur_view.needs_reread) return 5;
        if(!ur_view.saved&&(up_runs||up_acquires)) return 6;
        cases++;
    }
    for(int round=0;round<20;round++) for(int kind=1;kind<=3;kind++) {
        ur_init();if(kind==3) um_faults(0,1);else ur_fault(kind);
        if(kind==2) uh_event=ur_scratch_event;
        if(ur_attempt()||!ur_view.needs_reread||!ur_view.cleanup_needs_check) return 7;
        if(kind==3) unlink(LOCKFILE); /* only this fixture's known synthetic marker */
        if(ur_fds()!=before) return 8;
        cases++;
    }
    printf("upload report rounds=20 syncs=%d cases=%d fd_stable=1\n",syncs,cases);return 0;
}
#endif
