/* LX06_TEST_FIXTURE_ONLY: real caps/JSON/Wire, injected A/transport owners.
 * Not a session-preserving production operation/flow adapter. */
#include "../../../../runtime/dialogue-core/bridge/ctl.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct {
    br_ctl ctl;br_caps caps;br_json scratch;
    int opts[10],counts[16];unsigned frames[128],frame_count;
    uint64_t remaining;unsigned start_ms,max_ms;
    unsigned char restored[8193],request[8193],wire[8240];size_t wire_length;
    dc_wire_packet packet;
    unsigned probe_mask,probe_seen,probe_calls,probe_failures;int probing,probe_only;
    unsigned loss_mask,loss_seen;int loss_mode;
} fixture;
/* Deliberately hostile synchronous owner callbacks, never production IO. */
static void probe(fixture *f,unsigned point){
    if(f->loss_mask&(1u<<point)){
        f->loss_mask&=~(1u<<point);f->loss_seen|=1u<<point;
        if(f->loss_mode==1)f->caps.ready=0;
        else if(f->loss_mode==2)f->caps.connection++;
        else if(f->loss_mode==3)br_caps_begin(&f->caps,8);
        else br_caps_forget(&f->caps);
    }
    if(!(f->probe_mask&(1u<<point))||f->probing)return;
    f->probing=1;f->probe_seen|=1u<<point;f->probe_calls++;
    br_ctl *s=&f->ctl;br_ctl *before=malloc(sizeof(*before));
    br_json *scratch=malloc(sizeof(*scratch));
    if(!before||!scratch)abort();
    memcpy(before,s,sizeof(*before));memset(scratch,0x5a,sizeof(*scratch));
    br_ctl_route exit={.kind=BR_CTL_EXIT};
    for(int api=0;api<10;api++){
        if(f->probe_only>=0&&f->probe_only!=api)continue;
        int rc=-2;
        switch(api){
        case 0:rc=br_ctl_begin(s,s->run+1,s->epoch,UINT64_MAX,s->caps,"demo","fixture",s->config);break;
        case 1:rc=br_ctl_state(s,s->run,s->epoch,UINT64_MAX,"{}",2,scratch);break;
        case 2:rc=br_ctl_barge(s,s->run,s->last_cycle+1,UINT64_MAX);break;
        case 3:rc=br_ctl_window(s,s->run,s->cycle,UINT64_MAX,&exit,scratch);break;
        case 4:rc=br_ctl_work(s,s->run,s->cycle,s->job,UINT64_MAX,BR_CTL_READY,0,NULL,0,scratch);break;
        case 5:rc=br_ctl_resumed(s,s->run,s->cycle,s->epoch,UINT64_MAX);break;
        case 6:rc=br_ctl_official(s,s->run,UINT64_MAX,1);break;
        case 7:rc=br_ctl_disconnect(s,s->run,s->epoch,UINT64_MAX);break;
        case 8:rc=br_ctl_poll(s,s->run,UINT64_MAX,scratch);break;
        case 9:rc=br_ctl_clear(s);break;
        }
        if(rc!=(api==9?0:-1))f->probe_failures++;
        if(memcmp(before,s,sizeof(*before)))f->probe_failures++;
        const unsigned char *p=(const void *)scratch;
        for(size_t i=0;i<sizeof(*scratch);i++)if(p[i]!=0x5a){f->probe_failures++;break;}
    }
    free(scratch);free(before);f->probing=0;
}
static int quiesce(void *p,uint64_t t){(void)t;fixture *f=p;probe(f,0);f->counts[0]++;return f->opts[0];}
static int quiet(void *p,uint64_t t){(void)t;probe(p,1);return ((fixture *)p)->opts[1];}
static int win_open(void *p,uint64_t t,const char *script,unsigned start,unsigned max){
    (void)t;fixture *f=p;probe(f,2);f->counts[1]++;f->start_ms=start;f->max_ms=max;
    if(strcmp(script,"fixture"))return -1;
    return f->opts[2];
}
static void win_close(void *p,uint64_t t){(void)t;probe(p,3);((fixture *)p)->counts[2]++;}
static int win_reaped(void *p,uint64_t t){(void)t;probe(p,4);return ((fixture *)p)->opts[3];}
static int start(void *p,uint64_t t,uint64_t job,const br_ctl_route *route,br_text end,uint64_t now,uint64_t remaining){
    (void)t;(void)job;(void)now;fixture *f=p;probe(f,5);f->counts[3]++;f->counts[10]=route->kind;f->remaining=remaining;
    memset(f->request,0,sizeof(f->request));
    if(route->kind==BR_CTL_END)memcpy(f->request,end.data,end.length);
    else if(route->length)memcpy(f->request,route->open,route->length);
    return f->opts[4];
}
static void cancel(void *p,uint64_t t,uint64_t j){(void)t;(void)j;probe(p,6);((fixture *)p)->counts[4]++;}
static int work_reaped(void *p,uint64_t t,uint64_t j){
    (void)t;(void)j;fixture *f=p;probe(f,7);
    if(f->opts[9]==2)br_caps_forget(&f->caps);
    return f->opts[5];
}
static int check(void *p,const dc_wire_header *h,const unsigned char *data,size_t n){
    (void)p;(void)data;return !n&&(h->type==BR_WIRE_CANCEL||h->type==BR_WIRE_RESUME||h->type==BR_WIRE_CLOSE||h->type==BR_WIRE_WAKE);
}
static int control(void *p,unsigned type,uint64_t epoch){
    fixture *f=p;probe(f,8);if(f->frame_count<128)f->frames[f->frame_count++]=type;
    memset(&f->packet,0,sizeof(f->packet));
    f->packet.header=(dc_wire_header){.magic=DC_WIRE_MAGIC,.version=1,.type=(uint16_t)type,.epoch=epoch};
    if(br_wire_encode(&f->packet,BR_FROM_SPEAKER,epoch,check,NULL,f->wire,sizeof(f->wire),&f->wire_length)!=BR_WIRE_OK)return -1;
    return f->opts[6];
}
static int restore(void *p,const void *data,size_t n){
    fixture *f=p;probe(f,9);f->counts[5]++;memset(f->restored,0,sizeof(f->restored));memcpy(f->restored,data,n);return f->opts[7];
}
static void teardown(void *p,uint64_t run){(void)run;probe(p,10);((fixture *)p)->counts[6]++;}
static int reaped(void *p,uint64_t run){(void)run;probe(p,11);return ((fixture *)p)->opts[8];}
static void notice(void *p,enum br_ctl_match m){fixture *f=p;probe(f,12);f->counts[7]++;f->counts[8]=m;}
size_t fixture_size(void){return sizeof(fixture);}
size_t fixture_ctl_size(void){return sizeof(br_ctl);}
int fixture_init(fixture *f){
    memset(f,0,sizeof(*f));f->probe_only=-1;for(unsigned i=0;i<10;i++)f->opts[i]=1;
    return br_ctl_init(&f->ctl,(br_ctl_io){f,quiesce,quiet,win_open,win_close,win_reaped,start,cancel,work_reaped,
                                         control,restore,teardown,reaped,notice});
}
int fixture_caps(fixture *f,uint64_t epoch,const void *data,size_t n){br_caps_begin(&f->caps,epoch);return br_caps_accept(&f->caps,epoch,32,data,n);}
int fixture_begin(fixture *f,uint64_t run,uint64_t epoch,uint64_t now,const char *app,int declared,int end,unsigned start_ms,unsigned max_ms){
    return br_ctl_begin(&f->ctl,run,epoch,now,&f->caps,app,"fixture",(br_ctl_config){declared,end,start_ms,max_ms});
}
int fixture_state(fixture *f,uint64_t run,uint64_t epoch,uint64_t now,const void *data,size_t n){return br_ctl_state(&f->ctl,run,epoch,now,data,n,&f->scratch);}
int fixture_barge(fixture *f,uint64_t run,uint64_t cycle,uint64_t now){return br_ctl_barge(&f->ctl,run,cycle,now);}
int fixture_window(fixture *f,uint64_t run,uint64_t cycle,uint64_t now,int kind,const void *data,size_t n){
    static const br_flow_step steps[]={{.id="one",.action="demo.search"}};
    static const br_flow_definition def={steps,1,NULL};
    br_ctl_route route={.kind=(enum br_ctl_match)kind,.open=data,.length=n,.flow=kind==BR_CTL_FLOW?&def:NULL};
    return br_ctl_window(&f->ctl,run,cycle,now,&route,&f->scratch);
}
int fixture_work(fixture *f,uint64_t run,uint64_t cycle,uint64_t job,uint64_t now,int proof,int ended,const void *data,size_t n){
    return br_ctl_work(&f->ctl,run,cycle,job,now,(enum br_ctl_proof)proof,ended,data,n,&f->scratch);
}
int fixture_resumed(fixture *f,uint64_t run,uint64_t cycle,uint64_t epoch,uint64_t now){return br_ctl_resumed(&f->ctl,run,cycle,epoch,now);}
int fixture_official(fixture *f,uint64_t run,uint64_t now,int enabled){return br_ctl_official(&f->ctl,run,now,enabled);}
int fixture_disconnect(fixture *f,uint64_t run,uint64_t epoch,uint64_t now){return br_ctl_disconnect(&f->ctl,run,epoch,now);}
int fixture_poll(fixture *f,uint64_t run,uint64_t now){return br_ctl_poll(&f->ctl,run,now,&f->scratch);}
void fixture_forget(fixture *f){br_caps_forget(&f->caps);}
void fixture_option(fixture *f,unsigned i,int value){
    if(i<10)f->opts[i]=value;
    if(i==20)f->probe_mask=(unsigned)value;
    if(i==21)f->probe_only=value;
    if(i==22)f->loss_mask=(unsigned)value;
    if(i==23)f->loss_mode=value;
}
int fixture_clear(fixture *f){return br_ctl_clear(&f->ctl);}
int fixture_count(fixture *f,unsigned i){return i<16?f->counts[i]:-1;}
int fixture_get(fixture *f,unsigned i){
    switch(i){case 0:return f->ctl.phase;case 1:return (int)f->ctl.job;case 2:return f->frame_count;
    case 3:return (int)f->start_ms;case 4:return (int)f->max_ms;case 5:return (int)f->remaining;case 6:return (int)f->probe_seen;
    case 7:return (int)f->probe_calls;case 8:return (int)f->probe_failures;case 9:return f->ctl.busy;
    case 10:return f->ctl.work_owned;case 11:return f->ctl.window_owned;
    case 12:return (int)f->loss_seen;case 13:return (int)f->caps.connection;default:return -1;}
}
int fixture_frame(fixture *f,unsigned i){return i<f->frame_count?(int)f->frames[i]:-1;}
const char *fixture_error(fixture *f){return f->ctl.error;}
const char *fixture_restored(fixture *f){return (const char *)f->restored;}
const char *fixture_request(fixture *f){return (const char *)f->request;}
int fixture_clean(fixture *f){
    const unsigned char *p=(void *)&f->scratch;for(size_t i=0;i<sizeof(f->scratch);i++)if(p[i])return 0;return 1;
}
int fixture_erased(fixture *f){
    for(size_t i=0;i<sizeof(f->ctl.state);i++)if(f->ctl.state[i]||f->ctl.s0[i]||f->ctl.request[i])return 0;
    return 1;
}
#ifdef CTL_SANITIZE_MAIN
#include <stdlib.h>
static int loss_case(fixture *f,const char *caps,const char *request,unsigned point,int mode,int proof,unsigned stage){
    fixture_init(f);
    if(fixture_caps(f,7,caps,strlen(caps))!=1||fixture_begin(f,1,7,100,"demo",1,0,5000,10000)!=1)return 0;
    if(point!=0&&!(point==8&&stage==0)){
        if(fixture_barge(f,1,1,100)!=BR_CTL_QUIET)return 0;
        if(point!=1&&point!=2&&fixture_poll(f,1,100)!=BR_CTL_WINDOW)return 0;
    }
    if(point==6||point==7){
        if(fixture_window(f,1,1,101,BR_CTL_OP,request,strlen(request))!=BR_CTL_RELEASE||
           fixture_poll(f,1,101)!=BR_CTL_WORK)return 0;
        if(point==7&&fixture_work(f,1,1,1,102,BR_CTL_READY,0,NULL,0)!=BR_CTL_WORK_DRAIN)return 0;
    }
    if(point==9||(point==8&&stage!=0&&stage!=3)){
        if(fixture_window(f,1,1,101,point==8&&stage==2?BR_CTL_EXIT:BR_CTL_TIMEOUT,NULL,0)!=BR_CTL_RELEASE)return 0;
        if(point==9&&fixture_poll(f,1,101)!=BR_CTL_RESUMING)return 0;
    }
    f->opts[8]=0;f->probe_mask=8191;f->loss_mask=1u<<point;f->loss_mode=mode;
    switch(point){
    case 0:f->opts[0]=proof;(void)fixture_barge(f,1,1,100);break;
    case 1:case 2:f->opts[point==1?1:2]=proof;(void)fixture_poll(f,1,100);break;
    case 3:case 4:case 5:case 12:
        if(point==4)f->opts[3]=proof;
        if(point==5)f->opts[4]=proof;
        (void)fixture_window(f,1,1,101,point==12?BR_CTL_MISS:BR_CTL_OP,
            point==12?NULL:request,point==12?0:strlen(request));
        if(point!=3)(void)fixture_poll(f,1,101);
        break;
    case 6:(void)fixture_work(f,1,1,1,5101,BR_CTL_READY,0,NULL,0);break;
    case 7:f->opts[5]=proof;(void)fixture_poll(f,1,102);break;
    case 8:
        f->opts[6]=proof;
        if(stage==0)(void)fixture_barge(f,1,1,101);
        else if(stage==3)(void)fixture_official(f,1,102,1);
        else (void)fixture_poll(f,1,102);
        break;
    case 9:f->opts[7]=proof;(void)fixture_resumed(f,1,1,7,102);break;
    default:return 0;
    }
    unsigned frames=point==0?0:(point==9||(point==8&&stage!=0))?2:1;
    int window=point==2||point==3||point==4||(point==8&&stage==3);
    int work=(point==5&&proof!=0)||point==6||point==7;
    if(point==5&&proof!=0&&proof!=1){
        if(f->ctl.phase!=BR_CTL_WORK_DRAIN||!f->ctl.work_owned||f->frame_count!=frames)return 0;
        f->opts[5]=0;
        if(fixture_poll(f,1,103)!=BR_CTL_DRAINING)return 0;
    }
    if(f->ctl.phase!=BR_CTL_DRAINING||f->ctl.window_owned!=window||f->ctl.work_owned!=work||
       f->probe_failures||f->ctl.busy||f->loss_seen!=(1u<<point)||f->frame_count!=frames||
       !f->ctl.error||strcmp(f->ctl.error,"bridge_unreachable")||f->counts[6]!=1||
       f->counts[5]!=(point==9)||f->counts[3]!=(point==5||point==6||point==7))return 0;
    if(frames&&f->frames[0]!=BR_WIRE_CANCEL)return 0;
    if(frames==2&&f->frames[1]!=(point==9||stage==1?BR_WIRE_RESUME:stage==2?BR_WIRE_CLOSE:BR_WIRE_WAKE))return 0;
    f->opts[3]=f->opts[5]=0;
    if(fixture_poll(f,1,20000)!=BR_CTL_DRAINING||f->frame_count!=frames)return 0;
    f->opts[3]=f->opts[5]=f->opts[8]=1;
    return fixture_poll(f,1,20001)==BR_CTL_CLOSED&&fixture_erased(f)&&f->frame_count==frames&&
        !f->probe_failures&&!f->ctl.busy&&f->counts[6]==1;
}
int main(void){
    fixture *f=calloc(1,sizeof(*f));if(!f)return 2;
    const char *caps="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\",\"session\":{\"cancel\":\"pause_hold\"},\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"output\",\"ring\":\"none\"},\"ops\":[{\"name\":\"search\",\"params\":{},\"timeout_ms\":5000}]}]}";
    const char *request="{\"action\":\"demo.search\",\"script_id\":\"fixture\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"wake_source\":\"local\",\"params\":{}}";
    size_t n=strlen(request);unsigned char *buf=malloc(n);if(!buf)return 3;
    for(size_t i=0;i<=n;i++)for(unsigned variant=0;variant<2;variant++){
        fixture_init(f);if(fixture_caps(f,7,caps,strlen(caps))!=1||fixture_begin(f,1,7,100,"demo",1,0,5000,10000)!=1)return 4;
        fixture_barge(f,1,1,100);fixture_poll(f,1,100);memcpy(buf,request,n);
        if(i<n&&variant)buf[i]^=0xff;
        (void)fixture_window(f,1,1,101,BR_CTL_OP,buf,variant?n:i);
        (void)fixture_poll(f,1,101);(void)fixture_official(f,1,102,1);(void)fixture_poll(f,1,102);
        if(f->ctl.phase!=BR_CTL_CLOSED||!fixture_clean(f)||!fixture_erased(f))return 5;
    }
    unsigned seen=0;
    for(unsigned point=0;point<13;point++)for(unsigned outcome=0;outcome<6;outcome++){
        fixture_init(f);f->probe_mask=1u<<point;
        if(fixture_caps(f,7,caps,strlen(caps))!=1||fixture_begin(f,1,7,100,"demo",1,0,5000,10000)!=1)return 10;
        if(fixture_barge(f,1,1,100)!=BR_CTL_QUIET||fixture_poll(f,1,100)!=BR_CTL_WINDOW)return 11;
        if(outcome==1){fixture_window(f,1,1,101,BR_CTL_EXIT,NULL,0);fixture_poll(f,1,101);}
        else if(outcome==4){
            fixture_window(f,1,1,101,BR_CTL_MISS,NULL,0);fixture_poll(f,1,101);
            fixture_resumed(f,1,1,7,102);fixture_disconnect(f,1,7,103);fixture_poll(f,1,103);
        }else{
            fixture_window(f,1,1,101,BR_CTL_OP,request,n);fixture_poll(f,1,101);
            if(outcome==3){fixture_official(f,1,102,1);fixture_poll(f,1,102);}
            else if(outcome==5){
                fixture_work(f,1,1,1,102,BR_CTL_READY,0,NULL,0);f->opts[9]=2;
                if(fixture_poll(f,1,102)!=BR_CTL_DRAINING||!f->ctl.work_owned)return 14;
                fixture_poll(f,1,103);
            }
            else{
                uint64_t now=outcome==2?5101:102;
                if(!outcome)fixture_work(f,1,1,1,now,BR_CTL_READY,0,NULL,0);
                fixture_poll(f,1,now);fixture_resumed(f,1,1,7,now+1);
                fixture_disconnect(f,1,7,now+2);fixture_poll(f,1,now+2);
            }
        }
        seen|=f->probe_seen;
        if(f->probe_failures||f->ctl.busy||f->ctl.phase!=BR_CTL_CLOSED||!fixture_erased(f))return 12;
    }
    if(seen!=8191)return 13;
    const unsigned points[]={0,1,2,3,4,5,6,7,8,9,12};
    const int proofs[]={0,-1,1,2};unsigned loss_cases=0;
    for(unsigned i=0;i<sizeof(points)/sizeof(*points);i++)for(int mode=0;mode<4;mode++)
        for(unsigned proof=0;proof<4;proof++)for(unsigned stage=0;stage<(points[i]==8?4u:1u);stage++){
            if(!loss_case(f,caps,request,points[i],mode,proofs[proof],stage)){
                fprintf(stderr,"CTL loss failed: point=%u mode=%d proof=%d stage=%u\n",points[i],mode,proofs[proof],stage);return 15;
            }
            loss_cases++;
        }
    printf("ctl authority cases: %u\n",loss_cases);
    free(buf);free(f);puts("ctl sanitize: pass");return 0;
}
#endif
