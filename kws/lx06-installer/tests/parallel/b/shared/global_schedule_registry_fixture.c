/* Real shared settings root -> independent retained script sources -> one
 * original global runner -> actual OPEN codec/store/K6/reap consumer. */
#define main original_t268_main
#include "t268_schedule_fixture.c"
#undef main
#include <sys/stat.h>

typedef struct {
    fixture f;br_object_schedule objects[2];struct eo_owner *owners[2];
    struct eo_saved_source sources[2];br_object_schedule_registry registry;
    br_result receipt;br_schedule_candidate candidate;char open[8193];
    const char *base;int mode,dirs[2],changed;
} global_fixture;
static global_fixture *global_active;
static const char global_uuid[]="01939000-0000-7000-8000-000000000001";
static void gs_path(char out[2048],const char *relative){
    assert(snprintf(out,2048,"%s/%s",global_active->base,relative)>0);
}
static void gs_change(const char *relative,int replace){
    char full[2048],next[2056];gs_path(full,relative);
    if(replace){assert(snprintf(next,sizeof next,"%s.new",full)>0);
        int fd=open(next,O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0);
        assert(write(fd,"{}\n",3)==3&&!close(fd)&&!rename(next,full));
    }else{int fd=open(full,O_WRONLY|O_APPEND);assert(fd>=0&&write(fd," ",1)==1&&!close(fd));}
}
static int gs_digest(const void *bytes,size_t n,char out[65]){sha(out,bytes,n);out[64]=0;return 1;}
static int gs_load(unsigned index){
    global_fixture *c=global_active;
    const char *entries[]={"scripts","settings","carrier"};
    const char *names[]={index?"second.sh":"first.sh",index?"second.json":"first.json",index?"second.json":"first.json"};
    if(index&&c->mode==8)names[0]="first.sh";
    int parent=open(c->base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    int directories[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){directories[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(directories[i]>=0);}
    int rc=index?eo_saved_schedule_load_locked(&c->sources[index],c->owners[index],directories,parents,
        entries,names,1,gs_digest,nfc,NULL,&c->sources[0]):
        eo_saved_schedule_load(&c->sources[index],c->owners[index],directories,parents,entries,names,1,gs_digest,nfc,NULL);
    for(unsigned i=0;i<3;i++)close(directories[i]);close(parent);return rc;
}
static int gs_write(void *context,const void *bytes,size_t n){
    int rc=write_state(context,bytes,n);global_fixture *c=global_active;
    if(c->mode==15&&c->f.acquires&&!c->changed){c->changed=1;gs_change("scripts/first.sh",0);}
    return rc;
}
static int gs_acquire(void *context,uint64_t run){
    fixture *f=context;int rc=acquire(context,run);global_fixture *c=global_active;
    /* Preserve the original no-reentry contract; test only source replacement. */
    if(c->mode==14&&f->acquires==1)gs_change("scripts/first.sh",0);
    return rc;
}
static int gs_sync_source(void *context,const br_result *id){
    global_fixture *c=context;if(!c->f.sync_allowed||id->origin!=1)return 0;
    for(unsigned j=0;j<2;j++){
        br_schedule *s=&c->f.scripts[j].s;
        if(strcmp(id->local.script,s->script)||strcmp(id->local.revision,s->revision))continue;
        for(size_t i=0;i<s->count;i++){
            br_schedule_record *r=s->records+i;
            if(!strcmp(id->local.task,s->tasks[i].id)&&id->local.serial==r->serial&&id->epoch==r->epoch&&
               !strcmp(id->command_id,r->command))return 1;
        }
    }
    return 0;
}
static int gs_setup(global_fixture *c){
    c->f.acquire=c->f.send=c->f.reaped=c->f.sync_allowed=1;
    for(unsigned i=0;i<5;i++)c->f.scripts[i].store.directory=c->f.scripts[i].store.lock=-1;
    c->f.inbox_store.directory=c->f.inbox_store.lock=-1;
    for(unsigned j=0;j<2;j++){
        c->owners[j]=eo_new();assert(c->owners[j]&&!gs_load(j));
        uint64_t seeds[32];for(unsigned i=0;i<32;i++)seeds[i]=123+i+j*32;
        assert(br_object_schedule_copy(&c->objects[j],c->owners[j],&c->owners[j]->origin,seeds)==1);
        char dir[2048];gs_path(dir,j?"state/second":"state/first");
        c->dirs[j]=open(dir,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(c->dirs[j]>=0);
        saved *s=&c->f.scripts[j];assert(!br_store_open_schedule(&s->store,c->dirs[j]));
        assert(br_schedule_init(&s->s,(br_schedule_io){s,read_state,gs_write},j?"second":"first",c->objects[j].revision,
            c->objects[j].tasks,c->objects[j].count,s->records,32,&c->f.workspace)==1);
    }
    assert(c->sources[0].lock!=c->sources[1].lock);
    assert(c->sources[0].lock_stat.st_dev==c->sources[1].lock_stat.st_dev&&
        c->sources[0].lock_stat.st_ino==c->sources[1].lock_stat.st_ino);
    br_schedule *scripts[]={&c->f.scripts[0].s,&c->f.scripts[1].s};
    if(c->mode==7)strcpy(scripts[1]->script,scripts[0]->script);
    br_schedule_run_io callbacks=io(&c->f);callbacks.acquire=gs_acquire;
    int rc=br_schedule_runner_init(&c->f.runner,callbacks,&c->f.op,scripts,2);
    if(c->mode==7||c->mode==10){assert(rc==-1);return 0;}
    assert(rc==1);
    assert(!br_store_open(&c->f.inbox_store,c->dirs[0]));
    assert(!br_inbox_open_sync(&c->f.inbox,&c->f.inbox_store,associate,gs_sync_source,c));
    br_object_schedule_binding bindings[]={{&c->objects[0],c->owners[0],scripts[0]},
        {&c->objects[1],c->owners[1],scripts[1]}};
    if(c->mode==6)bindings[1].owner=bindings[0].owner;
    rc=br_object_schedule_registry_init(&c->registry,&c->f.runner,bindings,c->mode==5?1:2);
    if(c->mode==5||c->mode==6||c->mode==8){assert(rc==-1&&!c->registry.ready);return 0;}
    assert(rc==1);
    const char *caps="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
        "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},"
        "\"ops\":[{\"name\":\"search\",\"params\":{\"query\":{\"type\":\"string\"}},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}";
    assert(fixture_caps(&c->f,7,100,caps,strlen(caps))==1);
    for(unsigned i=0;i<2;i++)if(c->mode!=11||i)assert(br_schedule_reconciled(scripts[i])==1);
    return 1;
}
static int gs_poll(global_fixture *c,const struct eo_clock *clock){return br_object_schedule_registry_poll(&c->registry,clock,&c->candidate);}
static int gs_start(global_fixture *c,const struct eo_clock *clock){
    return br_object_schedule_registry_start(&c->registry,clock,1,7,global_uuid,c->open,sizeof(c->open));
}
static int gs_release(global_fixture *c,unsigned i){
    return br_object_schedule_registry_release(&c->registry,i,&c->f.inbox,&c->receipt);
}
static int gs_receive(global_fixture *c,unsigned kind,const char *body,uint64_t now){
    unsigned char data[8240]={0};size_t n=strlen(body);memcpy(data,"DCG1",4);data[4]=1;data[6]=(unsigned char)kind;
    data[8]=(unsigned char)n;data[9]=(unsigned char)(n>>8);data[16]=7;memcpy(data+48,body,n);
    return br_schedule_runner_receive(&c->f.runner,1,7,now,data,n+48);
}
static void gs_finish(global_fixture *c,unsigned chosen,const struct eo_clock *clock){
    br_schedule_runner *r=&c->f.runner;
    assert(gs_receive(c,6,"{\"state\":\"started\",\"task_id\":\"synthetic\",\"command_id\":\"01939000-0000-7000-8000-000000000001\"}",101)==BR_RUN_WAIT);
    assert(gs_receive(c,32,"{\"kind\":\"result\",\"text\":\"actual selected script completion\"}",102)==BR_RUN_RECEIPT);
    assert(gs_release(c,chosen)==-1);
    assert(br_schedule_runner_sync_policy(r,1,&c->f.inbox,clock->wall_ms+3,1,BR_SPEECH_SCHEDULED)==BR_ACCEPTED_SILENT);
    assert(c->f.scripts[chosen].s.records[0].phase==BR_SCHED_TERMINAL&&c->f.inbox.count==1);
    assert(gs_release(c,chosen)==-1);
    if(c->mode==18){
        c->f.reaped=0;assert(br_schedule_runner_tick(r,1,103,0)==BR_RUN_DRAINING&&gs_release(c,chosen)==-1);
        c->f.reaped=1;
    }
    assert(br_schedule_runner_tick(r,1,104,0)==BR_RUN_IDLE);
    if(c->mode==18){c->f.sync_allowed=0;assert(gs_release(c,chosen)==-1);c->f.sync_allowed=1;}
    assert(gs_release(c,chosen)==1&&!c->objects[chosen].held);
}
static void gs_report(global_fixture *c){
    printf("{\"mode\":%d,\"sends\":%d,\"acquires\":%d,\"closes\":%d,\"held\":[%d,%d],\"status\":%d,"
        "\"total\":%zu,\"selected\":%u,\"k6_rows\":%u,\"open\":%s}\n",c->mode,c->f.sends,c->f.acquires,c->f.closes,
        c->objects[0].held,c->objects[1].held,c->f.runner.status,c->objects[0].count+c->objects[1].count,
        c->candidate.script,c->f.inbox.count,c->f.sends?(char *)c->f.sent+48:"null");
}
int main(int argc,char **argv){
    assert(argc==3);global_fixture *c=calloc(1,sizeof(*c));assert(c);global_active=c;
    c->base=argv[1];c->mode=atoi(argv[2]);c->dirs[0]=c->dirs[1]=-1;
    if(c->mode>=21&&c->mode<=23){
        /* Unmodified original assertions exercise the extracted single-source
         * start/release with this exact final TU and current A composition. */
        char carrier[2048],state[2048],mode[8];gs_path(carrier,"carrier/second.json");gs_path(state,"state/second");
        snprintf(mode,sizeof mode,"%d",c->mode==21?0:c->mode==22?5:14);
        char *args[]={argv[0],carrier,state,mode};int rc=original_t268_main(4,args);
        free(c);global_active=NULL;return rc;
    }
    if(!gs_setup(c))goto done;
    br_schedule_runner *r=&c->f.runner;struct eo_clock clock={1,1,INT64_C(1794362400000),100};
    if(c->mode==11){assert(gs_poll(c,&clock)==0&&!r->candidate&&!c->f.sends);goto done;}
    assert(gs_poll(c,&clock)==1);assert(c->candidate.script==(c->mode==12?0u:1u));
    assert(br_object_schedule_registry_reset(&c->registry)==-1);
    if(c->mode==16){assert(br_object_schedule_poll(&c->objects[1],c->owners[1],r,&clock,&c->candidate)<0&&!r->candidate);goto done;}
    if(c->mode==19){clock.trusted=0;assert(gs_poll(c,&clock)<0&&!r->candidate);
        assert(br_object_schedule_registry_reset(&c->registry)==1&&!c->registry.ready);goto done;}
    if(c->mode>=1&&c->mode<=4){
        if(c->mode==1)gs_change("scripts/first.sh",0);
        if(c->mode==2)gs_change("settings/first.json",1);
        if(c->mode==3)gs_change("carrier/first.json",1);
        if(c->mode==4)gs_change("settings/.lock",1);
        assert(gs_start(c,&clock)==-1&&!r->candidate&&!c->f.acquires&&!c->f.sends);goto done;
    }
    if(c->mode==20){gs_change("carrier/first.json",1);c->candidate=(br_schedule_candidate){99,99};
        assert(gs_poll(c,&clock)<0&&!r->candidate&&c->candidate.script==99);goto done;}
    if(c->mode==13){c->f.acquire=0;assert(gs_start(c,&clock)==BR_RUN_IDLE&&!c->f.sends&&!c->objects[1].held);goto done;}
    if(c->mode==14||c->mode==15){
        int rc=gs_start(c,&clock);assert(rc==(c->mode==14?BR_RUN_BLOCKED:BR_RUN_DRAINING));
        assert(c->f.acquires==1&&!c->f.sends&&c->f.closes==1&&c->objects[1].held);
        assert(gs_release(c,1)==-1&&br_object_schedule_registry_reset(&c->registry)==-1);
        gs_report(c);return 0; /* Original unresolved ownership remains reachable. */
    }
    unsigned chosen=c->candidate.script;assert(gs_start(c,&clock)==BR_RUN_WAIT&&c->f.sends==1&&c->objects[chosen].held);
    assert(!c->objects[1-chosen].held&&r->script==chosen);
    assert(strstr((char *)c->f.sent+48,chosen?"\"script_id\":\"second\"":"\"script_id\":\"first\""));
    assert(strstr((char *)c->f.sent+48,"\"wake_source\":\"scheduled\""));
    for(size_t i=0;i<sizeof c->open;i++)assert(!c->open[i]);
    if(c->mode==12){
        assert(br_schedule_runner_tick(r,1,5100,0)==BR_RUN_UNKNOWN);
        clock.mono_ms=5101;assert(gs_poll(c,&clock)==0&&!r->candidate&&gs_release(c,chosen)==-1);
        assert(eo_saved_close(&c->sources[chosen])==-1&&br_object_schedule_registry_reset(&c->registry)==-1);
        gs_report(c);return 0;
    }
    if(c->mode==17){gs_change("carrier/second.json",1);gs_change("scripts/first.sh",0);}
    gs_finish(c,chosen,&clock);
done:
    gs_report(c);
    for(unsigned i=0;i<2;i++){
        if(c->sources[i].active)assert(!eo_saved_close(&c->sources[i]));
        eo_free(c->owners[i]);br_store_close(&c->f.scripts[i].store);if(c->dirs[i]>=0)close(c->dirs[i]);
    }
    br_store_close(&c->f.inbox_store);free(c);global_active=NULL;return 0;
}
