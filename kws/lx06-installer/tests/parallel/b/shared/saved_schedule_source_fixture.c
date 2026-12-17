/* Real saved file/lock -> original A typed config -> original B runner/K6.
 * Only clock, resource ownership and remote response are synthetic. */
#define main original_t268_main
#include "t268_schedule_fixture.c"
#undef main
#include <sys/file.h>
#include <sys/stat.h>

static consumer *active;
static struct eo_saved_source source;
static const char *base;
static unsigned digest_calls;
static int tamper;
static void path(char out[2048],const char *name){assert(snprintf(out,2048,"%s/%s",base,name)>0);}
static void change(const char *name,int replace){
    char full[2048],other[2048];path(full,name);
    if(replace){assert(snprintf(other,sizeof other,"%s.new",full)>0);int f=open(other,O_WRONLY|O_CREAT|O_EXCL,0600);
        assert(f>=0&&write(f,"{}\n",3)==3&&!close(f)&&!rename(other,full));}
    else {int f=open(full,O_WRONLY|O_APPEND);assert(f>=0&&write(f," ",1)==1&&!close(f));}
}
static int digest(const void *bytes,size_t n,char out[65]){
    sha(out,bytes,n);out[64]=0;
    if(tamper&&++digest_calls==3){assert(eo_revoke(active->owner)==-1);change("scripts/fixture.sh",0);}
    return 1;
}
static int load_source(int family,uint64_t revision){
    const char *entries[]={"scripts","settings","carrier"};
    const char *names[]={"fixture.sh","fixture.json","definition.json"};
    int parent=open(base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    int dirs[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    int rc=family==2?eo_saved_schedule_load(&source,active->owner,dirs,parents,entries,names,revision,digest,nfc,NULL):
        eo_saved_load(&source,active->owner,dirs,parents,entries,names,revision,digest,nfc,NULL);
    for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);return rc;
}
static int configure(void){
    consumer *c=active;c->source=c->owner->origin;
    c->f.acquire=c->f.send=c->f.reaped=c->f.sync_allowed=1;
    uint64_t seeds[32];for(unsigned i=0;i<32;i++)seeds[i]=123+i;
    assert(br_object_schedule_copy(&c->object,c->owner,&c->source,seeds)==1);
    char name[2048];path(name,"state");int dir=open(name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dir>=0);
    saved *s=c->f.scripts;
    assert(!br_store_open_schedule(&s->store,dir));
    assert(br_schedule_init(&s->s,(br_schedule_io){s,read_state,write_state},"first",c->object.revision,
        c->object.tasks,c->object.count,s->records,32,&c->f.workspace)==1);
    assert(!br_store_open(&c->f.inbox_store,dir));
    assert(!br_inbox_open_sync(&c->f.inbox,&c->f.inbox_store,associate,sync_source,c));
    br_schedule *registry[]={&s->s};assert(br_schedule_runner_init(&c->f.runner,io(&c->f),&c->f.op,registry,1)==1);
    const char *caps="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
        "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},"
        "\"ops\":[{\"name\":\"search\",\"params\":{\"query\":{\"type\":\"string\"}},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}";
    assert(fixture_caps(&c->f,7,100,caps,strlen(caps))==1);
    assert(br_schedule_reconciled(&s->s)==1);return dir;
}
static void finish(consumer *c,const struct eo_clock *clock){
    br_schedule_runner *r=&c->f.runner;br_schedule *s=&c->f.scripts[0].s;
    assert(receive(c,6,"{\"state\":\"started\",\"task_id\":\"synthetic\",\"command_id\":\"01939000-0000-7000-8000-000000000001\"}",101)==BR_RUN_WAIT);
    assert(receive(c,32,"{\"kind\":\"result\",\"text\":\"synthetic completion\"}",102)==BR_RUN_RECEIPT);
    assert(release(c)==-1);
    assert(br_schedule_runner_sync_policy(r,1,&c->f.inbox,clock->wall_ms+3,1,BR_SPEECH_SCHEDULED)==BR_ACCEPTED_SILENT);
    assert(s->records[0].phase==BR_SCHED_TERMINAL&&c->f.inbox.count==1);
    assert(release(c)==-1);assert(br_schedule_runner_tick(r,1,104,0)==BR_RUN_IDLE);
    assert(release(c)==1&&!c->object.held);
}
int main(int argc,char **argv){
    assert(argc==3);base=argv[1];int mode=atoi(argv[2]);
    active=calloc(1,sizeof(*active));assert(active);active->owner=eo_new();assert(active->owner);
    int blocker=-1,dir=-1;
    if(mode==11){char name[2048];path(name,"settings/.lock");blocker=open(name,O_RDWR);assert(blocker>=0&&!flock(blocker,LOCK_EX|LOCK_NB));}
    if(mode==14){
        const char *old="{\"version\":1,\"items\":[]}";struct eo_origin origin={.revision=1};
        sha(origin.script,"old",3);sha(origin.settings,"{}",2);sha(origin.flow,old,strlen(old));
        assert(!eo_load(active->owner,old,strlen(old),2,&origin,nfc,NULL));tamper=1;
        assert(load_source(2,2)==-1&&!source.active&&eo_same(&active->owner->origin,&origin));
        assert(active->owner->view&&active->owner->last==1&&!active->owner->busy);goto done;
    }
    if(mode==15){
        assert(!load_source(1,1)&&source.family==1&&!active->owner->schedule_source);
        assert(eo_saved_current(&source,&active->owner->origin)==1);
        char output[64];assert(eo_inputs_describe(&source,output,sizeof output)==1&&!strcmp(output,"[]"));
        assert(!eo_saved_close(&source)&&active->owner->view);goto done;
    }
    if(mode==19){assert(load_source(1,1)==-1&&!source.active&&!active->owner->view);goto done;}
    int loaded=load_source(2,1);
    if(mode==6||mode==11||mode==12){assert(loaded==-1&&!source.active&&!active->owner->view);goto done;}
    assert(!loaded&&source.family==2&&active->owner->schedule_source==&source);
    assert(eo_saved_current(&source,&active->owner->origin)==1);
    dir=configure();consumer *c=active;br_schedule_runner *r=&c->f.runner;
    struct eo_clock clock={1,1,INT64_C(1794362400000),100};
    if(mode==7){assert(poll(c,&clock)==0&&!r->candidate&&!c->f.sends);goto done;}
    assert(poll(c,&clock)==1);
    if(mode>=1&&mode<=5){
        if(mode==1)change("scripts/fixture.sh",0);
        if(mode==2)change("settings/fixture.json",1);
        if(mode==3)change("carrier/definition.json",1);
        if(mode==4)change("settings/.lock",1);
        if(mode==5){char old[2048],next[2048];path(old,"scripts");path(next,"former-scripts");assert(!rename(old,next)&&!mkdir(old,0700));}
        assert(eo_saved_current(&source,&c->source)==0);
        assert(eo_hold(c->owner,&c->source)==-1);assert(start(c,&clock)==-1&&!r->candidate);
        assert(!c->f.acquires&&!c->f.sends&&!c->object.held);goto done;
    }
    if(mode==10){
        assert(!eo_saved_close(&source)&&!c->owner->view);
        assert(start(c,&clock)==-1&&!r->candidate&&!c->f.acquires&&!c->f.sends);goto done;
    }
    if(mode==16){br_caps_forget(&c->f.discovery.caps);assert(start(c,&clock)==BR_OBJECT_UNVERIFIED);assert(!c->f.acquires&&!c->f.sends);goto done;}
    if(mode==17||mode==18){if(mode==17)clock.trusted=0;else clock.idle=0;assert(start(c,&clock)==-1);assert(!c->f.acquires&&!c->f.sends);goto done;}
    assert(eo_revoke(c->owner)==-1);eo_free(c->owner);assert(c->owner->view);
    assert(start(c,&clock)==BR_RUN_WAIT&&c->f.sends==1&&c->object.held);
    assert(strstr((const char *)c->f.sent+48,"\"wake_source\":\"scheduled\""));
    assert(eo_saved_close(&source)==-1&&eo_revoke(c->owner)==-1);
    if(mode==8){
        assert(br_schedule_runner_tick(r,1,5100,0)==BR_RUN_UNKNOWN);
        assert(release(c)==-1&&eo_saved_close(&source)==-1&&source.active&&c->owner->in_flight);
        /* An unresolved original owner remains reachable until process exit;
         * never fabricate a receipt merely to free it for a test. */
        puts("{\"sends\":1,\"held\":1,\"unknown\":true,\"released\":false}");return 0;
    }
    if(mode==9){change("carrier/definition.json",1);assert(!eo_saved_current(&source,&c->source));}
    finish(c,&clock);
done:
    printf("{\"mode\":%d,\"sends\":%d,\"acquires\":%d,\"held\":%d,\"k6_rows\":%u}\n",
        mode,active->f.sends,active->f.acquires,active->object.held,active->f.inbox.count);
    if(source.active){assert(!eo_saved_close(&source));assert(!active->owner->view);}
    if(dir>=0){br_store_close(&active->f.scripts[0].store);br_store_close(&active->f.inbox_store);close(dir);}
    if(blocker>=0)close(blocker);
    eo_free(active->owner);free(active);active=NULL;return 0;
}
