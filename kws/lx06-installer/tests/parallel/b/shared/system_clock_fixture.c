/* Original A owner -> original calendar/global runner -> durable INTENT,
 * OPEN, K6 and release. Only Linux syscall results are injected. */
#define main retained_original_schedule_fixture_main
#include "t268_schedule_fixture.c"
#undef main
#include <errno.h>
#include <sys/timex.h>
#include <time.h>

static uint64_t sample_mono=UINT64_C(1000000000);
/* The first trusted sample lands exactly at 10:00. Original cold calendar
 * initialization correctly does not backfill dates before trust existed. */
static uint64_t sample_wall=UINT64_C(1794362399000000000);
static unsigned syscall_calls,fail_call,bad_timestamp;
static int sample_status=STA_PLL,sample_state=TIME_OK,late_error;
static long sample_tolerance=500L*65536L,sample_freq,sample_maxerror=1000;
static int widen;
int __wrap_adjtimex(struct timex *t) {
    assert(t&&t->modes==0);syscall_calls++;
    if(syscall_calls==fail_call){errno=EIO;return -1;}
    t->status=sample_status;t->tolerance=sample_tolerance;t->freq=sample_freq;
    t->maxerror=sample_maxerror;t->esterror=500;
    return late_error&&syscall_calls==4?TIME_ERROR:sample_state;
}
int __wrap_clock_gettime(clockid_t which,struct timespec *t) {
    syscall_calls++;
    if(syscall_calls==fail_call){errno=EIO;return -1;}
    uint64_t value;
    if(which==CLOCK_REALTIME)value=sample_wall+500;
    else {assert(which==CLOCK_MONOTONIC);value=sample_mono+(syscall_calls==5?(widen?200000000:1000):0);}
    t->tv_sec=(time_t)(value/1000000000);t->tv_nsec=(long)(value%1000000000);
    if(which==CLOCK_REALTIME) {
        if(bad_timestamp==1)t->tv_nsec=-1;
        if(bad_timestamp==2)t->tv_nsec=1000000000;
        if(bad_timestamp==3)t->tv_sec=-1;
        if(bad_timestamp==4)t->tv_sec=(time_t)INT64_MAX;
    }
    return 0;
}
static void advance(int64_t extra) {
    sample_mono+=1000000000;sample_wall=(uint64_t)((int64_t)sample_wall+1000000000+extra);
    syscall_calls=0;
}
static int system_poll(consumer *c,struct lx06_system_clock *source,int idle) {
    syscall_calls=0;
    int rc=br_object_schedule_poll_system(&c->object,c->owner,&c->f.runner,source,idle,&c->candidate);
    assert(syscall_calls==5);return rc;
}
static int system_start(consumer *c,struct lx06_system_clock *source) {
    syscall_calls=0;
    int rc=br_object_schedule_start_system(&c->object,c->owner,&c->f.runner,source,1,1,7,
        "01939000-0000-7000-8000-000000000001",c->open,sizeof(c->open));
    assert(syscall_calls==5);return rc;
}
static void finish(consumer *c,struct lx06_system_clock *source) {
    uint64_t now=source->mono_ns/1000000;
    const char *ack="{\"state\":\"started\",\"task_id\":\"synthetic\",\"command_id\":\"01939000-0000-7000-8000-000000000001\"}";
    assert(receive(c,6,ack,now+1)==BR_RUN_WAIT);
    assert(receive(c,32,"{\"kind\":\"result\",\"text\":\"synthetic completion\"}",now+2)==BR_RUN_RECEIPT);
    int64_t wall;uint64_t mono;advance(0);
    assert(lx06_system_clock_read(source,&wall,&mono)==1);
    assert(br_schedule_runner_sync_policy(&c->f.runner,1,&c->f.inbox,(uint64_t)wall,1,BR_SPEECH_SCHEDULED)==BR_ACCEPTED_SILENT);
    assert(c->f.scripts[0].records[0].phase==BR_SCHED_TERMINAL&&c->f.inbox.count==1);
    assert(br_schedule_runner_tick(&c->f.runner,1,mono,0)==BR_RUN_IDLE);
    assert(release(c)==1&&!c->object.held);
}
int main(int argc,char **argv) {
    assert(argc==3);int mode=atoi(argv[2]);
    int dir=open(argv[1],O_RDONLY|O_DIRECTORY);assert(dir>=0);
    const char *raw="{\"version\":1,\"items\":[{\"id\":\"one\",\"enabled\":true,\"calendar\":{\"kind\":\"daily\"},\"time\":{\"kind\":\"fixed\",\"at\":\"10:00\"},\"run\":{\"action\":\"demo.search\",\"params\":{\"query\":\"synthetic\"}}}]}";
    consumer *c=calloc(1,sizeof(*c));assert(c);setup(c,raw,strlen(raw),dir);
    const char *caps="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\",\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},\"ops\":[{\"name\":\"search\",\"params\":{\"query\":{\"type\":\"string\"}},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}";
    assert(fixture_caps(&c->f,7,100,caps,strlen(caps))==1);
    assert(br_schedule_reconciled(&c->f.scripts[0].s)==1);
    struct lx06_system_clock source={0};br_schedule_runner *runner=&c->f.runner;
    assert(system_poll(c,&source,1)<0&&!runner->candidate&&!c->f.sends);
    advance(0);assert(system_poll(c,&source,1)==1&&runner->candidate&&!c->f.sends);
    advance(0);
    if(mode>=1&&mode<=5)fail_call=(unsigned)mode;
    if(mode>=6&&mode<=9)bad_timestamp=(unsigned)mode-5;
    if(mode==10)sample_status|=STA_UNSYNC;
    if(mode==11)sample_status|=STA_CLOCKERR;
    if(mode==12)sample_state=TIME_ERROR;
    if(mode==13)sample_state=TIME_INS;
    if(mode==14)sample_status|=STA_INS;
    if(mode==15)sample_status|=STA_PPSERROR;
    if(mode==16)sample_status|=STA_PPSTIME;
    if(mode==17)sample_status|=0x10000;
    if(mode==18)sample_tolerance=500L*65536L+1;
    if(mode==19)sample_tolerance=0;
    if(mode==20)sample_freq=sample_tolerance+1;
    if(mode==21)sample_maxerror=16000000;
    if(mode==22)late_error=1;
    if(mode==23)sample_mono-=1000000000;
    if(mode==24)sample_mono-=1500000000;
    if(mode==25)widen=1;
    if(mode==26)sample_wall+=60000000000;
    if(mode==27)sample_wall-=60000000000;
    if(mode==28)sample_wall+=1000000;
    if(mode==29)sample_wall+=500000;
    if(mode==30)sample_wall-=500000;
    if(mode==31) {
        assert(system_poll(c,&source,0)<0&&!runner->candidate&&!c->f.sends);goto done;
    }
    if(mode==34) {
        sample_status|=STA_UNSYNC;
        assert(system_start(c,&source)==BR_OBJECT_INVALID&&!runner->candidate&&!c->f.sends);
        sample_status=STA_PLL;advance(0);
        assert(system_poll(c,&source,1)<0&&!runner->candidate&&!c->f.sends);
        advance(0);assert(system_poll(c,&source,1)==1&&runner->candidate&&!c->f.sends);
        advance(0);
    }
    if(mode>=1&&mode<=28) {
        assert(system_start(c,&source)==BR_OBJECT_INVALID);
        assert(!runner->candidate&&!c->f.sends&&!c->f.acquires&&!c->object.held);
        goto done;
    }
    assert(system_start(c,&source)==BR_RUN_WAIT);
    assert(c->f.sends==1&&c->f.acquires==1&&c->object.held);
    assert(c->f.sent_length>48&&!memcmp(c->f.sent,"DCG1",4));
    assert(strstr((char *)c->f.sent+48,"demo.search"));
    finish(c,&source);assert(c->f.sends==1);
    if(mode==32||mode==33) {
        int32_t consumed=c->f.scripts[0].records[0].highwater;
        advance(mode==32?-INT64_C(86400000000000):INT64_C(180000000000000));
        assert(system_poll(c,&source,1)<0&&!runner->candidate&&c->f.sends==1);
        advance(0);assert(system_poll(c,&source,1)<0&&!runner->candidate&&c->f.sends==1);
        advance(0);assert(system_poll(c,&source,1)==0&&!runner->candidate&&c->f.sends==1);
        assert(c->f.scripts[0].records[0].highwater>=consumed);
        assert(system_start(c,&source)==BR_OBJECT_INVALID&&c->f.sends==1);
    }
done:
    printf("{\"mode\":%d,\"sends\":%d,\"acquires\":%d,\"candidate\":%d,\"k6_rows\":%u,\"calls\":%u}\n",
        mode,c->f.sends,c->f.acquires,runner->candidate,c->f.inbox.count,syscall_calls);
    br_store_close(&c->f.scripts[0].store);br_store_close(&c->f.inbox_store);close(dir);eo_free(c->owner);free(c);return 0;
}
