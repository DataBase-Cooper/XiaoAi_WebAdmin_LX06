#define _GNU_SOURCE
#include "../../../../runtime/dialogue-core/bridge/object_schedule_compact.h"
#include "../../../../runtime/dialogue-core/bridge/result_delivery.h"
#include "../../../../runtime/dialogue-core/bridge/schedule_state_owner.h"
#include <assert.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "compact_allocation_probe.h"
int __real_fsync(int fd);
int __wrap_fsync(int fd){return __real_fsync(fd);}
typedef struct {
    /* Existing shared protocol/K6 objects are allocated once before scheduler
     * configuration. Compact binding borrows these exact addresses. */
    br_discovery discovery;br_operation operation;br_inbox inbox;br_store inbox_store;br_result receipt;
} common_owner;
typedef struct {
    br_schedule_runner runner;br_schedule scripts[32];br_schedule_record records[32];
    br_schedule_history history[64];br_schedule_workspace state_work;br_store stores[32];
} original_schedule_storage;
typedef struct {
    common_owner common;original_schedule_storage original;
    br_compact_schedule set;union eo_compact_schedule_work work;
    struct eo_compact_schedule_root *root;struct eo_compact_schedule_directory *directory;
    br_compact_schedule *staged;struct eo_compact_schedule_directory *staged_directory;
    char open[8193];br_schedule_candidate candidate;const char *base;int mode,changed;
    int acquires,sends,closes,reaped,sync_allowed;unsigned char sent[8240];
    size_t root_bytes,source_bytes,directory_bytes,staged_additional;int directory_fds[32];
} compact_fixture;
static compact_fixture *active;
static void quota_invalidate_after_write(void);
static size_t quota_history,quota_bytes;
static unsigned quota_edit_denied,quota_recovery_closed,quota_post_refused;
static const char command_id[]="01939000-0000-7000-8000-000000000001";
static void path(char out[2048],const char *relative){assert(snprintf(out,2048,"%s/%s",active->base,relative)>0);}
static void append(const char *relative,const char *bytes,int create){
    char full[2048];path(full,relative);int fd=open(full,O_WRONLY|(create?O_CREAT|O_EXCL:O_APPEND),0600);assert(fd>=0);
    assert(write(fd,bytes,strlen(bytes))==(ssize_t)strlen(bytes)&&!close(fd));
}
static int read_state(void *p,void *data,size_t cap,size_t *length){return br_store_read(p,data,cap,length);}
static int write_state(void *p,const void *data,size_t n){
    int rc=br_store_write(p,data,n);
    if(active->mode==3&&active->acquires&&!active->changed){active->changed=1;append("scripts/added.sh","#!/bin/sh\n",1);}
    if(rc==0&&active->mode==17&&active->acquires&&!active->changed){active->changed=1;quota_invalidate_after_write();}
    return rc;
}
static int acquire(void *p,uint64_t run){
    (void)run;compact_fixture *f=p;f->acquires++;
    if(f->mode==2)append("scripts/added.sh","#!/bin/sh\n",1);return f->mode==8?0:1;
}
static int send_wire(void *p,uint64_t run,uint64_t epoch,const void *data,size_t size){
    (void)run;(void)epoch;compact_fixture *f=p;assert(size<=sizeof f->sent);f->sends++;memcpy(f->sent,data,size);return 1;
}
static void close_run(void *p,uint64_t run,uint64_t epoch,uint64_t now){
    (void)run;(void)now;compact_fixture *f=p;f->closes++;if(f->common.operation.epoch==epoch)br_operation_abort(&f->common.operation);
}
static int reaped(void *p,uint64_t run,uint64_t epoch){(void)run;(void)epoch;return ((compact_fixture *)p)->reaped;}
static int associate(void *p,const br_result *id){(void)p;(void)id;return 1;}
static int sync_source(void *p,const br_result *id){
    compact_fixture *f=p;if(!f->sync_allowed||id->origin!=1)return 0;
    for(size_t j=0;j<f->set.count;j++){
        br_schedule *s=f->original.scripts+j;if(strcmp(s->script,id->local.script)||strcmp(s->revision,id->local.revision))continue;
        for(size_t i=0;i<s->count;i++){
            br_schedule_record *r=s->records+i;
            if(!strcmp(s->tasks[i].id,id->local.task)&&r->serial==id->local.serial&&r->epoch==id->epoch&&!strcmp(r->command,id->command_id))return 1;
        }
    }return 0;
}
static int nfc(void *p,const char *s){(void)p;(void)s;return 1;}
static int seeds(void *context,const char *script,uint64_t out[32]){
    (void)context;uint64_t value=1;for(const char *p=script;*p;p++)value=value*33+(unsigned char)*p;
    for(unsigned i=0;i<32;i++)out[i]=value+i+1;return 1;
}
static int load(compact_fixture *f){
    int parent=open(f->base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts","settings","carrier"};int dirs[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){dirs[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(dirs[i]>=0);}
    assert(eo_compact_schedule_root_open(dirs,parents,entries,&f->root)==1);
    for(unsigned i=0;i<3;i++)close(dirs[i]);close(parent);eo_compact_schedule_work_init(&f->work);
    return br_compact_schedule_load_directory(&f->set,&f->work,f->root,1,seeds,NULL,nfc,NULL,&f->directory);
}
static void configure(compact_fixture *f){
    br_schedule *scripts[32];size_t offset=0;
    for(size_t i=0;i<f->set.count;i++){
        const char *script;const br_schedule_task *tasks;size_t count;char revision[65],relative[64],full[2048];
        assert(br_compact_schedule_config(&f->set,i,&script,revision,&tasks,&count)==1&&count==1);
        snprintf(relative,sizeof relative,"state/%02zu",i);path(full,relative);
        f->directory_fds[i]=open(full,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(f->directory_fds[i]>=0);
        assert(!br_store_open_schedule(&f->original.stores[i],f->directory_fds[i]));
        br_schedule *s=f->original.scripts+i;
        br_schedule_io io={&f->original.stores[i],read_state,write_state};
        if(f->mode==1||f->mode==12||f->mode==13){
            br_schedule_task old=*tasks;strcpy(old.id,"old_one");char a[65],b[65];memset(a,'a',64);memset(b,'b',64);a[64]=b[64]=0;
            assert(br_schedule_init_history(s,io,script,a,&old,count,f->original.records+offset,count,
                f->original.history+2*i,2,&f->original.state_work)==1);
            br_schedule_task intermediate=old;strcpy(intermediate.id,"old_two");
            assert(br_schedule_reconfigure(s,a,b,&intermediate,count)==1);
            assert(br_schedule_reconfigure(s,b,revision,tasks,count)==1&&s->history_count==2);
        }else assert(br_schedule_init_history(s,io,script,revision,tasks,count,f->original.records+offset,count,
            f->original.history+2*i,2,&f->original.state_work)==1);
        offset+=count;scripts[i]=s;
    }
    assert(offset==f->set.task_count);
    br_schedule_run_io io={f,acquire,send_wire,close_run,reaped};
    assert(br_schedule_runner_init(&f->original.runner,io,&f->common.operation,scripts,f->set.count)==1);
    assert(br_compact_schedule_bind_directory(&f->set,&f->original.runner)==1);
    assert(eo_compact_schedule_directory_close(&f->directory)==-1&&eo_compact_schedule_root_close(&f->root)==-1);
    const char *caps="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
        "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"none\",\"ring\":\"none\"},"
        "\"ops\":[{\"name\":\"search\",\"params\":{\"query\":{\"type\":\"string\"}},\"silent\":true,\"timeout_ms\":5000,\"session\":\"keep\"}]}]}";
    assert(br_discovery_begin(&f->common.discovery,7,100)==1&&br_discovery_authenticated(&f->common.discovery,7,100)==1);
    assert(br_caps_accept(&f->common.discovery.caps,7,32,caps,strlen(caps))==1);f->common.discovery.phase=BR_DISC_READY;
    br_operation_init(&f->common.operation,&f->common.discovery);
    for(size_t i=0;i<f->set.count;i++)assert(br_schedule_reconciled(&f->original.scripts[i])==1);
    if(f->set.count){int inbox_directory=f->directory_fds[0];
        if(f->mode>=15&&f->mode<=18){char full[2048];path(full,"global");inbox_directory=open(full,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(inbox_directory>=0);}
        assert(!br_store_open(&f->common.inbox_store,inbox_directory));
        if(inbox_directory!=f->directory_fds[0])assert(close(inbox_directory)==0);
        assert(!br_inbox_open_sync(&f->common.inbox,&f->common.inbox_store,associate,sync_source,f));}
}

typedef struct {
    br_schedule_state_owner owner;br_schedule_state_binding slots[34];
    br_store flow,flow_owner;int root,parent,global,bound;
} quota_context;
static quota_context *quota;
static const char quota_rev1[]="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
static const char quota_rev2[]="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
static const char quota_rev3[]="cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc";
static const char quota_new_rev[]="ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff";
static void quota_open(void){
    assert(!quota);quota=calloc(1,sizeof(*quota));assert(quota);
    quota->parent=open(active->base,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(quota->parent>=0);
    quota->root=openat(quota->parent,"state",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);
    quota->global=openat(quota->parent,"global",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);
    assert(quota->root>=0&&quota->global>=0);
    assert(br_store_open_flow(&quota->flow,quota->global)==0&&br_store_open_owner(&quota->flow_owner,quota->global)==0);
}
/* Only original schedule init/reconfigure writes these prior-version archives.
 * Their directory names are deliberately unrelated to their codec script IDs. */
static void quota_archive(const char *name,unsigned retired){
    assert(quota&&retired<=64&&mkdirat(quota->root,name,0700)==0);
    int directory=openat(quota->root,name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(directory>=0);
    struct cold {br_store store;br_schedule schedule;br_schedule_workspace work;
        br_schedule_task first[32],second[32];br_schedule_record records[32];br_schedule_history history[64];};
    struct cold *c=calloc(1,sizeof(*c));assert(c&&br_store_open_schedule(&c->store,directory)==0);
    unsigned initial=retired>32?32:retired;
    for(unsigned i=0;i<32;i++){
        c->first[i]=(br_schedule_task){.calendar={.kind=BR_CAL_DAILY,.first_minute=600,.last_minute=600},.grace_s=60,.announce_ttl_s=60,.seed=i+1};
        snprintf(c->first[i].id,sizeof c->first[i].id,"old_%u",i);c->second[i]=c->first[i];
        snprintf(c->second[i].id,sizeof c->second[i].id,"next_%u",i);c->second[i].seed=100+i;
    }
    br_schedule_io io={&c->store,read_state,write_state};
    char script[129];assert(snprintf(script,sizeof script,"actual_%s",name)>0);
    assert(br_schedule_init_history(&c->schedule,io,script,quota_rev1,
        initial?c->first:NULL,initial,c->records,32,c->history,64,&c->work)==1);
    if(retired>32)assert(retired==64&&br_schedule_reconfigure(&c->schedule,quota_rev1,quota_rev2,c->second,32)==1);
    if(retired)assert(br_schedule_reconfigure(&c->schedule,retired>32?quota_rev2:quota_rev1,quota_rev3,NULL,0)==1&&c->schedule.history_count==retired);
    br_store_close(&c->store);assert(close(directory)==0);free(c);
}
static void quota_bind(void){
    br_schedule *schedules[32];br_store *stores[32];
    for(size_t i=0;i<active->set.count;i++){schedules[i]=active->original.scripts+i;stores[i]=active->original.stores+i;}
    assert(br_schedule_state_owner_open(&quota->owner,quota->root,quota->parent,"state")==1);
    assert(br_schedule_state_owner_bind(&quota->owner,&active->original.state_work,quota->slots,34,
        schedules,stores,active->set.count,&quota->flow,&quota->flow_owner,4096)==1);
    quota->bound=1;assert(br_compact_schedule_bind_state_owner(&active->set,&quota->owner)==1);
    quota_history=quota->owner.actual.history;quota_bytes=quota->owner.state_bytes;
}
static void quota_refuse_edit(int replacement){
    br_schedule *s=active->original.scripts;br_schedule original=*s;
    br_schedule_record record=*s->records;br_schedule_history history[2];memcpy(history,s->history,sizeof history);
    unsigned char before[BR_SCHEDULE_BYTES],after[BR_SCHEDULE_BYTES];size_t n=0,m=0;struct stat st,now;
    assert(br_store_read(active->original.stores,before,sizeof before,&n)==1&&
        fstatat(active->directory_fds[0],"schedule.v1",&st,AT_SYMLINK_NOFOLLOW)==0);
    br_schedule_task next=*s->tasks;strcpy(next.id,"new_quota_id");next.seed=999;
    assert(br_schedule_reconfigure(s,s->revision,quota_new_rev,replacement?&next:NULL,replacement?1:0)==-1);
    assert(!memcmp(s,&original,sizeof original)&&!memcmp(s->records,&record,sizeof record)&&!memcmp(s->history,history,sizeof history));
    assert(br_store_read(active->original.stores,after,sizeof after,&m)==1&&n==m&&!memcmp(before,after,n)&&
        fstatat(active->directory_fds[0],"schedule.v1",&now,AT_SYMLINK_NOFOLLOW)==0&&
        st.st_ino==now.st_ino&&st.st_dev==now.st_dev&&st.st_size==now.st_size&&
        st.st_mtim.tv_sec==now.st_mtim.tv_sec&&st.st_mtim.tv_nsec==now.st_mtim.tv_nsec&&
        st.st_ctim.tv_sec==now.st_ctim.tv_sec&&st.st_ctim.tv_nsec==now.st_ctim.tv_nsec);
    quota_edit_denied=1;
}
static void quota_invalidate_after_write(void){
    assert(quota&&quota->bound&&renameat(quota->root,"schedule-global.lock",quota->root,"schedule-global.lock.original")==0);
    int fd=openat(quota->root,"schedule-global.lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(fd>=0&&close(fd)==0);
}
static void quota_close(void){
    assert(quota&&quota->bound&&br_schedule_state_owner_unbind(&quota->owner)==1);
    assert(br_schedule_state_owner_close(&quota->owner)==1);
    br_store_close(&quota->flow);br_store_close(&quota->flow_owner);
    assert(close(quota->root)==0&&close(quota->parent)==0&&close(quota->global)==0);free(quota);quota=NULL;
}

static int receive(compact_fixture *f,unsigned kind,const char *body,uint64_t now){
    unsigned char data[8240]={0};size_t n=strlen(body);memcpy(data,"DCG1",4);data[4]=1;data[6]=(unsigned char)kind;
    data[8]=(unsigned char)n;data[9]=(unsigned char)(n>>8);data[16]=7;memcpy(data+48,body,n);
    return br_schedule_runner_receive(&f->original.runner,1,7,now,data,n+48);
}
int main(int argc,char **argv){
    assert(argc==3);compact_fixture *f=calloc(1,sizeof(*f));assert(f);active=f;f->base=argv[1];f->mode=atoi(argv[2]);
    f->reaped=f->sync_allowed=1;f->common.inbox_store.directory=f->common.inbox_store.lock=-1;
    for(unsigned i=0;i<32;i++){f->original.stores[i].directory=f->original.stores[i].lock=-1;f->directory_fds[i]=-1;}
    if(f->mode==100){
        char full[2048];path(full,"state/00");int fd=open(full,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(fd>=0);
        assert(!br_store_open(&f->common.inbox_store,fd)&&!br_inbox_open(&f->common.inbox,&f->common.inbox_store,associate,f));close(fd);
        br_result *result=&f->common.receipt;result->epoch=7;strcpy(result->command_id,command_id);strcpy(result->task_id,"actual");
        strcpy(result->app_version,"actual_app");strcpy(result->hook_version,"actual_hook");strcpy(result->text,"actual compact completion");
        allocation_meter=1;allocation_begin_phase();
        assert(br_inbox_receive_policy(&f->common.inbox,result,1,7,INT64_C(1794362400003),1,0,86400,BR_SPEECH_SCHEDULED)==BR_ACCEPTED_SILENT);
        allocation_end_phase();br_store_close(&f->common.inbox_store);goto retained;
    }
    if(f->mode==13)allocation_meter=1;
    int rc=load(f);
    if(f->mode==10){assert(rc==-1&&!f->directory&&!f->set.count&&!f->set.task_count);goto done;}
    assert(rc==1);f->root_bytes=eo_compact_schedule_root_bytes(f->root);
    f->directory_bytes=eo_compact_schedule_directory_bytes(f->directory);
    for(size_t i=0;i<f->set.count;i++)f->source_bytes+=eo_compact_schedule_source_bytes(f->set.scripts[i].source);
    configure(f);br_schedule_runner *r=&f->original.runner;struct eo_clock clock={1,1,INT64_C(1794362400000),100};
    if(f->mode>=15&&f->mode<=17){
        quota_open();
        if(f->mode==15)quota_archive("archived_64",64);
        if(f->mode==16){for(unsigned i=0;i<260;i++){char name[32];snprintf(name,sizeof name,"empty_archive_%03u",i);quota_archive(name,0);}quota_archive("archive_24",24);}
        quota_bind();assert(!quota->owner.readonly);
        if(f->mode==15)assert(quota_history==64);
        if(f->mode==16)assert(quota_history==24&&quota_bytes==65536);
        if(f->mode!=17){quota_refuse_edit(f->mode==16);assert(!f->sends&&!f->acquires);}
    }
    if(f->mode==11){assert(!f->set.count&&br_compact_schedule_poll(&f->set,&clock,&f->candidate)==0);goto done;}
    assert(br_compact_schedule_poll(&f->set,&clock,&f->candidate)==1&&f->candidate.script==f->set.count-1);
    if(f->mode==12||f->mode==13){
        br_compact_schedule *next=calloc(1,sizeof(*next));struct eo_compact_schedule_directory *next_directory=NULL;assert(next);
        assert(br_compact_schedule_load_directory(next,&f->work,f->root,2,seeds,NULL,nfc,NULL,&next_directory)==1);
        assert(next->count==32&&next->task_count==32&&next->root==f->set.root&&next->work==f->set.work);
        f->staged_additional=sizeof(*next)+eo_compact_schedule_directory_bytes(next_directory);
        for(size_t i=0;i<next->count;i++)f->staged_additional+=eo_compact_schedule_source_bytes(next->scripts[i].source);
        assert(br_compact_schedule_bind_directory(next,r)==-1&&r->candidate&&f->set.ready);
        if(f->mode==13){f->staged=next;f->staged_directory=next_directory;}
        else {assert(br_compact_schedule_close(next)==1&&eo_compact_schedule_directory_close(&next_directory)==1);free(next);}
    }
    if(f->mode==4)append("carrier/empty.sh.json"," ",0);
    if(f->mode==6)f->set.runs[f->set.scripts[f->candidate.script].first].offset++;
    rc=br_compact_schedule_start(&f->set,&clock,1,7,command_id,f->open,sizeof f->open);
    for(size_t i=0;i<sizeof f->open;i++)assert(!f->open[i]);
    if(f->mode==17){
        br_schedule *s=f->original.scripts+f->candidate.script;
        assert(rc!=BR_RUN_WAIT&&!f->sends&&f->acquires==1&&f->set.held&&s->owned&&s->records[0].phase==BR_SCHED_INTENT);
        assert(quota->owner.poisoned&&br_schedule_state_owner_unbind(&quota->owner)!=1);
        quota_post_refused=1;goto retained;
    }
    if(f->mode==4||f->mode==6||f->mode==9){assert(rc==-1&&!f->sends&&!f->acquires&&!f->set.held);goto done;}
    if(f->mode==7){assert(rc==BR_OBJECT_UNVERIFIED&&!f->sends&&!f->acquires&&!f->set.held);goto done;}
    if(f->mode==8){assert(rc==BR_RUN_IDLE&&!f->sends&&f->acquires==1&&!f->set.held);goto done;}
    if(f->mode==2||f->mode==3){
        assert(rc==(f->mode==2?BR_RUN_BLOCKED:BR_RUN_DRAINING)&&f->acquires==1&&!f->sends&&f->closes==1&&f->set.held);
        assert(br_compact_schedule_unbind(&f->set)==-1&&br_compact_schedule_close(&f->set)==-1);goto retained;
    }
    assert(rc==BR_RUN_WAIT&&f->sends==1&&f->set.held);
    assert(strstr((char *)f->sent+48,"actual selected source")&&strstr((char *)f->sent+48,"\"wake_source\":\"scheduled\""));
    if(f->mode==18){
        assert(receive(f,6,"{\"state\":\"started\",\"task_id\":\"actual\",\"command_id\":\"01939000-0000-7000-8000-000000000001\"}",101)==BR_RUN_WAIT);
        assert(receive(f,32,"{\"kind\":\"result\",\"text\":\"actual compact completion\"}",102)==BR_RUN_RECEIPT);
        /* Persist only the original already-validated READY in the unique K6.
         * Delay its existing schedule-terminal barrier until the real tick
         * makes UNKNOWN, then exercise the original resume_receipt API. */
        br_schedule *s=f->original.scripts+r->script;br_result result={.origin=1,.epoch=r->epoch};
        strcpy(result.command_id,r->command);strcpy(result.local.script,s->script);strcpy(result.local.revision,s->revision);
        strcpy(result.local.task,s->tasks[r->slot].id);result.local.serial=r->serial;
        unsigned field=br_json_field(&f->common.operation.response,1,"text");
        assert(field&&br_json_kind(&f->common.operation.response,field)==BR_J_STRING);
        br_text text=br_json_text(&f->common.operation.response,field);assert(text.length<sizeof result.text);
        memcpy(result.text,text.data,text.length);
        assert(br_inbox_sync_receive_policy(&f->common.inbox,&result,clock.wall_ms+3,1,0,86400,BR_SPEECH_SCHEDULED)==BR_ACCEPTED_SILENT);
        assert(br_schedule_runner_tick(r,1,5100,0)==BR_RUN_UNKNOWN&&f->sends==1&&f->set.held);
        f->reaped=0;quota_open();quota_archive("legacy_64",64);quota_archive("legacy_1",1);quota_bind();
        assert(quota->owner.readonly&&quota_history==65);quota_refuse_edit(0);
        clock.mono_ms=5101;assert(br_compact_schedule_poll(&f->set,&clock,&f->candidate)==0&&f->sends==1);
        unsigned k6=f->common.inbox.count;
        assert(br_schedule_runner_resume_receipt(r,1,&f->common.inbox)==1&&f->common.inbox.count==k6&&f->sends==1);
        assert(br_schedule_runner_tick(r,1,5101,0)==BR_RUN_DRAINING&&br_compact_schedule_release(&f->set,&f->common.inbox,&f->common.receipt)==-1);
        f->reaped=1;assert(br_schedule_runner_tick(r,1,5102,0)==BR_RUN_IDLE);
        assert(br_compact_schedule_release(&f->set,&f->common.inbox,&f->common.receipt)==1&&!f->set.held&&quota->owner.readonly);
        quota_recovery_closed=1;goto done;
    }
    if(f->mode==5){
        assert(br_schedule_runner_tick(r,1,5100,0)==BR_RUN_UNKNOWN);clock.mono_ms=5101;
        assert(br_compact_schedule_poll(&f->set,&clock,&f->candidate)==0&&!r->candidate);
        assert(br_compact_schedule_release(&f->set,&f->common.inbox,&f->common.receipt)==-1&&br_compact_schedule_unbind(&f->set)==-1);goto retained;
    }
    assert(receive(f,6,"{\"state\":\"started\",\"task_id\":\"actual\",\"command_id\":\"01939000-0000-7000-8000-000000000001\"}",101)==BR_RUN_WAIT);
    assert(receive(f,32,"{\"kind\":\"result\",\"text\":\"actual compact completion\"}",102)==BR_RUN_RECEIPT);
    assert(br_compact_schedule_release(&f->set,&f->common.inbox,&f->common.receipt)==-1);
    if(f->mode==13)allocation_begin_phase();
    assert(br_schedule_runner_sync_policy(r,1,&f->common.inbox,clock.wall_ms+3,1,BR_SPEECH_SCHEDULED)==BR_ACCEPTED_SILENT);
    if(f->mode==13)allocation_end_phase();
    f->reaped=0;assert(br_schedule_runner_tick(r,1,103,0)==BR_RUN_DRAINING&&br_compact_schedule_release(&f->set,&f->common.inbox,&f->common.receipt)==-1);
    f->reaped=1;assert(br_schedule_runner_tick(r,1,104,0)==BR_RUN_IDLE);
    f->sync_allowed=0;assert(br_compact_schedule_release(&f->set,&f->common.inbox,&f->common.receipt)==-1);f->sync_allowed=1;
    assert(br_compact_schedule_release(&f->set,&f->common.inbox,&f->common.receipt)==1&&!f->set.held);
done:
    if(f->staged){assert(br_compact_schedule_close(f->staged)==1&&eo_compact_schedule_directory_close(&f->staged_directory)==1);free(f->staged);f->staged=NULL;}
    if(f->set.ready){struct eo_clock no_authority={0,0,INT64_C(1794362400000),f->mode==18?5103:106};
        (void)br_compact_schedule_poll(&f->set,&no_authority,&f->candidate);assert(br_compact_schedule_unbind(&f->set)==1);}
    assert(br_compact_schedule_close(&f->set)==1);
    if(f->directory)assert(eo_compact_schedule_directory_close(&f->directory)==1);
    assert(eo_compact_schedule_root_close(&f->root)==1);
    if(quota)quota_close();
    for(unsigned i=0;i<32;i++){br_store_close(&f->original.stores[i]);if(f->directory_fds[i]>=0)close(f->directory_fds[i]);}
    br_store_close(&f->common.inbox_store);
retained:
    printf("{\"mode\":%d,\"sends\":%d,\"acquires\":%d,\"k6\":%u,\"B_pool\":%zu,\"B_original_storage\":%zu,\"A_root\":%zu,\"A_sources\":%zu,\"directory\":%zu,\"A_workspace\":%zu,\"OPEN\":%zu,\"staged_additional\":%zu,\"shared_existing_protocol_K6\":%zu,\"heap_peak\":%zu,\"heap_usable_peak\":%zu,\"heap_blocks_peak\":%zu,\"k6_added_heap_peak\":%zu,\"k6_added_usable_peak\":%zu,\"heap_remaining\":%zu,\"open\":%s,\"k6_allocations\":[",
        f->mode,f->sends,f->acquires,f->common.inbox.count,sizeof f->set,sizeof f->original,f->root_bytes,f->source_bytes,
        f->directory_bytes,sizeof f->work,sizeof f->open,f->staged_additional,sizeof f->common,heap_peak,heap_peak_usable,heap_peak_blocks,
        phase_peak-phase_start,phase_peak_usable-phase_start_usable,heap_live,f->sends?(char *)f->sent+48:"null");
    for(unsigned i=0;i<16&&phase_histogram[i].count;i++)printf("%s{\"bytes\":%zu,\"count\":%zu}",i?",":"",phase_histogram[i].bytes,phase_histogram[i].count);
    printf("],\"quota_history\":%zu,\"quota_bytes\":%zu,\"quota_edit_denied\":%u,\"quota_recovery_closed\":%u,\"quota_post_refused\":%u}\n",quota_history,quota_bytes,quota_edit_denied,quota_recovery_closed,quota_post_refused);
    if(allocation_meter)assert(!heap_live&&!heap_blocks);
    if(f->mode!=2&&f->mode!=3&&f->mode!=5&&f->mode!=17){free(f);active=NULL;}return 0;
}
