/* LX06_TEST_FIXTURE_ONLY: fixed A parser -> original schedule/store/run/K6. */
#include "schedule_run_fixture.c"
#include "../../../../runtime/dialogue-core/bridge/object_schedule.h"
#include <assert.h>
#include <fcntl.h>
#include <openssl/sha.h>
#include <stdio.h>
#include <unistd.h>
typedef struct {
    fixture f;br_object_schedule object;struct eo_owner *owner;struct eo_origin source;
    br_schedule_candidate candidate;br_result identity;char open[8193];
} consumer;
static void sha(char out[65],const char *data,size_t length){
    unsigned char d[32];static const char hex[]="0123456789abcdef";
    assert(SHA256((const unsigned char *)data,length,d));
    for(unsigned i=0;i<32;i++){out[i*2]=hex[d[i]>>4];out[i*2+1]=hex[d[i]&15];}
}
static int nfc(void *p,const char *s){(void)p;(void)s;return 1;}
static int sync_source(void *p,const br_result *id){
    consumer *c=p;br_schedule *s=&c->f.scripts[0].s;
    if(!c->f.sync_allowed||id->origin!=1||strcmp(id->local.script,s->script)||
       strcmp(id->local.revision,s->revision))return 0;
    for(size_t i=0;i<s->count;i++){
        const br_schedule_record *r=s->records+i;
        if(!strcmp(id->local.task,s->tasks[i].id)&&id->local.serial==r->serial&&id->epoch==r->epoch&&
           !strcmp(id->command_id,r->command))return 1;
    }
    return 0;
}
static void setup(consumer *c,const char *raw,size_t n,int directory){
    c->f.acquire=c->f.send=c->f.reaped=c->f.sync_allowed=1;
    c->owner=eo_new();assert(c->owner);c->source.revision=1;
    sha(c->source.script,"synthetic retained script",25);sha(c->source.settings,"{}",2);sha(c->source.flow,raw,n);
    assert(!eo_load(c->owner,raw,n,2,&c->source,nfc,NULL));
    uint64_t seeds[32];for(unsigned i=0;i<32;i++)seeds[i]=123+i;
    assert(br_object_schedule_copy(&c->object,c->owner,&c->source,seeds)==1);
    saved *s=c->f.scripts;
    assert(!br_store_open_schedule(&s->store,directory));
    assert(br_schedule_init(&s->s,(br_schedule_io){s,read_state,write_state},"first",c->object.revision,
        c->object.tasks,c->object.count,s->records,32,&c->f.workspace)==1);
    assert(!br_store_open(&c->f.inbox_store,directory));
    assert(!br_inbox_open_sync(&c->f.inbox,&c->f.inbox_store,associate,sync_source,c));
    br_schedule *registry[]={&s->s};
    assert(br_schedule_runner_init(&c->f.runner,io(&c->f),&c->f.op,registry,1)==1);
}
static int poll(consumer *c,const struct eo_clock *clock){
    return br_object_schedule_poll(&c->object,c->owner,&c->f.runner,clock,&c->candidate);
}
static int start(consumer *c,const struct eo_clock *clock){
    return br_object_schedule_start(&c->object,c->owner,&c->f.runner,clock,1,7,
        "01939000-0000-7000-8000-000000000001",c->open,sizeof(c->open));
}
static int release(consumer *c){return br_object_schedule_release(&c->object,c->owner,&c->f.runner,&c->f.inbox,&c->identity);}
static int receive(consumer *c,unsigned kind,const char *body,uint64_t now){
    unsigned char wire[8192+48]={0};size_t n=strlen(body);
    wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;wire[6]=(unsigned char)kind;
    wire[8]=(unsigned char)n;wire[9]=(unsigned char)(n>>8);wire[16]=7;memcpy(wire+48,body,n);
    return br_schedule_runner_receive(&c->f.runner,1,7,now,wire,n+48);
}
int main(int argc,char **argv){
    assert(argc==4);unsigned mode=(unsigned)atoi(argv[3]);
    FILE *file=fopen(argv[1],"rb");assert(file);char raw[65537];
    size_t n=fread(raw,1,sizeof(raw),file);assert(!ferror(file)&&!fclose(file)&&n<sizeof(raw));
    int dir=open(argv[2],O_RDONLY|O_DIRECTORY);assert(dir>=0);
    consumer *c=calloc(1,sizeof(*c));assert(c);setup(c,raw,n,dir);
    br_schedule_runner *r=&c->f.runner;br_schedule *s=&c->f.scripts[0].s;
    struct eo_clock clock={1,1,INT64_C(1794362400000),100};
    const char *caps="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
        "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},"
        "\"ops\":[{\"name\":\"search\",\"params\":{\"query\":{\"type\":\"string\"}},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}";
    assert(fixture_caps(&c->f,7,100,caps,strlen(caps))==1);
    assert(br_schedule_reconciled(s)==1);
    int initial=poll(c,&clock);assert(initial==1||(mode==8&&initial==0));
    if(mode==1||mode==2){
        if(mode==1)clock.trusted=0;else clock.idle=0;
        assert(poll(c,&clock)<0);assert(!r->candidate);assert(start(c,&clock)==-1);
        assert(!c->f.sends&&!c->f.acquires);goto done;
    }
    if(mode==3){
        struct eo_origin next=c->source;next.revision++;
        assert(!eo_load(c->owner,raw,n,2,&next,nfc,NULL));
        assert(poll(c,&clock)<0&&!r->candidate);assert(!c->f.sends);goto done;
    }
    if(mode==4){
        assert(start(c,&clock)==BR_OBJECT_UNVERIFIED);
        assert(!c->f.sends&&!c->f.acquires&&!c->object.held);goto done;
    }
    if(mode==5){
        c->f.acquire=0;assert(start(c,&clock)==BR_RUN_IDLE);
        assert(!c->f.sends&&!c->object.held&&s->records[0].serial==0);goto done;
    }
    if(mode==6){
        c->f.scripts[0].fail=1;assert(start(c,&clock)==BR_RUN_BLOCKED);
        assert(!c->f.sends&&c->object.held);assert(release(c)==-1);goto done;
    }
    if(mode==7){
        clock.mono_ms=99;assert(poll(c,&clock)==-1);
        assert(r->status==BR_RUN_BLOCKED&&!c->f.sends);goto done;
    }
    if(mode==8){
        uint64_t seed=s->records[0].seed;int64_t due=s->records[0].due;
        br_store_close(&c->f.scripts[0].store);assert(!br_store_open_schedule(&c->f.scripts[0].store,dir));
        assert(br_schedule_init(s,(br_schedule_io){c->f.scripts,read_state,write_state},"first",c->object.revision,
            c->object.tasks,c->object.count,c->f.scripts[0].records,32,&c->f.workspace)==1);
        assert(s->records[0].seed==seed&&s->records[0].due==due&&!c->f.sends);goto done;
    }
    if(mode==9){
        /* Composite identity changes even when only retained settings change. */
        br_object_schedule *other=calloc(1,sizeof(*other));assert(other);
        struct eo_origin next=c->source;next.revision++;next.settings[0]=next.settings[0]=='a'?'b':'a';
        assert(!eo_load(c->owner,raw,n,2,&next,nfc,NULL));uint64_t seeds[32];for(unsigned i=0;i<32;i++)seeds[i]=123+i;
        assert(br_object_schedule_copy(other,c->owner,&next,seeds)==1);
        assert(strcmp(other->revision,c->object.revision));free(other);assert(poll(c,&clock)<0);goto done;
    }
    if(mode==10){
        assert(c->object.count==32);assert(s->count==32);assert(r->count==1);assert(!c->f.sends);goto done;
    }
    if(mode==11){
        assert(c->object.tasks[0].calendar.kind==BR_CAL_EVERY_N);
        assert(c->object.tasks[1].calendar.kind==BR_CAL_WEEKLY);
        assert(c->object.tasks[2].calendar.kind==BR_CAL_MONTHLY);assert(!c->f.sends);goto done;
    }
    if(mode==15){
        br_caps_forget(&c->f.discovery.caps);
        assert(start(c,&clock)==BR_OBJECT_UNVERIFIED&&!c->f.sends&&!c->f.acquires&&!c->object.held);goto done;
    }
    if(mode==16){
        const char *oneway="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
            "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},"
            "\"ops\":[{\"name\":\"search\",\"oneway\":true,\"params\":{\"query\":{\"type\":\"string\"}},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}";
        assert(fixture_caps(&c->f,8,100,oneway,strlen(oneway))==1);
        assert(br_object_schedule_start(&c->object,c->owner,r,&clock,1,8,
            "01939000-0000-7000-8000-000000000001",c->open,sizeof(c->open))==BR_OBJECT_UNVERIFIED);
        assert(!c->f.sends&&!c->f.acquires&&!c->object.held);goto done;
    }
    assert(start(c,&clock)==BR_RUN_WAIT);assert(c->f.sends==1&&c->object.held);
    for(unsigned i=0;i<sizeof(c->open);i++)assert(!c->open[i]);
    assert(s->records[0].phase==BR_SCHED_INTENT&&s->records[0].serial==c->object.serial);
    assert(eo_revoke(c->owner)==-1);struct eo_origin next=c->source;next.revision++;
    assert(eo_load(c->owner,raw,n,2,&next,nfc,NULL)==-1);
    if(mode==12){
        /* Simulated process restart: reopen ORIGINAL state, no send/replay. */
        uint64_t serial=s->records[0].serial;char command[37];memcpy(command,s->records[0].command,37);
        br_store_close(&c->f.scripts[0].store);assert(!br_store_open_schedule(&c->f.scripts[0].store,dir));
        assert(br_schedule_init(s,(br_schedule_io){c->f.scripts,read_state,write_state},"first",c->object.revision,
            c->object.tasks,c->object.count,c->f.scripts[0].records,32,&c->f.workspace)==1);
        assert(s->records[0].phase==BR_SCHED_UNKNOWN&&s->records[0].serial==serial&&!strcmp(command,s->records[0].command));
        br_schedule *registry[]={s};assert(br_schedule_runner_init(r,io(&c->f),&c->f.op,registry,1)==1);
        assert(br_schedule_reconciled(s)==1);
        assert(br_schedule_runner_recover(r,2,0,0,200)==BR_RUN_UNKNOWN);
        assert(r->serial==serial&&!strcmp(r->command,command));
        assert(release(c)==-1&&c->object.held&&c->f.sends==1);goto done;
    }
    if(mode==13){
        assert(br_schedule_runner_tick(r,1,5100,0)==BR_RUN_UNKNOWN);
        assert(release(c)==-1&&c->object.held&&c->f.sends==1);goto done;
    }
    const char *ack="{\"state\":\"started\",\"task_id\":\"synthetic\",\"command_id\":\"01939000-0000-7000-8000-000000000001\"}";
    assert(receive(c,6,ack,101)==BR_RUN_WAIT);assert(release(c)==-1);
    assert(receive(c,32,"{\"kind\":\"result\",\"text\":\"synthetic completion\"}",102)==BR_RUN_RECEIPT);
    assert(c->f.inbox.count==0&&s->records[0].phase!=BR_SCHED_TERMINAL);
    int received=br_schedule_runner_sync_policy(r,1,&c->f.inbox,clock.wall_ms+3,1,BR_SPEECH_SCHEDULED);
    assert(received==(c->object.tasks[0].audible?BR_ACCEPTED:BR_ACCEPTED_SILENT));
    assert(c->f.inbox.count==1&&s->records[0].phase==BR_SCHED_TERMINAL);
    assert(c->f.inbox.rows[0].audible==c->object.tasks[0].audible);
    assert(c->f.inbox.rows[0].speech_policy==BR_SPEECH_SCHEDULED);
    assert(release(c)==-1);assert(br_schedule_runner_tick(r,1,104,0)==BR_RUN_IDLE);
    if(mode==14){c->f.sync_allowed=0;assert(release(c)==-1);c->f.sync_allowed=1;}
    assert(release(c)==1&&!c->object.held);assert(!eo_load(c->owner,raw,n,2,&next,nfc,NULL));
done:
    printf("{\"mode\":%u,\"sends\":%d,\"held\":%d,\"phase\":%u,\"k6_rows\":%u,\"tasks\":%zu,\"runner_count\":%zu}\n",
        mode,c->f.sends,c->object.held,(unsigned)s->records[0].phase,c->f.inbox.count,c->object.count,r->count);
    br_store_close(&c->f.scripts[0].store);br_store_close(&c->f.inbox_store);close(dir);
    /* Unresolved holds intentionally live to process exit, just as the actual
     * A lifecycle forbids freeing a borrowed UNKNOWN definition. */
    eo_free(c->owner);free(c);return 0;
}
