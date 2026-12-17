/* Private synthetic host: retain settings BEFORE invoking original wake. */
#ifndef LX06_BOUND_SOURCE_FIXTURE
#error "bound settings source tests are fixture-only"
#endif
#include "ctl-bound-source.inc"
static struct bound_source *bs_source;
static int bs_review_result,bs_reviews;
static int bs_review(const struct cfg *cfg,void *context) {
    (void)context;
    bs_reviews++;
    if(!cfg_value(cfg,"LX06-OFFICIALWAKEUP")) return -1;
    if(bs_review_result==2) {
        int fd=open(APPPERSIST "/demo.sh",O_WRONLY|O_APPEND|O_CLOEXEC);
        if(fd<0) return -1;
        int rc=write(fd,"# changed in review\n",20)==20?0:-1;
        close(fd);return rc;
    }
    return bs_review_result;
}
void bs_review_config(int result) {bs_review_result=result;bs_reviews=0;}
int bs_review_count(void) {return bs_reviews;}
static int bs_dependency(const char *id,uint64_t owner,uint64_t epoch) {
    return bound_source_current(bs_source,id,owner,epoch);
}
struct bs_request {int scripts;const char *path,*name;uint64_t owner,epoch;};
static int bs_capture(void *scope,void *ctx) {
    struct bs_request *q=ctx;
    bs_source=bound_source_acquire(scope,q->scripts,q->path,q->name,q->owner,q->epoch,bs_review,NULL);
    return bs_source?0:-1;
}
int bs_prepare(const char *path,const char *name,uint64_t owner,uint64_t epoch) {
    if(bs_source||wm_active) return -1; /* never reverse wake -> settings */
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;
    if(fd<0) return -1;
    struct bs_request q={fd,path,name,owner,epoch};
    int rc=ctl_writer_run(bs_capture,&q,NULL,NULL,&result);close(fd);
    return rc?rc:result;
}
int bs_attach(struct bc_fixture *f) {
    return !bs_source?-1:be_attach(f,bound_source_resolve,bs_source,bs_source->owner,bs_source->epoch);
}
int bs_current(void) {
    return !bs_source?-1:bs_dependency(bs_source->script->name,bs_source->owner,bs_source->epoch);
}
int bs_identity(const char *name,uint64_t owner,uint64_t epoch) {
    return bs_dependency(name,owner,epoch);
}
void bs_release(void) {
    /* Close the window BEFORE the cfg/lock/roots it consults disappear. */
    if(be_fixture) bc_retire(be_fixture);
    be_detach();bound_source_release(bs_source);bs_source=NULL;
}
#ifdef BOUND_SOURCE_RUNNER
#include <dirent.h>
#define BS_CHECK(v) do {if(!(v)) {fprintf(stderr,"bound source line %d\n",__LINE__);return 1;}} while(0)
static int bs_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(void) {
    uh_first_init();int before=bs_fds();
    for(int i=0;i<30;i++) {
        uh_init();wm_config(0,1,0,0);cr_config(0,0,0);
        int fd=open(APPPERSIST "/demo.sh",O_WRONLY|O_TRUNC|O_CLOEXEC);BS_CHECK(fd>=0);
        const char *raw="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n";
        BS_CHECK(write(fd,raw,strlen(raw))==(ssize_t)strlen(raw));BS_CHECK(!close(fd));
        BS_CHECK(!bs_prepare(APPPERSIST,"demo.sh",3,4));
        struct bc_fixture *f=bc_fixture_new();BS_CHECK(f&&!bs_attach(f));
        struct wake_mutation_call receipt;
        BS_CHECK(!cr_run(2,1,NULL,NULL,NULL,NULL,&receipt)&&receipt.entered&&receipt.result==1);
        BS_CHECK(!cr_run(1,1,NULL,NULL,NULL,NULL,&receipt)&&receipt.entered&&!receipt.result);
        BS_CHECK(be_handoffs()==1&&f->active==1&&!bs_current());
        BS_CHECK(!bc_final(f,"播放晴天"));struct lx06_listen_outcome out;
        BS_CHECK(bc_poll(f,1001,&out)==1&&out.status==LX06_LISTEN_HIT);
        BS_CHECK(!bc_take(f,3,4,NULL)&&bc_take(f,3,4,NULL)==-1);
        bs_release();bc_fixture_free(f);BS_CHECK(bs_fds()==before);
    }
    puts("bound source rounds=30 native=30 poll=30 sink=30 fd_stable=1");return 0;
}
#endif
