/* Whole native callback with original binding/source/locks and inert stock
 * engine hooks. No native registration, transport, microphone or new owner. */
#include <pthread.h>
/* Existing syscall-fault harness borrows wm_active through wake lock close.
 * Drop that TEST pointer immediately after release, before the settings owner
 * closes its fds. The adapter itself never knows or owns this observation. */
static void rn_binding_close(struct rec_binding *binding) {
    rec_binding_close(binding);wm_active=NULL;
}
#define rec_binding_close rn_binding_close
#include "recognition-native.inc"
#undef rec_binding_close
static int stream_source,pending_polls;
static float deferred_angle;
static pthread_mutex_t deferred_lock=PTHREAD_MUTEX_INITIALIZER;
static int rn_calls,rn_callbacks,rn_callback_errno,rn_context_ok,rn_mode,rn_nested;
static int rn_settings_free,rn_wake_free,rn_event;
static float rn_angle;
static char rn_context;
static struct rec_native_receipt rn_receipt;
static int rn_intercept(unsigned,float);
static int rn_probe(const char *path) {
    int fd=open(path,O_WRONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0) return 0;
    int free=flock(fd,LOCK_EX|LOCK_NB)==0;
    close(fd);return free;
}
static void rn_stock(void *context,unsigned event,float angle) {
    rn_callbacks++;rn_callback_errno=errno;rn_context_ok=context==&rn_context;
    rn_event=(int)event;rn_angle=angle;
    rn_settings_free=rn_probe(LX06_SETTINGS_DIR "/.lock");
    rn_wake_free=rn_probe(WM_LOCK_DIRECTORY "/lx06-ww-mutate.lock");
    errno=ERANGE; /* original callback owns its outgoing errno */
}
static void (*callback)(void *,unsigned,float)=rn_stock;
static void rn_record(const char *kind,unsigned event,float angle) {
    assert(!strcmp(kind,"official")&&event==1);(void)angle;
    cr_records++;errno=EIO;
}
static int rn_preempt(void) {cr_preempts++;errno=EIO;return 0;}
#define official_enabled cr_official_kws_enabled
#define bind_intercept rn_intercept
#define record_wake rn_record
#define lx06_session_preempt rn_preempt
#define syslog cr_syslog
#include "native-forward.generated.h"
#undef syslog
#undef lx06_session_preempt
#undef record_wake
#undef bind_intercept
#undef official_enabled
static int rn_call(struct rec_binding *binding,unsigned event,float angle,void *ctx) {
    assert(!ctx&&!rbc);rn_calls++;
    if(rn_mode==1) return -7;
    if(rn_mode==2) return 2; /* malformed truthy result is not acceptance */
    rbc=binding;wm_active=binding->wake->mutation;
    if(rn_mode==3) rn_nested=rn_intercept(event,angle);
    int rc=bind_intercept(event,angle);
    rbc=NULL;return rc;
}
static int rn_intercept(unsigned event,float angle) {
    struct wake_mutation_scope *previous_active=wm_active;
    int fd=rn_mode==4?-1:open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    struct rec_native_source source={.scripts=fd,.path=APPPERSIST,.wake=WWBASE,
        .locks=WM_LOCK_DIRECTORY,.owner=3,.epoch=4,.current=es_current,
        .review=es_review,.resolve=rw_resolve_prompt,.ready=rw_ready,.field="fixture_rec"};
    struct rec_native_receipt receipt;
    int saved=errno;
    int rc=rec_native_intercept(&source,event,angle,rn_call,NULL,&receipt);
    if(fd>=0) close(fd);
    wm_active=previous_active;rn_receipt=receipt;errno=saved;return rc;
}
void rn_reset(void) {
    assert(!rbc);rn_calls=rn_callbacks=rn_callback_errno=rn_context_ok=rn_mode=rn_event=0;
    rn_settings_free=rn_wake_free=0;rn_nested=-99;rn_angle=deferred_angle=0;
    stream_source=pending_polls=0;rn_receipt=(struct rec_native_receipt){0,-1,0};
}
int rn_forward(unsigned event,int incoming_errno) {
    errno=incoming_errno;forward_wake(&rn_context,event,0);return errno;
}
int rn_forward_angle(unsigned event,float angle,int incoming_errno) {
    errno=incoming_errno;forward_wake(&rn_context,event,angle);return errno;
}
float rn_callback_angle(void) {return rn_angle;}
void rn_option(int key,int value) {
    if(key==0) rn_mode=value;
    if(key==1) stream_source=value;
    if(key==2) pending_polls=value;
}
int rn_stat(int key) {
    int values[]={rn_calls,rn_callbacks,rn_callback_errno,rn_context_ok,rn_settings_free,
        rn_wake_free,official_pending,stream_source,pending_polls,rn_event,
        rn_receipt.entered,rn_receipt.result,rn_receipt.accepted,rn_nested,wm_close_fail};
    return key>=0&&key<15?values[key]:-1;
}
int rn_adapter_probe(int kind) {
    struct rec_native_source source={.scripts=-1};
    rn_receipt=(struct rec_native_receipt){9,9,9};errno=EDOM;
    int rc=rec_native_intercept(kind?&source:NULL,1,0,rn_call,NULL,&rn_receipt);
    assert(errno==EDOM);return rc;
}
#ifdef REC_NATIVE_RUNNER
static int rn_fds(void) {
    DIR *dir=opendir("/proc/self/fd");assert(dir);int n=0;while(readdir(dir)) n++;
    assert(!closedir(dir));return n;
}
int main(void) {
    uh_first_init();int before=rn_fds();
    const char *script="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n"
        "# 小爱通道唤醒词: 官方{query}\n# LX06-LOCAL-CHANNEL: 本地{query}\nexit 2\n";
    for(int round=0;round<20;round++) for(int failure=0;failure<3;failure++) {
        uh_init();rb_reset();rn_reset();wm_config(0,1,0,0);cr_config(0,0,0);rp_config(failure);
        es_write(APPPERSIST "/demo.sh",script,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
        assert(rn_forward(1,EDOM)==(failure?ERANGE:EDOM));
        assert(rn_calls==1&&rn_callbacks==(failure?1:0)&&!es_opens&&!es_matches&&!es_sinks);
        assert(!rbc&&!wm_active&&rn_fds()==before);
        if(failure) {
            assert(rn_context_ok&&rn_callback_errno==EDOM&&rn_settings_free&&rn_wake_free);
            assert(!official_pending&&stream_source==1&&stream_allowed&&cr_records==1&&!cr_preempts);
        } else {
            assert(rn_receipt.accepted==1&&!stream_allowed&&cr_records==1&&!cr_preempts);
            cr_config(0,0,0);assert(!rb_run(1,1)&&es_opens==1);
            struct lx06_listen_outcome out;
            assert(rb_poll("官方新内容",&out)==1&&out.status==LX06_LISTEN_HIT);
            assert(!rb_take(3,4)&&rb_take(3,4)<0&&es_sinks==1);rb_release();
        }
        assert(rn_fds()==before);
    }
    puts("native rounds=20 accepted=20 fallback=40 unlocked_stock=40 single_sink=20 fd_stable=1");return 0;
}
#endif
