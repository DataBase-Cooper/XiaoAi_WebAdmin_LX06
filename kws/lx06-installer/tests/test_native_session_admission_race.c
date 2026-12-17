/* Isolated production wake callbacks versus the real session-run process.
 * Exercise both orders of the race and the hardware wake deferred by a
 * preempted session. No device, network or actual user script is involved. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>
#include <signal.h>
#include <errno.h>
static char sw[1024], ev[1024], session[1024], epoch_path[1024], bind_path[1024];
#define LX06_OFFICIAL_FILE sw
#define LX06_NATIVE_EVENT ev
#define LX06_NATIVE_REQUEST "request"
#define LX06_SESSION_FILE session
#define LX06_IDLE_EPOCH_FILE epoch_path
#define LX06_OFFICIAL_BIND_PATH bind_path
#include "../hooks/xiaoai/session-owner.h"
static int injected_busy(void);
static int injected_take_idle(void);
static void *fixture_dlsym(void *handle,const char *symbol);
#define lx06_session_busy injected_busy
#define lx06_session_take_idle injected_take_idle
#define dlsym fixture_dlsym
#include "../hooks/xiaoai/native-wake-bridge.c"
#undef dlsym
#undef lx06_session_busy
#undef lx06_session_take_idle

static const char *runner;
static pid_t contender=-1;
static int fixture_error, armed, wake_calls, wuw_calls, inline_wuw, local_wake, local_starts;
static int cancel_ready=-1, cancel_continue=-1;
static unsigned char pcm[320];

static int status_of(pid_t child) {
    int status;
    if(child<=0 || waitpid(child,&status,0)!=child || !WIFEXITED(status)) return -1;
    return WEXITSTATUS(status);
}
static int attempt_session(void) {
    pid_t child=fork();
    if(child==0) {
        execl(runner,runner,"run","competing-session","/bin/true",(char *)NULL);
        _exit(127);
    }
    return status_of(child);
}
static void maybe_start_contender(void) {
    if(!armed) return;
    armed=0;
    int ready[2];
    if(pipe(ready)) { fixture_error=1; return; }
    contender=fork();
    if(contender==0) {
        close(ready[0]);
        char fd[32];
        snprintf(fd,sizeof(fd),"%d",ready[1]);
        execl(runner,runner,"run","contending-first","sh","-c",
              "eval 'printf x >&'\"$1\"; exec sleep 5","sh",fd,(char *)NULL);
        _exit(127);
    }
    close(ready[1]);
    char c;
    if(contender<0 || read(ready[0],&c,1)!=1 || c!='x' || !lx06_session_busy())
        fixture_error=1;
    close(ready[0]);
}
static int injected_busy(void) {
    int observed=lx06_session_busy();
    maybe_start_contender();
    return observed;
}
static int injected_take_idle(void) {
    maybe_start_contender();
    return lx06_session_take_idle();
}
static void observe_wuw(unsigned flags,const void *data,int bytes,unsigned offset,void *extra) {
    (void)extra;
    if(flags!=1) fixture_error=1;
    const unsigned char *received=data;
    if(local_wake) {
        if(bytes!=(int)(NATIVE_EPOCH_MIN_BLOCKS*NATIVE_EPOCH_BYTES) || offset) fixture_error=1;
        else for(int i=0;i<bytes;i++)
            if(received[i]) fixture_error=1;
    } else if(bytes!=(int)sizeof(pcm) || offset!=10 || memcmp(data,pcm,sizeof(pcm))) fixture_error=1;
    if(attempt_session()!=75) fixture_error=1;
    wuw_calls++;
}
static void stock(void *ctx,unsigned event,float angle) {
    (void)ctx;
    if(event!=1) return;
    if(angle!=(local_wake ? 0.0f : 12.0f) || attempt_session()!=75) fixture_error=1;
    wake_calls++;
    if(inline_wuw) forward_wuw(1,pcm,sizeof(pcm),10,NULL);
}
static void stock_start(void) {
    if(attempt_session()!=75) fixture_error=1;
    local_starts++;
    if(cancel_ready>=0) {
        char next;
        if(write(cancel_ready,"x",1)!=1 || read(cancel_continue,&next,1)!=1 || next!='y')
            fixture_error=1;
    }
}
static int stock_asr_inactive(void) { return 0; }
static void *fixture_dlsym(void *handle,const char *symbol) {
    (void)handle;
    if(!strcmp(symbol,"get_asr_flag")) return (void *)stock_asr_inactive;
    return !strcmp(symbol,"set_wakeup_status") ? (void *)stock_start : NULL;
}
static int publish_attested_request(void) {
    unsigned char epoch[LX06_IDLE_EPOCH_BYTES], source[LX06_IDLE_EPOCH_BYTES]={1};
    if(lx06_idle_epoch_snapshot(epoch)) return -1;
    uint64_t tick=lx06_idle_epoch_now_ms();
    if(!tick) return -1;
    unsigned char audio[NATIVE_EPOCH_BYTES]={0};
    for(unsigned i=0;i<NATIVE_EPOCH_MIN_BLOCKS;i++) {
        audio[0]=(unsigned char)(42+i);
        lx06_native_audio_epoch(audio,source,epoch,(uint64_t)i*NATIVE_EPOCH_SAMPLES,tick);
    }
    FILE *f=fopen(LX06_NATIVE_REQUEST,"w");
    if(!f) return -1;
    fputs("wake3 ",f);
    for(unsigned i=0;i<sizeof(epoch);i++) fprintf(f,"%02x",epoch[i]);
    fputc(' ',f);
    for(unsigned i=0;i<sizeof(source);i++) fprintf(f,"%02x",source[i]);
    fprintf(f," 0 %u %llu\n",NATIVE_EPOCH_SAMPLES*NATIVE_EPOCH_MIN_BLOCKS,
            (unsigned long long)(tick+NATIVE_EPOCH_MAX_AGE_MS));
    return fclose(f);
}
static void *cancellable_poll(void *unused) {
    (void)unused;
    for(int i=0;i<5;i++) lx06_native_poll();
    pthread_testcancel();
    return NULL;
}
int main(int argc,char **argv) {
    if(argc!=3 || strlen(argv[1])>900 || chdir(argv[1])) return 2;
    runner=argv[2];
    snprintf(sw,sizeof(sw),"%s/switch",argv[1]);
    snprintf(ev,sizeof(ev),"%s/event",argv[1]);
    snprintf(session,sizeof(session),"%s/session",argv[1]);
    snprintf(epoch_path,sizeof(epoch_path),"%s/session.epoch",argv[1]);
    snprintf(bind_path,sizeof(bind_path),"%s/bind",argv[1]);
    FILE *f=fopen(sw,"w");
    if(!f || fputs("1",f)<0 || fclose(f)) return 2;
    callback=stock;
    upload_wuw=observe_wuw;
    pcm[100]=42;

    /* A competitor arriving from within either native callback must lose.
     * WUW nested in the same process still succeeds under the reservation. */
    inline_wuw=1;
    forward_wake(NULL,1,12.0f);
    if(fixture_error || wake_calls!=1 || wuw_calls!=1 || lx06_session_busy()) return 1;
    puts("PASS: actual session-run cannot start inside native wake or its WUW");

    /* A runner already admitted before native reservation wins temporarily.
     * Native preemption and the verified stock WUW replay must still work. */
    inline_wuw=0;
    armed=1;
    forward_wake(NULL,1,12.0f);
    if(fixture_error || wake_calls!=1 || official_pending!=1) return 1;
    forward_wuw(1,pcm,sizeof(pcm),10,NULL);
    if(wuw_calls!=1 || status_of(contender)!=0 || lx06_session_busy()) return 1;
    for(int i=0;i<5;i++) lx06_native_poll();
    if(fixture_error || wake_calls!=2 || wuw_calls!=2 || official_pending || attempt_session()!=0)
        return 1;
    puts("PASS: stock wake preempts and replays only after the actual session closed");

    local_wake=1;
    if(publish_attested_request()) return 2;
    for(int i=0;i<5;i++) lx06_native_poll();
    if(fixture_error || wake_calls!=3 || wuw_calls!=3 || local_starts!=1 ||
        !access(LX06_NATIVE_REQUEST,F_OK) || attempt_session()!=0) {
        fprintf(stderr,"local handoff: error=%d wake=%d wuw=%d start=%d request=%d\n",
            fixture_error,wake_calls,wuw_calls,local_starts,access(LX06_NATIVE_REQUEST,F_OK)==0);
        return 1;
    }
    puts("PASS: guarded local handoff holds the real lease through native wake, silent WUW and start");

    int ready[2], proceed[2];
    if(pipe(ready) || pipe(proceed)) return 2;
    cancel_ready=ready[1]; cancel_continue=proceed[0];
    if(publish_attested_request()) return 2;
    pthread_t worker;
    if(pthread_create(&worker,NULL,cancellable_poll,NULL)) return 2;
    char next;
    if(read(ready[0],&next,1)!=1 || next!='x' || pthread_cancel(worker) || write(proceed[1],"y",1)!=1)
        return 2;
    void *worker_status=NULL;
    if(pthread_join(worker,&worker_status) || worker_status!=PTHREAD_CANCELED || fixture_error ||
        local_starts!=2 || pthread_mutex_trylock(&callback_registration_lock) || attempt_session()!=0)
        return 1;
    pthread_mutex_unlock(&callback_registration_lock);
    close(ready[0]); close(ready[1]); close(proceed[0]); close(proceed[1]);
    puts("PASS: DNN worker cancellation releases the callback gate and real session lease");

    unlink(sw);
    unlink(ev);
    unlink(epoch_path);
    unlink(session);
    return 0;
}
