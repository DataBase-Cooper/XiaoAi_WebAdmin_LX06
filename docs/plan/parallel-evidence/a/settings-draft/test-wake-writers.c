/* Original handlers with inert engine/log hooks; no original route registration.
 * Each writer callback borrows the SAME mutation participant as wake review. */
#ifndef LX06_WAKE_WRITER_FIXTURE
#error "wake writer tests are fixture-only"
#endif
#include <stdarg.h>
static struct wake_mutation_scope *wm_active,*wm_held;
static ctl_owner_gate wm_gate,wm_inside;
static void *wm_gate_context,*wm_inside_context;
static int wm_lock_errors,wm_rename_calls,wm_rename_fail,wm_close_fail;
static void wm_check_lock(void) {
    if(!wm_active) {wm_lock_errors++;return;}
    int fd=app_open_file(wm_active->locks,"lx06-ww-mutate.lock",O_RDWR);
    if(fd<0||flock(fd,LOCK_EX|LOCK_NB)==0||errno!=EWOULDBLOCK) wm_lock_errors++;
    if(fd>=0) close(fd);
}
static int wm_guarded_rename(const char *from,const char *to) {
    wm_rename_calls++;
    if(wake_mutation_guard(wm_active,wm_gate,wm_gate_context)) {errno=ECANCELED;return -1;}
    wm_check_lock();
    if(wm_rename_fail) {wm_rename_fail=0;errno=EIO;return -1;}
    return rename(from,to);
}
#include "wake-writers.generated.h"
int __real_close(int);
int __wrap_close(int fd) {
    int fail=wm_close_fail&&wm_active&&wm_active->lock==fd;
    int rc=__real_close(fd);
    if(fail) {wm_close_fail=0;errno=EIO;return -1;}
    return rc;
}
struct wm_request { int kind,fd;const char *body; };
static int wm_dispatch(struct wake_mutation_scope *scope,void *ctx) {
    struct wm_request *request=ctx;
    if(wm_active) return -90;
    wm_active=scope;wm_check_lock();
    int rc=0;
    if((wm_inside&&wm_inside(wm_inside_context))||wake_mutation_current(scope)) rc=-91;
    else switch(request->kind) {
    case 1:h_ww_official(request->fd,request->body);break;
    case 2:h_ww_official_bind(request->fd,request->body);break;
    case 3: {
        char id[80];rc=lx06_official_bind_decide_at(LX06_OFFICIAL_BIND_PATH,APPPERSIST,id,sizeof(id));break;
    }
    case 4:wm_original_uninstall_cleanup(request->body);break;
    default:rc=-92;break;
    }
    /* wm_active remains borrowed through close, so the test can inject an
     * actual-close-then-error without leaking/retrying the released fd. */
    return rc;
}
int wm_run(int kind,int fd,const char *body,ctl_owner_gate gate,void *gate_ctx,
        ctl_owner_gate inside,void *inside_ctx,struct wake_mutation_call *out) {
    if(wm_active||wm_held) return -1;
    struct wm_request request={kind,fd,body};
    wm_gate=gate;wm_gate_context=gate_ctx;wm_inside=inside;wm_inside_context=inside_ctx;
    int rc=wake_mutation_run(WWBASE,/* same original lock, no creation */
        WM_LOCK_DIRECTORY,wm_dispatch,&request,gate,gate_ctx,out);
    wm_active=NULL;wm_gate=wm_inside=NULL;wm_gate_context=wm_inside_context=NULL;
    return rc;
}
int wm_hold(void) {
    if(wm_held||wm_active) return -1;
    wm_held=wake_mutation_acquire(WWBASE,WM_LOCK_DIRECTORY);return wm_held?0:-1;
}
int wm_unhold(void) {
    struct wake_mutation_scope *scope=wm_held;wm_held=NULL;return wake_mutation_release(scope);
}
static int wm_original_calls;
static void wm_original_work(int fd,const char *body) { (void)fd;(void)body;wm_original_calls++; }
int wm_enrollment_wrapper(int fd) {
    int before=wm_original_calls;ww_modify(wm_original_work,fd,"{}");return wm_original_calls-before;
}
void wm_config(int recording,int allowed,int rename_fail,int close_fail) {
    wm_recording=recording;wm_allowed=allowed;wm_rename_fail=rename_fail;wm_close_fail=close_fail;
    wm_gate_calls=wm_log_calls=wm_lock_errors=wm_rename_calls=0;
}
int wm_value(int key) {
    switch(key) {case 0:return wm_gate_calls;case 1:return wm_log_calls;case 2:return wm_lock_errors;
    case 3:return wm_rename_calls;case 4:return wm_active!=NULL;case 5:return wm_held!=NULL;default:return -1;}
}
#ifdef WAKE_WRITER_RUNNER
static int wm_refuse_gate(void *ctx) { (void)ctx;return -1; }
static int wm_recursive_gate(void *ctx) {
    /* Ignoring the nested refusal must not restore the outer borrow. */
    (void)wake_mutation_guard(ctx,NULL,NULL);return 0;
}
static int wm_fds(void) {
    DIR *dir=opendir("/proc/self/fd");if(!dir) return -1;
    int n=0;while(readdir(dir)) n++;closedir(dir);return n;
}
int main(int argc,char **argv) {
    uh_first_init();int before=wm_fds(),cases=0;
    if(argc==2&&!strcmp(argv[1],"--blocked")) {
        for(int kind=1;kind<=4;kind++) {
            struct wake_mutation_call out;
            if(wm_run(kind,-1,"{}",NULL,NULL,NULL,NULL,&out)!=-1||out.entered||
               out.result!=-1||out.release_failed||wm_gate_calls||wm_rename_calls||wm_value(4)||
               wm_fds()!=before) return 5;
        }
        int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)) return 7;
        if(wm_enrollment_wrapper(sv[0])) return 8;
        close(sv[0]);char response[2048];ssize_t n=read(sv[1],response,sizeof(response)-1);
        if(n<=0) return 9;
        response[n]=0;close(sv[1]);
        if(!strstr(response,"HTTP/1.1 409 ")||wm_fds()!=before) return 10;
        puts("blocked original writer callbacks=0 fd_stable=1");return 0;
    }
    if(argc!=1) return 6;
    for(int mode=0;mode<2;mode++) {
        if(wm_hold()||wake_mutation_guard(wm_held,mode?wm_recursive_gate:wm_refuse_gate,wm_held)!=-1||
           wake_mutation_current(wm_held)!=-1||wake_mutation_guard(wm_held,NULL,NULL)!=-1||wm_unhold()||
           wm_fds()!=before) return 11;
    }
    for(int round=0;round<20;round++) for(int kind=1;kind<=4;kind++) {
        uh_init();wm_config(0,1,0,0);
        int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)) return 1;
        struct wake_mutation_call out;
        const char *body=kind==1?"{\"on\":\"0\"}":kind==2?"{\"script\":\"\"}":"absent.sh";
        if(wm_run(kind,sv[0],body,NULL,NULL,NULL,NULL,&out)||!out.entered||out.result||
           out.release_failed||wm_value(2)||wm_value(4)||wm_value(5)) return 2;
        close(sv[0]);char response[2048];
        if(kind<=2&&read(sv[1],response,sizeof(response))<=0) return 3;
        close(sv[1]);cases++;if(wm_fds()!=before) return 4;
    }
    puts("wake writer rounds=20 cases=80 fd_stable=1 sticky_guard_cases=2");return 0;
}
#endif
