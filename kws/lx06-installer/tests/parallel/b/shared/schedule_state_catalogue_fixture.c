#define _GNU_SOURCE
#include "schedule_state_catalogue.h"
#include "schedule-hash.h"
#include <assert.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
static int armed,injecting,mode,rootfd,parentfd,globalfd,swapped,visits;
static br_store owned;
int __real_openat(int,const char *,int,...);
int __wrap_openat(int fd,const char *name,int flags,...){
    mode_t permissions=0;if(flags&O_CREAT){va_list ap;va_start(ap,flags);permissions=(mode_t)va_arg(ap,int);va_end(ap);}
    if(armed&&!injecting)assert(!(flags&(O_CREAT|O_TRUNC|O_APPEND|O_WRONLY|O_RDWR)));
    return __real_openat(fd,name,flags,permissions);
}
ssize_t __real_write(int,const void *,size_t);
ssize_t __wrap_write(int fd,const void *data,size_t n){assert(!armed||injecting);return __real_write(fd,data,n);}
int __real_unlinkat(int,const char *,int),__real_renameat(int,const char *,int,const char *);
int __real_mkdirat(int,const char *,mode_t),__real_fsync(int),__real_flock(int,int);
int __wrap_unlinkat(int fd,const char *n,int f){assert(!armed||injecting);return __real_unlinkat(fd,n,f);}
int __wrap_renameat(int a,const char *b,int c,const char *d){assert(!armed||injecting);return __real_renameat(a,b,c,d);}
int __wrap_mkdirat(int fd,const char *n,mode_t m){assert(!armed||injecting);return __real_mkdirat(fd,n,m);}
int __wrap_fsync(int fd){assert(!armed||injecting);return __real_fsync(fd);}
int __wrap_flock(int fd,int op){
    if(armed&&!injecting){assert(fd!=globalfd&&fd!=owned.lock);assert(op==(LOCK_SH|LOCK_NB));}
    return __real_flock(fd,op);
}
static int io_read(void *p,void *data,size_t cap,size_t *n){return br_store_read(p,data,cap,n);}
static int io_write(void *p,const void *data,size_t n){return br_store_write(p,data,n);}
static int same_dir(int a,int b){struct stat x,y;return !fstat(a,&x)&&!fstat(b,&y)&&x.st_dev==y.st_dev&&x.st_ino==y.st_ino;}
static int resolve(void *p,int child,br_store **out){
    (void)p;*out=NULL;
    if(mode==12){*out=&owned;return 1;}
    if(mode!=2&&same_dir(child,owned.directory)){*out=&owned;return 1;}
    return 0;
}
static int visit(void *p,int child,int present,const br_store_observation *store,const br_schedule_observation *state){
    (void)p;visits++;
    if(present){assert(store->kind==BR_STORE_SCHEDULE&&store->framed_bytes==store->payload_bytes+24);
        assert(state->payload_bytes==store->payload_bytes);
        if(state->task_count)assert(!state->calendar_verified);
        if(!state->task_count)assert(state->history_count==1);
    }else assert(!state->script[0]&&!store->framed_bytes);
    if(mode==11)return 0;
    if(!swapped&&(mode==8||mode==9)&&same_dir(child,owned.directory)){
        injecting=1;swapped=1;
        if(mode==8){assert(renameat(parentfd,"states",parentfd,"old-root")==0&&mkdirat(parentfd,"states",0700)==0);}
        else {assert(renameat(rootfd,"slot-000",rootfd,"old-child")==0&&mkdirat(rootfd,"slot-000",0700)==0);}
        injecting=0;
    }
    return 1;
}
static void digest_states(unsigned char result[32]){
    struct eo_schedule_hash hash;assert(eo_schedule_hash_init(&hash));
    for(unsigned i=0;i<40;i++){
        char name[32];snprintf(name,sizeof name,"slot-%03u",i);
        int d=openat(rootfd,name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(d>=0);
        int fd=openat(d,"schedule.v1",O_RDONLY|O_NOFOLLOW);assert(fd>=0);
        unsigned char buffer[512];ssize_t n;
        while((n=read(fd,buffer,sizeof buffer))>0)assert(eo_schedule_hash_update(&hash,buffer,(size_t)n));
        assert(n==0&&close(fd)==0&&close(d)==0);
    }
    assert(eo_schedule_hash_done(&hash,result));
}
static void prepare(void){
    for(unsigned i=0;i<40;i++){
        char name[32],script[129],revision[65],next[65];
        snprintf(name,sizeof name,"slot-%03u",i);assert(mkdirat(rootfd,name,0700)==0);
        int d=openat(rootfd,name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(d>=0);
        br_store store;assert(br_store_open_schedule(&store,d)==0);
        br_schedule_workspace w={0};br_schedule schedule;br_schedule_record record[1];br_schedule_history history[64];
        br_schedule_task task={.id="original",.enabled=1,.announce_ttl_s=60,.grace_s=3600,.seed=17};
        task.calendar=(br_calendar){.kind=BR_CAL_DAILY,.first_minute=600,.last_minute=600};
        snprintf(script,sizeof script,"unrelated-identity-%u.sh",i);memset(revision,'a',64);revision[64]=0;memset(next,'b',64);next[64]=0;
        br_schedule_io io={.context=&store,.read=io_read,.write=io_write};
        assert(br_schedule_init_history(&schedule,io,script,revision,&task,1,record,1,history,64,&w)==1);
        if(i>=3)assert(br_schedule_reconfigure(&schedule,revision,next,NULL,0)==1);
        if(i==0){
            int32_t day;assert(br_calendar_day(2026,11,17,&day)==1);
            int64_t wall=(int64_t)day*86400000+120*60000;
            assert(br_schedule_reconciled(&schedule)==1&&br_schedule_poll(&schedule,1,wall,1234,1)==1);
            assert(br_schedule_claim(&schedule,0,1234,7,"01939000-0000-7000-8000-000000000001")==1);
            owned=store;
        }else br_store_close(&store);
        assert(close(d)==0);
    }
    assert(mkdirat(rootfd,"empty-archive",0700)==0);
}
static br_schedule_catalogue_totals original_totals(void){
    br_schedule_catalogue_totals t={.directories=41,.present=40,.absent=1};unsigned char scratch[BR_SCHEDULE_BYTES];
    for(unsigned i=0;i<40;i++){
        char name[32];snprintf(name,sizeof name,"slot-%03u",i);int d=openat(rootfd,name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(d>=0);
        br_store_observation a={0};br_schedule_observation b={0};
        assert((i?br_store_observe_at(d,BR_STORE_SCHEDULE,scratch,sizeof scratch,&a):br_store_observe_owned(&owned,scratch,sizeof scratch,&a))==1);
        assert(br_schedule_probe_bytes(scratch,a.payload_bytes,NULL,0,&b)==1);
        t.tasks+=b.task_count;t.history+=b.history_count;t.payload_bytes+=a.payload_bytes;t.framed_bytes+=a.framed_bytes;t.active+=b.active_count;t.terminal+=b.terminal_count;
        assert(close(d)==0);
    }
    assert(t.tasks==3&&t.history==37&&t.active==1&&t.terminal==0&&t.framed_bytes==t.payload_bytes+40*24);
    return t;
}
static void original_three_frames(void){
    assert(mkdirat(parentfd,"frame-checks",0700)==0);int d=openat(parentfd,"frame-checks",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(d>=0);
    unsigned char payload[]={0,1,2,3,255},scratch[64];
    for(unsigned kind=BR_STORE_SCHEDULE;kind<=BR_STORE_OWNER;kind++){
        br_store s;int rc=kind==BR_STORE_SCHEDULE?br_store_open_schedule(&s,d):kind==BR_STORE_FLOW?br_store_open_flow(&s,d):br_store_open_owner(&s,d);
        assert(rc==0&&br_store_write(&s,payload,sizeof payload)==0);br_store_observation obs={0};
        assert(br_store_observe_owned(&s,scratch,sizeof scratch,&obs)==1&&obs.kind==kind&&obs.payload_bytes==sizeof payload&&obs.framed_bytes==sizeof payload+24&&!memcmp(scratch,payload,sizeof payload));br_store_close(&s);
        assert(br_store_observe_at(d,kind,scratch,sizeof scratch,&obs)==1&&obs.framed_bytes==29);
    }
    assert(close(d)==0);
}
int main(int argc,char **argv){
    assert(argc==3);mode=atoi(argv[2]);parentfd=open(argv[1],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parentfd>=0);
    assert(mkdirat(parentfd,"states",0700)==0);rootfd=openat(parentfd,"states",O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(rootfd>=0);
    globalfd=openat(rootfd,"schedule-global.lock",O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW,0600);assert(globalfd>=0&&flock(globalfd,LOCK_EX|LOCK_NB)==0);
    prepare();original_three_frames();br_schedule_catalogue_totals expected=original_totals();
    if(mode==3){int fd=openat(owned.directory,"schedule.v1.tmp",O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0&&write(fd,"original failed temp",20)==20&&close(fd)==0);}
    if(mode==4){int fd=openat(rootfd,"unexplained",O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0&&close(fd)==0);}
    if(mode==5)assert(fchmodat(rootfd,"slot-003",0755,0)==0);
    if(mode==6)assert(symlinkat("slot-003",rootfd,"bad-link")==0);
    if(mode==7){int fd=openat(owned.directory,"schedule.v1",O_RDWR|O_NOFOLLOW);unsigned char byte;assert(fd>=0&&pread(fd,&byte,1,24)==1);byte^=1;assert(pwrite(fd,&byte,1,24)==1&&close(fd)==0);}
    if(mode==13)owned.schedule=BR_STORE_FLOW;
    if(mode==15)assert(flock(globalfd,LOCK_UN)==0);
    unsigned char before[32],after[32];digest_states(before);struct stat root_before,root_after;assert(fstat(rootfd,&root_before)==0);
    assert(lseek(rootfd,7777,SEEK_SET)==7777&&lseek(parentfd,8888,SEEK_SET)==8888);
    br_schedule_workspace workspace={0};br_schedule_catalogue_totals out;memset(&out,0xa5,sizeof out);
    unsigned char saved_workspace[sizeof workspace];
    if(mode>=17&&mode<=19){memset(workspace.bytes,0xa5,sizeof workspace.bytes);if(mode==17)workspace.busy=1;if(mode==19)memcpy(workspace.bytes,"states",7);}
    memcpy(saved_workspace,&workspace,sizeof workspace);
    br_schedule_catalogue_totals *target=mode==18?(void *)workspace.bytes:&out;
    const char *anchor=mode==14?"missing-root":mode==19?(const char *)workspace.bytes:"states";
    int expected_rc=mode==0?1:-1;
    armed=1;int rc=br_schedule_state_catalogue_observe(rootfd,parentfd,anchor,
        mode==16?-1:globalfd,mode==1?32:4096,&workspace,resolve,NULL,visit,NULL,target);armed=0;
    assert(rc==expected_rc&&lseek(rootfd,0,SEEK_CUR)==7777&&lseek(parentfd,0,SEEK_CUR)==8888);
    unsigned char zero[sizeof out];memset(zero,0,sizeof zero);
    if(rc==1)assert(!memcmp(&out,&expected,sizeof out)&&visits==41);else if(mode!=18)assert(!memcmp(&out,zero,sizeof out));
    if(mode==18)memset(&out,0,sizeof out);
    if(mode>=17&&mode<=19)assert(!memcmp(saved_workspace,&workspace,sizeof workspace));
    else {assert(!workspace.busy);for(size_t i=0;i<sizeof workspace.bytes;i++)assert(!workspace.bytes[i]);}
    if(mode==8){assert(swapped&&unlinkat(parentfd,"states",AT_REMOVEDIR)==0&&renameat(parentfd,"old-root",parentfd,"states")==0);}
    if(mode==9){assert(swapped&&unlinkat(rootfd,"slot-000",AT_REMOVEDIR)==0&&renameat(rootfd,"old-child",rootfd,"slot-000")==0);}
    digest_states(after);assert(!memcmp(before,after,32));
    assert(fstat(rootfd,&root_after)==0&&root_after.st_ino==root_before.st_ino&&root_after.st_dev==root_before.st_dev);
    if(mode!=8&&mode!=9)assert(root_after.st_mtim.tv_sec==root_before.st_mtim.tv_sec&&root_after.st_mtim.tv_nsec==root_before.st_mtim.tv_nsec&&root_after.st_ctim.tv_sec==root_before.st_ctim.tv_sec&&root_after.st_ctim.tv_nsec==root_before.st_ctim.tv_nsec);
    if(mode!=15){int probe=openat(rootfd,"schedule-global.lock",O_RDONLY|O_NOFOLLOW);assert(probe>=0&&flock(probe,LOCK_SH|LOCK_NB)==-1&&close(probe)==0);}
    if(mode==13)owned.schedule=BR_STORE_SCHEDULE;br_store_close(&owned);
    assert(close(globalfd)==0&&close(rootfd)==0&&close(parentfd)==0);
    printf("{\"mode\":%d,\"rc\":%d,\"visits_provisional\":%d,\"directories\":%zu,\"present\":%zu,\"tasks\":%zu,\"history\":%zu,\"payload_bytes\":%zu,\"framed_bytes\":%zu,\"active\":%zu,\"raw_states_unchanged\":true,\"caller_offsets_unchanged\":true,\"read_only_mutation_guards\":true,\"three_original_store_frames_checked\":true,\"runtime_authorized\":false}\n",mode,rc,visits,out.directories,out.present,out.tasks,out.history,out.payload_bytes,out.framed_bytes,out.active);
    return 0;
}
