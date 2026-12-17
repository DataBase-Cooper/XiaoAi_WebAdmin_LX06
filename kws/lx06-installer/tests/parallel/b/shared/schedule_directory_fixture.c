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
#include "app-schedule-directory.h"
typedef struct { global_fixture base;struct eo_schedule_directory *directory;size_t retained,encoded; } directory_fixture;
static directory_fixture *directory_active;
#include <stdarg.h>
#include <sys/syscall.h>
static void ds_create(const char *relative,const char *bytes){
    char path[2048];gs_path(path,relative);int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes)&&!close(fd));
}
long __real_syscall(long,...);
long __wrap_syscall(long number,...){
    assert(number==SYS_getdents64);va_list args;va_start(args,number);
    int fd=va_arg(args,int);void *bytes=va_arg(args,void *);size_t capacity=va_arg(args,size_t);va_end(args);
    global_fixture *c=global_active;
    if(c&&!c->changed&&(c->mode==41||c->mode==42)){
        c->changed=1;
        if(c->mode==41)ds_create("scripts/added-during-enumeration.sh","#!/bin/sh\n");
        else {memset(bytes,0,capacity);return 1;}
    }
    return __real_syscall(number,fd,bytes,capacity);
}
static int ds_acquire(void *p,uint64_t run){
    int rc=acquire(p,run);if(global_active->mode==31)ds_create("scripts/added.sh","#!/bin/sh\n");return rc;
}
static int ds_write(void *p,const void *bytes,size_t n){
    int rc=write_state(p,bytes,n);
    if(global_active->mode==32&&global_active->f.acquires&&!global_active->changed){
        global_active->changed=1;ds_create("carrier/orphan.sh.json","{\"version\":1,\"items\":[]}");
    }return rc;
}
static int ds_load(struct eo_schedule_directory **out,const struct eo_schedule_directory *old){
    int parent=open(global_active->base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts","settings","carrier"};int dirs[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    int rc=eo_schedule_directory_load(out,dirs,parents,entries,1,gs_digest,nfc,NULL,old);
    for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);return rc;
}
static void ds_setup(directory_fixture *d){
    global_fixture *c=&d->base;c->f.acquire=c->f.send=c->f.reaped=c->f.sync_allowed=1;
    size_t count=eo_schedule_directory_count(d->directory);assert(count<=2);
    br_schedule *schedules[2];br_object_schedule_binding bindings[2];
    for(size_t i=0;i<count;i++){
        const char *script;struct eo_saved_source *source;
        assert(eo_schedule_directory_at(d->directory,i,&script,&c->owners[i],&source)==1);
        uint64_t seeds[32];for(unsigned k=0;k<32;k++)seeds[k]=123+k+32*i;
        assert(br_object_schedule_copy(&c->objects[i],c->owners[i],&c->owners[i]->origin,seeds)==1);
        char path[2048];gs_path(path,i?"state/second":"state/first");c->dirs[i]=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(c->dirs[i]>=0);
        saved *s=&c->f.scripts[i];assert(!br_store_open_schedule(&s->store,c->dirs[i]));
        assert(br_schedule_init(&s->s,(br_schedule_io){s,read_state,ds_write},script,c->objects[i].revision,
            c->objects[i].tasks,c->objects[i].count,s->records,32,&c->f.workspace)==1);
        schedules[i]=&s->s;bindings[i]=(br_object_schedule_binding){&c->objects[i],c->owners[i],&s->s};
        assert(source->owner==c->owners[i]);
    }
    br_schedule_run_io callbacks=io(&c->f);callbacks.acquire=ds_acquire;
    assert(br_schedule_runner_init(&c->f.runner,callbacks,&c->f.op,schedules,count)==1);
    if(c->mode==34&&count){
        char saved_name[129];strcpy(saved_name,schedules[0]->script);strcpy(schedules[0]->script,"unrelated");
        assert(br_object_schedule_registry_init_directory(&c->registry,&c->f.runner,bindings,count,d->directory)==-1&&!c->registry.ready);
        strcpy(schedules[0]->script,saved_name);
    }
    assert(br_object_schedule_registry_init_directory(&c->registry,&c->f.runner,bindings,count,d->directory)==1);
    assert(eo_schedule_directory_close(d->directory)==-1);
    if(!count)return;
    assert(!br_store_open(&c->f.inbox_store,c->dirs[0]));
    assert(!br_inbox_open_sync(&c->f.inbox,&c->f.inbox_store,associate,gs_sync_source,c));
    const char *caps="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
        "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},"
        "\"ops\":[{\"name\":\"search\",\"params\":{\"query\":{\"type\":\"string\"}},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}";
    assert(fixture_caps(&c->f,7,100,caps,strlen(caps))==1);
    for(size_t i=0;i<count;i++)assert(br_schedule_reconciled(schedules[i])==1);
}
int main(int argc,char **argv){
    assert(argc==3);directory_fixture *d=calloc(1,sizeof(*d));assert(d);directory_active=d;
    global_fixture *c=&d->base;global_active=c;c->base=argv[1];c->mode=atoi(argv[2]);
    for(unsigned i=0;i<5;i++)c->f.scripts[i].store.directory=c->f.scripts[i].store.lock=-1;
    c->f.inbox_store.directory=c->f.inbox_store.lock=-1;c->dirs[0]=c->dirs[1]=-1;
    int rc=ds_load(&d->directory,NULL);
    if((c->mode>=3&&c->mode<=9)||c->mode==14||c->mode==41||c->mode==42){assert(rc==-1&&!d->directory);goto done;}
    assert(rc==1&&eo_schedule_directory_current(d->directory)==1);
    d->retained=eo_schedule_directory_retained_bytes(d->directory);d->encoded=eo_schedule_directory_encoded_bytes(d->directory);
    ds_setup(d);br_schedule_runner *r=&c->f.runner;struct eo_clock clock={1,1,INT64_C(1794362400000),100};
    if(c->mode==1||c->mode==11){assert(eo_schedule_directory_count(d->directory)==0&&gs_poll(c,&clock)==0);goto done;}
    assert(gs_poll(c,&clock)==1&&c->candidate.script==1);
    if(c->mode>=20&&c->mode<=29){
        if(c->mode==20)ds_create("scripts/added.sh","#!/bin/sh\n");
        if(c->mode==21)ds_create("carrier/first.sh.new.json","{\"version\":1,\"items\":[]}");
        if(c->mode==22){char path[2048];gs_path(path,"carrier/first.sh.json");assert(!unlink(path));}
        if(c->mode==23){char path[2048],old[2048];gs_path(path,"carrier");gs_path(old,"retired-carrier");assert(!rename(path,old)&&!mkdir(path,0700));}
        if(c->mode==24)gs_change("settings/first.sh.json",1);
        if(c->mode==25)gs_change("carrier/empty.sh.json",0);
        if(c->mode==26){char path[2048],old[2048];gs_path(path,"scripts/first.sh");gs_path(old,"scripts/renamed.sh");assert(!rename(path,old));}
        if(c->mode==27)gs_change("settings/.lock",1);
        if(c->mode==28){struct eo_schedule_directory *failed=NULL;
            ds_create("carrier/orphan.sh.json","{\"version\":1,\"items\":[]}");
            assert(ds_load(&failed,d->directory)==-1&&!failed&&c->registry.ready);
        }
        if(c->mode==29){char path[2048];gs_path(path,"scripts/first.sh");assert(!chmod(path,0622));}
        assert(gs_start(c,&clock)==-1&&!r->candidate&&!c->f.sends&&!c->f.acquires);goto done;
    }
    if(c->mode==30){
        struct eo_schedule_directory *next=NULL;assert(ds_load(&next,d->directory)==1);
        assert(next!=d->directory&&c->registry.ready&&eo_schedule_directory_current(d->directory));
        assert(!eo_schedule_directory_close(next));
    }
    if(c->mode==31||c->mode==32){
        assert(gs_start(c,&clock)==(c->mode==31?BR_RUN_BLOCKED:BR_RUN_DRAINING));
        assert(!c->f.sends&&c->f.acquires==1&&c->f.closes==1&&c->objects[1].held);
        assert(eo_schedule_directory_close(d->directory)==-1&&br_object_schedule_registry_reset(&c->registry)==-1);
        goto retained;
    }
    assert(gs_start(c,&clock)==BR_RUN_WAIT&&c->f.sends==1&&c->objects[1].held);
    assert(strstr((char *)c->f.sent+48,"\"script_id\":\"second.sh\"")||c->mode==12);
    assert(strstr((char *)c->f.sent+48,"second actual local data"));
    gs_finish(c,1,&clock);
done:
    if(c->registry.ready){clock=(struct eo_clock){0,0,INT64_C(1794362400000),105};(void)gs_poll(c,&clock);
        assert(br_object_schedule_registry_reset(&c->registry)==1);}
    if(d->directory)assert(!eo_schedule_directory_close(d->directory));
    for(unsigned i=0;i<2;i++){br_store_close(&c->f.scripts[i].store);if(c->dirs[i]>=0)close(c->dirs[i]);}
    br_store_close(&c->f.inbox_store);
retained:
    printf("{\"mode\":%d,\"sends\":%d,\"acquires\":%d,\"k6_rows\":%u,\"A_retained_bytes\":%zu,\"encoded\":%zu,\"original_runner_bytes\":%zu,\"open\":%s}\n",
        c->mode,c->f.sends,c->f.acquires,c->f.inbox.count,d->retained,d->encoded,sizeof(c->f.runner),c->f.sends?(char *)c->f.sent+48:"null");
    if(c->mode!=31&&c->mode!=32){free(d);directory_active=NULL;global_active=NULL;}return 0;
}
