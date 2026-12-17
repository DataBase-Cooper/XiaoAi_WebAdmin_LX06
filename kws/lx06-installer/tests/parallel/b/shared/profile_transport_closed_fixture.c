/* LX06_TEST_FIXTURE_ONLY: original TLS/profile/session, no device IO. */
#define _GNU_SOURCE
#include "t267_profile_fixture.c"
#include <signal.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

typedef struct { fixture base; unsigned acks,closed_events; int ack_before,ack_after,closed_inside; } observed;
static void event(void *context,const br_session *session,uint64_t now,int kind){
    observed *o=context;(void)session;(void)now;
    if(kind==BR_OP_ACK){
        o->acks++;
        o->ack_before=br_profile_transport_closed(o->base.profile,1,7);
        br_profile_close(o->base.profile,1,7); /* Busy original pump must refuse. */
        o->ack_after=br_profile_transport_closed(o->base.profile,1,7);
    }
    if(kind==BR_OP_CLOSED){o->closed_events++;o->closed_inside=br_profile_transport_closed(o->base.profile,1,7);}
}
static int pump(fixture *f,int wanted,uint64_t run,uint64_t epoch){
    struct timespec start,current;
    if(clock_gettime(CLOCK_MONOTONIC,&start))return 0;
    do{
        int rc=profile_fixture_pump(f,run,epoch);if(rc==wanted)return 1;
        if(rc<0&&wanted>=0)return 0;
        usleep(2000);
        if(clock_gettime(CLOCK_MONOTONIC,&current))return 0;
    }while(current.tv_sec-start.tv_sec<5);
    return 0;
}
#define REQUIRE(x) do{if(!(x)){fprintf(stderr,"failed line %u: %s\n",__LINE__,#x);goto done;}}while(0)
int main(int argc,char **argv){
    if(argc!=6)return 2;
    signal(SIGPIPE,SIG_IGN);int ok=0;observed *o=calloc(1,sizeof(*o));
    if(!o)return 3;
    fixture *f=&o->base;unsigned char pin[32];
    const char *mode=argv[1];unsigned port=(unsigned)strtoul(argv[2],NULL,10),second=(unsigned)strtoul(argv[5],NULL,10);
    for(unsigned i=0;i<32;i++){unsigned value;if(sscanf(argv[4]+2*i,"%2x",&value)!=1){free(o);return 4;}pin[i]=(unsigned char)value;}
    f->profile=br_profile_new();REQUIRE(f->profile);
    REQUIRE(br_profile_transport_closed(NULL,1,7)==BR_PROFILE_INVALID);
    REQUIRE(br_profile_transport_closed(f->profile,1,7)==BR_PROFILE_INVALID);
    const char *open="{\"action\":\"caps.request\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"script_id\":\"fixture.sh\",\"wake_source\":\"local\"}";
    int rc=profile_fixture_dial(f,"127.0.0.1",port,argv[3],"fixture_token_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",pin,1,7,open,strlen(open));
    if(!strcmp(mode,"badpin")){
        REQUIRE(rc==BR_PROFILE_CLOSED);REQUIRE(br_profile_transport_closed(f->profile,1,7)==1);
        REQUIRE(br_profile_transport_closed(f->profile,0,7)==BR_PROFILE_INVALID);ok=1;goto done;
    }
    REQUIRE(rc==BR_PROFILE_CONNECTED);REQUIRE(br_profile_transport_closed(f->profile,1,7)==0);
    REQUIRE(pump(f,BR_DISC_CAPS,1,7));
    if(!strcmp(mode,"replace")){
        br_profile_close(f->profile,1,7);REQUIRE(br_profile_transport_closed(f->profile,1,7)==1);
        const char *next="{\"action\":\"caps.request\",\"epoch\":8,\"command_id\":\"01939000-0000-7000-8000-000000000003\",\"script_id\":\"fixture.sh\",\"wake_source\":\"local\"}";
        REQUIRE(profile_fixture_dial(f,"127.0.0.1",second,argv[3],"fixture_token_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",pin,2,8,next,strlen(next))==1);
        REQUIRE(br_profile_transport_closed(f->profile,1,7)==BR_PROFILE_INVALID);
        br_profile_close(f->profile,1,7);REQUIRE(br_profile_transport_closed(f->profile,2,8)==0);
        REQUIRE(pump(f,BR_DISC_CAPS,2,8));
        br_profile_close(f->profile,2,8);REQUIRE(br_profile_transport_closed(f->profile,2,8)==1);ok=1;goto done;
    }
    REQUIRE(profile_fixture_begin(f,1,7)==1);
    REQUIRE(br_profile_events(f->profile,1,7,event,o)==1);
    const char *business="{\"action\":\"demo.search\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000002\",\"script_id\":\"fixture.sh\",\"wake_source\":\"local\",\"params\":{\"query\":\"fixture\"}}";
    REQUIRE(profile_fixture_send(f,1,7,5,business,strlen(business))==1);
    REQUIRE(pump(f,BR_OP_ACK,1,7));REQUIRE(o->acks==1&&o->ack_before==0&&o->ack_after==0);
    REQUIRE(br_profile_transport_closed(f->profile,1,7)==0);
    REQUIRE(br_profile_transport_closed(f->profile,2,8)==BR_PROFILE_INVALID);
    if(!strcmp(mode,"disconnect")){
        REQUIRE(pump(f,BR_PROFILE_CLOSED,1,7));REQUIRE(!f->session.terminal);
    }else{
        REQUIRE(pump(f,BR_OP_READY,1,7));REQUIRE(f->session.terminal);
        REQUIRE(br_profile_transport_closed(f->profile,1,7)==0);
        br_profile_close(f->profile,1,7);
    }
    REQUIRE(o->closed_events&&o->closed_inside==0);
    REQUIRE(br_profile_transport_closed(f->profile,1,7)==1);
    REQUIRE(f->session.owned==1); /* Transport closure never releases a ticket. */
    REQUIRE(!f->reap&&f->reaps==0);ok=1;
done:
    if(ok)printf("{\"mode\":\"%s\",\"transport_closed\":true,\"ticket_auto_released\":false,\"ack_busy_close_refused\":%s}\n",mode,o->acks?"true":"false");
    if(f->profile)br_profile_free(f->profile);
    free(o);return ok?0:1;
}
