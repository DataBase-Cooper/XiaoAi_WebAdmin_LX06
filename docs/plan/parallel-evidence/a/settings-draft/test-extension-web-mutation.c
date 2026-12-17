/* Real original managed writer; synthetic records and mandatory owner only. */
#include <assert.h>
#include "web-mutation-samples.generated.h"
static void (*rkw_event)(int);
static int rkw_save_fault;
void rkw_test_event(void (*callback)(int)) {rkw_event=callback;}
int __wrap_fsync(int fd) {
    int rc=rkw_previous_fsync(fd);
    if(rkw_event) rkw_event(fd);
    struct stat st;assert(!fstat(fd,&st));
    if(rka_active&&((rkw_save_fault==1&&S_ISREG(st.st_mode))||
                   (rkw_save_fault==2&&S_ISDIR(st.st_mode)))) {errno=EIO;return -1;}
    return rc;
}
int rkw_test_save(const char *raw,size_t n,int injected,struct rka_receipt *out) {
    rkw_save_fault=injected;int rc=rkw_save(raw,n,out);rkw_save_fault=0;return rc;
}
int rkw_test_active(void) {return !!rkw_active+!!rhn_active+!!rkm_active+!!rka_active+!!web_active;}
int rkw_test_current(void) {return rkw_current();}
int rkw_test_pending(int version,char out[CFG_BYTES+1]) {
    struct rkd_intent intent;rki_test_sample(&intent);
    if(version==1) return rki_encode(&intent,out);
    struct rkj_record record={.intent=intent};rkj_test_sample_job(&intent,&record.job);
    return rkj_encode(&record,out);
}
#ifdef RKW_NATIVE
static void rkw_native_file(const char *name,const char *raw) {
    int dir=cfg_store_open(0);assert(dir>=0);
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);
    assert(fd>=0&&write(fd,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(fd)&&!close(dir));
}
static int rkw_native_owner(void *ctx) {(void)ctx;return 0;}
static int rkw_native_review(void *scope,int op,const char *name,
        const unsigned char *raw,size_t n,void *ctx) {
    (void)ctx;struct rka_receipt r={0};
    const char *next="{\"model\":\"new\",\"opaque\":\"kept\"}";
    assert(!rkw_save(next,strlen(next),&r)&&r.advanced&&!rkw_current());
    return web_test_review(scope,op,name,raw,n,NULL);
}
static int rkw_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    const unsigned char raw[]="#!/bin/sh\nexit 2\n";
    char pending[CFG_BYTES+1],record[CFG_BYTES+1];
    int cycles=0,before=rkw_fds();
    for(int i=0;i<60;i++) {
        rkw_native_file("cycle.sh.json","{\"model\":\"old\",\"opaque\":\"kept\"}");
        rkw_native_file("orphan.json","{}");
        for(int op=1;op<=2;op++) {
            int result=777;web_test_fault(0);
            assert(!web_writer_run(op,"cycle.sh",op==1?raw:NULL,op==1?sizeof(raw)-1:0,
                rkw_native_review,NULL,rkw_native_owner,NULL,&result)&&!result&&!rkw_test_active());
            assert(!web_test_lock_errors()&&rkw_fds()==before);cycles++;
        }
        for(int version=1;version<=3;version++) {
            if(version<3) {
                assert(!rkw_test_pending(version,pending));
                assert(snprintf(record,sizeof(record),"{\"lx06_extension_intent_v1\":\"%s\"}",pending)>0);
            } else strcpy(record,"{\"lx06_extension_intent_v1\":\"bad\"}");
            rkw_native_file("orphan.json",record);
            int result=777;assert(!web_writer_run(1,"cycle.sh",raw,sizeof(raw)-1,
                rkw_native_review,NULL,rkw_native_owner,NULL,&result)&&result==-1);
            assert(!rkw_test_active()&&rkw_fds()==before);cycles++;
        }
    }
    puts("web_mutation_native cycles=300 same_lock=1 exact_advance=1 pending_refused=1 fd_stable=1");
    return 0;
}
#endif
