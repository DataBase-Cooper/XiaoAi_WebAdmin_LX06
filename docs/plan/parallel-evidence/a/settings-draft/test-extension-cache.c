/* HOST ONLY. Faults affect the new private child, never the admitted cache. */
#ifndef LX06_RECOGNITION_EXTENSION_CACHE_FIXTURE
#error "extension cache test is fixture-only"
#endif
static int rxct_fault,rxct_writes;
static ssize_t rxct_write(int fd,const void *bytes,size_t n) {
    rxct_writes++;
    if(rxct_fault==1) {errno=ENOSPC;return -1;}
    if(rxct_fault==2&&rxct_writes>1) {errno=ENOSPC;return -1;}
    if(rxct_fault==3&&n>1) n/=2;
    if(rxct_fault==6&&n>1) n=1;
    return write(fd,bytes,n);
}
static int rxct_rename(int from,const char *name,int to,const char *dest) {
    if(rxct_fault==4) {errno=EIO;return -1;}
    return renameat(from,name,to,dest);
}
static int rxct_chown(int fd,uid_t uid,gid_t gid) {
    if(rxct_fault==5) {errno=EPERM;return -1;}
    return fchown(fd,uid,gid);
}
#include "cache-scope.generated.h"
int rxct_consume(const struct rec_extension_running *running,rec_extension_cache_observer observe,
        void *ctx,struct rec_extension_cache_receipt *receipt) {
    return rec_extension_cache_consume(running,observe,ctx,receipt);
}
int rxct_current(const struct rec_extension_cache *view) {return rxc_current(view);}
int rxct_active(void) {return !!rxc_active;}
void rxct_config(int fault) {assert(!rxc_active);rxct_fault=fault;rxct_writes=0;}
#ifdef REC_EXTENSION_EXCHANGE_RUNNER
extern int rxb_config(int64_t,unsigned);
static int rxct_native(const struct rec_extension_cache *v,void *ctx) {
    (void)ctx;struct stat st;
    assert(!v->current(v)&&v->fd>=0&&v->length>0);
    assert(!fstat(v->fd,&st)&&st.st_uid==v->running->job->uid&&st.st_gid==st.st_uid);
    assert(!fstat(v->dir,&st)&&st.st_uid==0&&(st.st_mode&07777)==0700);
    assert(faccessat(v->running->launch->state->input->dir,"input.json",F_OK,0)<0&&errno==ENOENT);
    puts("uid_cache_staged=1 source_unchanged=1 input_published=0");return 0;
}
static void rxct_native_stage(const struct rec_extension_running *v) {
    static unsigned attempts;
    int fault=(int)(attempts++%6),success=fault==0||fault==3;
    struct rec_extension_cache_receipt r={0};rxct_config(fault);
    int rc=rec_extension_cache_consume(v,rxct_native,NULL,&r);
    assert((success?rc==0:rc<0)&&r.attempted&&r.created&&r.prepared==success&&
        r.entered==success&&!r.cleanup_failed);
    rxct_config(0);
    printf("uid_cache_native_fault=%d success=%d cleanup_failed=0\n",fault,success);
}
#endif
