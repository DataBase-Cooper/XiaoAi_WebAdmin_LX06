#define _GNU_SOURCE
#include "schedule.h"
#include "inbox_store.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
static unsigned char saved[BR_SCHEDULE_BYTES],before[BR_SCHEDULE_BYTES],bad[BR_SCHEDULE_BYTES];
static size_t length;static unsigned writes,reads;
static br_schedule a,copy;
static br_schedule_record records[32],record_copy[32];
static br_schedule_history history[64],history_copy[64];
static br_schedule_workspace workspace,workspace_copy;
static br_schedule_task first[2],next[2];
static const char *rev1="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
static const char *rev2="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
static const char *rev3="cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc";
static int replace_lock_dir=-1;
ssize_t __real_read(int,void *,size_t);
ssize_t __wrap_read(int fd,void *p,size_t n){
    ssize_t rc=__real_read(fd,p,n);
    if(replace_lock_dir>=0){
        int dir=replace_lock_dir;replace_lock_dir=-1;
        assert(renameat(dir,"schedule.lock",dir,"schedule.lock.original")==0);
        int fresh=openat(dir,"schedule.lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
        assert(fresh>=0&&close(fresh)==0);
    }
    return rc;
}
static const char *uuid="12345678-1234-7234-8234-123456789abc";
static int rd(void *ctx,void *p,size_t cap,size_t *n){
    (void)ctx;reads++;*n=0;if(!length)return 0;if(length>cap)return -1;
    memcpy(p,saved,length);*n=length;return 1;
}
static int wr(void *ctx,const void *p,size_t n){
    (void)ctx;assert(n<=sizeof(saved));memcpy(saved,p,n);length=n;writes++;return 0;
}
static void setup(void){
    length=0;
    first[0]=(br_schedule_task){.calendar={.kind=BR_CAL_DAILY,.first_minute=600,.last_minute=600},
        .enabled=1,.grace_s=60,.announce_ttl_s=60,.seed=123};
    strcpy(first[0].id,"one");first[1]=first[0];strcpy(first[1].id,"two");first[1].enabled=0;first[1].seed=456;
    assert(br_schedule_init_history(&a,(br_schedule_io){NULL,rd,wr},"synthetic",rev1,first,2,
        records,32,history,64,&workspace)==1);
}
static void unchanged(unsigned count,size_t n){
    assert(writes==count&&length==n&&!memcmp(saved,before,n));
}
static void require_zero(const br_schedule_observation *o){
    br_schedule_observation z={0};assert(!memcmp(o,&z,sizeof z));
}
static void codec(void){
    setup();memcpy(before,saved,length);unsigned n=writes;size_t bytes=0,old=length;
    br_schedule olda=a;memcpy(record_copy,records,sizeof records);memcpy(history_copy,history,sizeof history);
    assert(br_schedule_measure(&a,&bytes)==1&&bytes==length);
    assert(!memcmp(&a,&olda,sizeof a)&&!memcmp(records,record_copy,sizeof records)&&
        !memcmp(history,history_copy,sizeof history)&&!workspace.busy);
    br_schedule_observation o;
    assert(br_schedule_probe_bytes(saved,length,NULL,0,&o)==1&&o.task_count==2&&!o.calendar_verified&&
        !o.history_count&&!o.active_count&&!strcmp(o.script,"synthetic"));
    assert(br_schedule_probe_io((br_schedule_io){NULL,rd,NULL},&workspace,first,2,&o)==1&&o.calendar_verified);
    unchanged(n,old);
    for(size_t i=0;i<old;i++){memset(&o,1,sizeof o);assert(br_schedule_probe_bytes(saved,i,NULL,0,&o)==-1);require_zero(&o);}
    memcpy(bad,saved,old);bad[8]=3;assert(br_schedule_probe_bytes(bad,old,NULL,0,&o)==-1);require_zero(&o);
    memcpy(bad,saved,old);bad[old]=0;assert(br_schedule_probe_bytes(bad,old+1,NULL,0,&o)==-1);
    /* IDs are read at original walker offsets; duplicate current IDs fail. */
    memcpy(bad,saved,old);memcpy(bad+218+259,bad+218,33);
    assert(br_schedule_probe_bytes(bad,old,NULL,0,&o)==-1);require_zero(&o);
    assert(br_schedule_measure(&a,(size_t *)records)==-1&&!memcmp(records,record_copy,sizeof records));
    assert(br_schedule_probe_bytes(saved,old,NULL,0,(br_schedule_observation *)saved)==-1);
    unchanged(n,old);
}
static void projection(void){
    setup();records[0].highwater=20001;records[0].skipped=7;records[0].auth_blocked=1;
    assert(br_schedule_auth_reset(&a,1)==1); /* persist original fields through original writer */
    unsigned n=writes;size_t old=length;memcpy(before,saved,old);
    br_schedule olda=a;memcpy(record_copy,records,sizeof records);memcpy(history_copy,history,sizeof history);
    next[0]=first[1];next[1]=first[0];
    br_schedule_projection p;
    assert(br_schedule_reconfigure_preflight(&a,rev1,rev2,next,2,&p)==1&&p.schema==1&&p.payload_bytes==old);
    assert(!memcmp(&a,&olda,sizeof a)&&!memcmp(records,record_copy,sizeof records)&&
        !memcmp(history,history_copy,sizeof history));unchanged(n,old);
    assert(br_schedule_reconfigure_preflight(&a,rev1,rev2,NULL,0,&p)==1&&p.schema==2&&p.history_count==2&&
        p.payload_bytes==222+57*2);unchanged(n,old);
    assert(br_schedule_reconfigure(&a,rev1,rev2,NULL,0)==1&&length==p.payload_bytes&&a.history_count==2);
    br_schedule_observation o;
    assert(br_schedule_probe_bytes(saved,length,NULL,0,&o)==1&&o.calendar_verified&&!o.task_count&&o.history_count==2);
    unsigned frozen=writes;size_t retired=length;memcpy(before,saved,retired);
    assert(br_schedule_probe_io((br_schedule_io){NULL,rd,NULL},&workspace,NULL,0,&o)==1);
    unchanged(frozen,retired);
    /* Duplicate retired history is rejected without touching original state. */
    memcpy(bad,saved,length);memcpy(bad+222+57,bad+222,33);
    assert(br_schedule_probe_bytes(bad,length,NULL,0,&o)==-1);require_zero(&o);
    assert(br_schedule_reconfigure_preflight(&a,rev2,rev3,next,2,&p)==1&&!p.history_count);
    assert(br_schedule_reconfigure(&a,rev2,rev3,next,2)==1&&length==p.payload_bytes);
    assert(records[1].seed==123&&records[1].highwater==20001&&records[1].skipped==7&&records[1].auth_blocked==1);
}
static void active_probe(void){
    setup();int32_t day;int64_t wall;assert(br_calendar_day(2026,11,17,&day)==1);
    assert(br_calendar_when(&first[0].calendar,day,records[0].seed,&wall)==1);
    assert(br_schedule_reconciled(&a)==1&&br_schedule_poll(&a,1,wall,100,1)==1);
    assert(br_schedule_claim(&a,0,100,5,uuid)==1);
    memcpy(before,saved,length);unsigned n=writes;size_t old=length;
    br_schedule_observation o;
    assert(br_schedule_probe_io((br_schedule_io){NULL,rd,NULL},&workspace,first,2,&o)==1&&o.active_count==1);
    unchanged(n,old);assert(records[0].phase==BR_SCHED_INTENT);
    br_schedule_task wrong[2];memcpy(wrong,first,sizeof wrong);wrong[0].calendar.first_minute=601;wrong[0].calendar.last_minute=601;
    assert(br_schedule_probe_bytes(saved,length,wrong,2,&o)==-1);require_zero(&o);
    assert(br_schedule_probe_bytes(saved,length,NULL,0,&o)==1&&!o.calendar_verified);
    br_schedule_projection p;assert(br_schedule_reconfigure_preflight(&a,rev1,rev2,next,2,&p)==0);
    unchanged(n,old);
    assert(br_schedule_init_history(&copy,(br_schedule_io){NULL,rd,wr},"synthetic",rev1,first,2,
        record_copy,32,history_copy,64,&workspace_copy)==1&&writes==n+1&&record_copy[0].phase==BR_SCHED_UNKNOWN&&
        record_copy[0].serial==records[0].serial&&!strcmp(record_copy[0].command,uuid));
}
static void store_probe(const char *path){
    int dir=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(dir>=0);br_store_observation o;
    unsigned char data[BR_SCHEDULE_BYTES];struct stat st;
    assert(br_store_observe_at(dir,BR_STORE_SCHEDULE,data,sizeof data,&o)==0);
    assert(fstatat(dir,"schedule.lock",&st,AT_SYMLINK_NOFOLLOW)==-1);
    br_store store;assert(br_store_open_schedule(&store,dir)==0);setup();
    assert(br_store_write(&store,saved,length)==0);
    assert(br_store_observe_at(dir,BR_STORE_SCHEDULE,data,sizeof data,&o)==-1&&!o.framed_bytes);
    assert(br_store_observe_owned(&store,data,sizeof data,&o)==1&&o.payload_bytes==length&&o.framed_bytes==length+24);
    assert(!memcmp(data,saved,length));
    br_store unchanged_store=store;
    assert(br_store_observe_owned(&store,&store,sizeof store,&o)==-1&&!memcmp(&store,&unchanged_store,sizeof store));
    replace_lock_dir=dir;
    assert(br_store_observe_owned(&store,data,sizeof data,&o)==-1&&!o.framed_bytes);
    assert(unlinkat(dir,"schedule.lock",0)==0&&renameat(dir,"schedule.lock.original",dir,"schedule.lock")==0);
    br_store_close(&store);
    assert(br_store_observe_at(dir,BR_STORE_SCHEDULE,data,sizeof data,&o)==1);
    int temp=openat(dir,"schedule.v1.tmp",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(temp>=0);assert(close(temp)==0);
    assert(br_store_observe_at(dir,BR_STORE_SCHEDULE,data,sizeof data,&o)==-1);
    assert(fstatat(dir,"schedule.v1.tmp",&st,AT_SYMLINK_NOFOLLOW)==0);
    assert(unlinkat(dir,"schedule.v1.tmp",0)==0); /* fixture-owned cleanup only */
    int fd=openat(dir,"schedule.v1",O_RDWR|O_CLOEXEC);assert(fd>=0);unsigned char v=0x55;
    assert(pwrite(fd,&v,1,24)==1&&close(fd)==0);
    assert(br_store_observe_at(dir,BR_STORE_SCHEDULE,data,sizeof data,&o)==-1&&!o.framed_bytes);
    close(dir);
}
int main(int argc,char **argv){
    assert(argc==2);codec();projection();active_probe();store_probe(argv[1]);
    puts("{\"original_codec\":true,\"readonly_no_write\":true,\"projection_restores_original_fields\":true,\"original_unknown_recovery\":true,\"original_store_frame\":true}");return 0;
}
