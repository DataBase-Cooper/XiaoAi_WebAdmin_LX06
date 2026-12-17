/* Host-only: original webd loop and frozen clock provider, synthetic kernel
 * discipline/wall clock, real monotonic/select/loopback sockets. No webd_main,
 * device files, real maintenance callbacks, scheduler or execution authority. */
#include "../hooks/webd/webd.c"
#include <assert.h>
#include <sys/timex.h> /* Host fixture owns TIME_OK/TIME_ERROR declarations. */
#ifdef NDEBUG
#error "Clock loop assertions must remain enabled"
#endif

enum { GOOD, UNSYNC, BAD_DISCIPLINE, BAD_WALL };
static int mode,select_failure,lfd,peer=-1;
static int64_t wall_shift;
static unsigned queries,wall_reads,loops,audio,reaps,watchdogs,sweeps;

int __real_clock_gettime(clockid_t,struct timespec *);
int __wrap_clock_gettime(clockid_t id,struct timespec *out) {
    if(id!=CLOCK_REALTIME)return __real_clock_gettime(id,out);
    ++wall_reads;
    if(mode==BAD_WALL){errno=EIO;return -1;}
    int rc=__real_clock_gettime(CLOCK_MONOTONIC,out);
    if(!rc)out->tv_sec+=(time_t)(INT64_C(1700000000)+wall_shift);
    return rc;
}
int __wrap_adjtimex(struct timex *out) {
    ++queries;assert(out->modes==0); /* No clock adjustment is permitted. */
    if(mode==BAD_DISCIPLINE){errno=EPERM;return -1;}
    memset(out,0,sizeof(*out));out->tolerance=500L*65536L;
    if(mode==UNSYNC){out->status=STA_UNSYNC;return TIME_ERROR;}
    return TIME_OK;
}
int __real_select(int,fd_set *,fd_set *,fd_set *,struct timeval *);
int __wrap_select(int n,fd_set *r,fd_set *w,fd_set *e,struct timeval *tv) {
    if(select_failure){errno=select_failure;return -1;}
    return __real_select(n,r,w,e,tv);
}
static void cb_reap(void){++reaps;}
static void cb_watchdog(void){++watchdogs;}
static void cb_sweep(void){++sweeps;}
static void cb_audio(void){++audio;}
static const webd_loop_callbacks callbacks={cb_reap,cb_watchdog,cb_sweep,cb_audio};

static void step(void) {
    unsigned q=queries,w=wall_reads,a=audio;
    webd_loop_step(lfd,&callbacks);++loops;
    assert(queries==q+2&&wall_reads==w+1&&audio==a+1);
    assert(watchdogs==sweeps);
}
static int read_now(void) {
    int64_t wall;uint64_t mono;
    int rc=webd_system_clock_read(&wall,&mono);
    if(rc==1)assert(wall>0&&mono>0);
    return rc;
}
static void setup(void) {
    http_budget_init(); /* Same bounded connection storage as webd_main. */
    for(unsigned i=0;i<MAXCONN;i++){conns[i].fd=-1;conns[i].ota_fd=-1;}
    struct sockaddr_in address={0};socklen_t size=sizeof(address);
    address.sin_family=AF_INET;address.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
    lfd=socket(AF_INET,SOCK_STREAM,0);assert(lfd>=0);
    assert(!bind(lfd,(struct sockaddr *)&address,sizeof(address)));
    assert(!listen(lfd,4));assert(!fcntl(lfd,F_SETFL,O_NONBLOCK));
    assert(!getsockname(lfd,(struct sockaddr *)&address,&size));
    peer=socket(AF_INET,SOCK_STREAM,0);assert(peer>=0);
    assert(!connect(peer,(struct sockaddr *)&address,sizeof(address)));
}
static void cleanup(void) {
    for(unsigned i=0;i<MAXCONN;i++)if(conns[i].fd>=0)conn_close(&conns[i]);
    close(peer);close(lfd);
}
int main(int argc,char **argv) {
    assert(argc==2);
    if(!strcmp(argv[1],"restart")) {
        assert(read_now()==0);assert(read_now()==1);
        puts("fresh_process first=untrusted second=trusted");return 0;
    }
    setup();step();assert(conns[0].fd>=0);
    /* The actual first loop established a baseline; the next actual sample
     * can become trusted. This state survives subsequent original loop calls. */
    assert(read_now()==1);
    if(!strcmp(argv[1],"ready")) {
        for(unsigned i=0;i<24;i++){
            assert(write(peer,"G",1)==1);step();assert(read_now()==1);
        }
        assert(conns[0].buflen==24);
    } else if(!strcmp(argv[1],"errors")) {
        for(int bad=UNSYNC;bad<=BAD_WALL;bad++) {
            mode=bad;step();assert(read_now()==0);
            mode=GOOD;assert(read_now()==0);assert(read_now()==1);
        }
        select_failure=EINTR;step();assert(read_now()==1);
        select_failure=EBADF;step();assert(read_now()==1);
        select_failure=0;step();assert(read_now()==1);
    } else if(!strcmp(argv[1],"jump")) {
        wall_shift=3600;step();
        /* The loop observed the discontinuity. A consumer still needs two
         * new compatible samples; no cached trusted sample is returned. */
        assert(read_now()==0);assert(read_now()==1);
        wall_shift=0;step();assert(read_now()==0);assert(read_now()==1);
    } else if(!strcmp(argv[1],"point-of-use")) {
        step();mode=UNSYNC;assert(read_now()==0);
        mode=GOOD;assert(read_now()==0);assert(read_now()==1);
    } else assert(0);
    cleanup();
    printf("loops=%u discipline_queries=%u wall_reads=%u audio_dispatches=%u clean_exit=1\n",
           loops,queries,wall_reads,audio);
    return 0;
}
