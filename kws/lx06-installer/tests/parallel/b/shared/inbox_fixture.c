/* LX06_TEST_FIXTURE_ONLY: real C inbox/store, private temporary directories. */
#define _GNU_SOURCE
#include "result_inbox.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
static int sync_fail_at,sync_calls;
int __real_fsync(int);
int __wrap_fsync(int fd){if(sync_fail_at&&++sync_calls==sync_fail_at)return -1;return __real_fsync(fd);}
static int associated(void *ctx,const br_result *r){return (!ctx||*(int *)ctx==1)&&!strcmp(r->app_version,"1")&&!strcmp(r->hook_version,"1");}
static br_result result(void){br_result r={.task_id="task",.command_id="command",.app_version="1",.hook_version="1",.epoch=7,.text="完成"};return r;}
static br_result local_result(void){
    br_result r={.origin=1,.epoch=7,.command_id="01939000-0000-7000-8000-000000000001",.text="完成😀"};
    strcpy(r.local.script,"first");memset(r.local.revision,'a',64);strcpy(r.local.task,"one");r.local.serial=1;return r;
}
static int local_associated(void *ctx,const br_result *r){return (!ctx||*(int *)ctx==1)&&r->origin==1;}
static int receive(br_inbox *q,br_result *r,int audible){return br_inbox_receive(q,r,1,7,1000,1,audible,60);}
static void behavior(br_store *s){
    br_inbox *q=malloc(sizeof *q);assert(q);assert(!br_inbox_open(q,s,associated,NULL));
    br_result r=result(),out={0};assert(br_inbox_receive(q,&r,1,8,1000,1,1,60)==BR_INVALID);
    assert(br_inbox_receive(q,&r,1,7,1000,0,1,60)==BR_DEFER_CLOCK);
    assert(receive(q,&r,1)==BR_ACCEPTED);assert(br_inbox_receive(q,&r,0,9,1000,1,1,60)==BR_DUPLICATE);
    strcpy(r.text,"different");assert(receive(q,&r,1)==BR_INVALID);r=result();
    assert(!br_inbox_take(q,1000,1,0,&out));assert(!br_inbox_take(q,999,1,1,&out));
    assert(br_inbox_take(q,1000,1,1,&out)==1);assert(q->rows[0].state==BR_PLAYING);
    assert(!br_inbox_open(q,s,associated,NULL));assert(q->rows[0].state==BR_INTERRUPTED);
    assert(!br_inbox_take(q,1000,1,1,&out));assert(receive(q,&r,1)==BR_DUPLICATE);
    for(unsigned i=0;i<16;i++){snprintf(r.task_id,sizeof r.task_id,"t%u",i);assert(receive(q,&r,1)==BR_ACCEPTED);}
    strcpy(r.task_id,"overflow");assert(receive(q,&r,1)==BR_DEFER_LEDGER);
    strcpy(r.code,"quota_exhausted");assert(receive(q,&r,0)==BR_ACCEPTED_SILENT);
    assert(br_inbox_take(q,2000,1,1,&out)==1);assert(!br_inbox_finish(q,&out,BR_DONE));
    assert(!br_inbox_take(q,61000,1,1,&out));
    for(unsigned i=q->count;i<64;i++){snprintf(r.task_id,sizeof r.task_id,"s%u",i);assert(receive(q,&r,0)==BR_ACCEPTED_SILENT);}
    strcpy(r.task_id,"full");assert(receive(q,&r,0)==BR_DEFER_LEDGER);
    assert(!br_inbox_open(q,s,associated,NULL));assert(q->count==64);
    free(q);
}
static void failures(br_store *s){
    br_inbox *q=malloc(sizeof *q);assert(q);assert(!br_inbox_open(q,s,associated,NULL));br_result r=result();
    sync_calls=0;sync_fail_at=1;assert(receive(q,&r,1)==BR_IO);assert(q->count==0&&!s->poisoned);
    sync_fail_at=0;assert(receive(q,&r,1)==BR_ACCEPTED);
    strcpy(r.task_id,"ambiguous");sync_calls=0;sync_fail_at=2;
    assert(receive(q,&r,1)==BR_IO);assert(q->count==1&&s->poisoned);
    sync_fail_at=0;assert(receive(q,&r,1)==BR_IO);
    int directory=dup(s->directory);assert(directory>=0);br_store_close(s);assert(!br_store_open(s,directory));close(directory);
    assert(!br_inbox_open(q,s,associated,NULL));assert(q->count==2);
    assert(receive(q,&r,1)==BR_DUPLICATE);free(q);
}
static void corrupt(br_store *s){
    br_inbox *q=malloc(sizeof *q);assert(q);assert(!br_inbox_open(q,s,associated,NULL));br_result r=result();assert(receive(q,&r,1)==1);
    int fd=openat(s->directory,"result-inbox.v1",O_WRONLY);assert(fd>=0);assert(pwrite(fd,"X",1,20)==1);close(fd);
    assert(br_inbox_open(q,s,associated,NULL)==BR_IO);
    assert(receive(q,&r,1)==BR_IO);assert(!q->count);
    unsigned char wrong[]={5,0,0,0,0,0,0,0};assert(!br_store_write(s,wrong,sizeof wrong));
    assert(br_inbox_open(q,s,associated,NULL)==BR_INVALID);
    assert(fchmodat(s->directory,"result-inbox.v1",0644,0)==0);assert(br_store_write(s,wrong,sizeof wrong)==-1);
    free(q);
}
static void safety(br_store *s){
    br_store other;assert(br_store_open(&other,s->directory)==-1);
    assert(symlinkat("outside",s->directory,"result-inbox.v1")==0);
    char b[8];size_t n=0;assert(br_store_read(s,b,sizeof b,&n)==-1);assert(br_store_write(s,b,sizeof b)==-1);
    assert(unlinkat(s->directory,"result-inbox.v1",0)==0);
    memset(b,0,sizeof b);assert(!br_store_write(s,b,sizeof b));
    assert(linkat(s->directory,"result-inbox.v1",s->directory,"alias",0)==0);
    assert(br_store_read(s,b,sizeof b,&n)==-1);
    assert(unlinkat(s->directory,"alias",0)==0);
    assert(br_store_read(s,b,sizeof b,&n)==1&&n==sizeof b);
}
static void recovery(br_store *s){
    int allowed=1;br_inbox *q=malloc(sizeof *q);assert(q);
    assert(!br_inbox_open(q,s,associated,&allowed));br_result r=result(),out;
    assert(receive(q,&r,1)==BR_ACCEPTED);
    char b[8]={0};size_t n=100;
    assert(br_store_read(s,b,sizeof b,&n)==-1&&n==0);
    assert(br_store_write(s,b,BR_STORE_LIMIT+1)==-1);
    int fd=openat(s->directory,"result-inbox.v1.tmp",O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0);close(fd);
    int directory=dup(s->directory);assert(directory>=0);br_store_close(s);
    assert(!br_store_open(s,directory));close(directory);
    assert(faccessat(s->directory,"result-inbox.v1.tmp",F_OK,AT_SYMLINK_NOFOLLOW)==-1);
    assert(!br_inbox_open(q,s,associated,&allowed));assert(q->count==1);
    assert(!fchmod(s->directory,0755));assert(br_store_read(s,b,sizeof b,&n)==-1);
    assert(br_store_write(s,b,sizeof b)==-1);assert(!fchmod(s->directory,0700));
    allowed=0;assert(!br_inbox_take(q,1000,1,1,&out));assert(q->rows[0].state==BR_FAILED);
    free(q);
}
static void sync_codec(br_store *s){
    br_inbox *q=malloc(sizeof *q);unsigned char *bytes=malloc(BR_STORE_LIMIT),*changed=malloc(BR_STORE_LIMIT);
    assert(q&&bytes&&changed);size_t n=0;
    assert(!br_inbox_open_sync(q,s,associated,local_associated,NULL));
    br_result r=result(),v=local_result();assert(receive(q,&r,0)==BR_ACCEPTED_SILENT);
    assert(br_store_read(s,bytes,BR_STORE_LIMIT,&n)==1&&bytes[0]==1);
    size_t old_n=n;memcpy(changed,bytes,n);
    assert(!br_inbox_open_sync(q,s,associated,local_associated,NULL));
    assert(br_store_read(s,bytes,BR_STORE_LIMIT,&n)==1&&n==old_n&&!memcmp(bytes,changed,n));
    assert(br_inbox_sync_receive(q,&v,1000,1,1,60)==BR_ACCEPTED);
    assert(br_store_read(s,bytes,BR_STORE_LIMIT,&n)==1&&bytes[0]==2);
    for(size_t i=0;i<n;i++){
        assert(!br_store_write(s,bytes,i));
        assert(br_inbox_open_sync(q,s,associated,local_associated,NULL)==BR_INVALID&&q->blocked);
        memcpy(changed,bytes,n);changed[i]^=0x80;assert(!br_store_write(s,changed,n));
        int rc=br_inbox_open_sync(q,s,associated,local_associated,NULL);
        assert(rc==0||(rc==BR_INVALID&&q->blocked));
    }
    assert(!br_store_write(s,bytes,n));assert(!br_inbox_open_sync(q,s,associated,local_associated,NULL));
    assert(q->count==2&&q->rows[0].result.origin==0&&q->rows[1].result.origin==1);
    assert(br_result_valid(&q->rows[0].result)&&!br_result_valid(&q->rows[1].result));
    assert(!q->rows[1].result.task_id[0]&&!q->rows[1].result.app_version[0]&&!q->rows[1].result.hook_version[0]);
    br_result identity=v;identity.text[0]=0;
    assert(br_inbox_sync_receipt(q,&identity,1)==1&&br_inbox_sync_receipt(q,&identity,0)==BR_INVALID);
    identity.epoch++;assert(br_inbox_sync_receipt(q,&identity,1)==BR_INVALID);
    assert(br_inbox_sync_receive(q,&v,1000,1,0,60)==BR_INVALID);
    free(changed);free(bytes);free(q);
}
static void sync_capacity(br_store *s){
    br_inbox *q=malloc(sizeof *q);assert(q);assert(!br_inbox_open_sync(q,s,associated,local_associated,NULL));
    br_result r=result(),v=local_result();
    for(unsigned i=0;i<16;i++){snprintf(r.task_id,sizeof r.task_id,"t%u",i);assert(receive(q,&r,1)==BR_ACCEPTED);}
    assert(br_inbox_sync_receive(q,&v,1000,1,1,60)==BR_DEFER_LEDGER);
    assert(br_inbox_sync_receive(q,&v,1000,1,0,60)==BR_ACCEPTED_SILENT);
    v.local.serial++;v.text[0]=0;assert(br_inbox_sync_receive(q,&v,1000,1,1,60)==BR_ACCEPTED_SILENT);
    for(unsigned i=q->count;i<64;i++){v.local.serial++;assert(br_inbox_sync_receive(q,&v,1000,1,0,60)==BR_ACCEPTED_SILENT);}
    v.local.serial++;assert(br_inbox_sync_receive(q,&v,1000,1,0,60)==BR_DEFER_LEDGER);
    assert(!br_inbox_open_sync(q,s,associated,local_associated,NULL)&&q->count==64);
    free(q);
}
static void sync_expired_receipt(br_store *s){
    br_inbox *q=malloc(sizeof *q);assert(q);assert(!br_inbox_open_sync(q,s,associated,local_associated,NULL));
    br_result v=local_result();assert(br_inbox_sync_receive(q,&v,1000,1,0,60)==BR_ACCEPTED_SILENT);
    br_result id=v;id.text[0]=0;assert(br_inbox_sync_receipt(q,&id,0)==1);
    br_result r=result();assert(br_inbox_receive(q,&r,1,7,86401000,1,0,60)==BR_ACCEPTED_SILENT);
    assert(br_inbox_sync_receipt(q,&id,0)==0);free(q);
}
int main(int argc,char **argv){
    assert(argc==3);int dir=open(argv[1],O_DIRECTORY|O_RDONLY);assert(dir>=0);br_store s;assert(!br_store_open(&s,dir));close(dir);
    if(!strcmp(argv[2],"behavior"))behavior(&s);
    else if(!strcmp(argv[2],"failures"))failures(&s);
    else if(!strcmp(argv[2],"corrupt"))corrupt(&s);
    else if(!strcmp(argv[2],"safety"))safety(&s);
    else if(!strcmp(argv[2],"recovery"))recovery(&s);
    else if(!strcmp(argv[2],"sync-codec"))sync_codec(&s);
    else if(!strcmp(argv[2],"sync-capacity"))sync_capacity(&s);
    else if(!strcmp(argv[2],"sync-expired-receipt"))sync_expired_receipt(&s);
    else assert(0);
    br_store_close(&s);return 0;
}
