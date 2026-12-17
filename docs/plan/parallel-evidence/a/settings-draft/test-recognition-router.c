/* Synthetic registry/event owner and sink; real TMP scripts/records/flock. */
static int rr_fail_at,rr_allocations;
static void *rr_calloc(size_t n,size_t m) {return ++rr_allocations==rr_fail_at?NULL:calloc(n,m);}
#define calloc rr_calloc
#include "recognition-router.inc"
#undef calloc
static struct rec_router *rr;
static int rr_valid=1,rr_available=1,rr_reenter,rr_nested,rr_cancel_ready,rr_mutate_later;
static int rr_mutate_inputs;
static struct rec_route_input *rr_borrowed;
static struct rec_result rr_result;
static struct wt1_dispatch rr_saved;
static int rr_gate(void *ctx,uint64_t owner,uint64_t epoch) {
    (void)ctx;
    if(rr_borrowed&&rr_mutate_inputs) {
        rr_mutate_inputs=0;rr_borrowed[1].script="missing.sh";
    }
    if(rr&&rr_reenter==1) {
        rr_reenter=0;struct rec_result out;
        rr_nested=rec_router_final(rr,"nested",&out);
    }
    return !rr_valid||owner!=3||epoch!=4;
}
static int rr_script_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    (void)ctx;(void)name;es_change(7);
    if(rr_mutate_later&&!strcmp(name,"other.sh")) {
        rr_mutate_later=0;es_write(APPPERSIST "/demo.sh","# mutation\n",O_APPEND);
    }
    return !es_valid||owner!=3||epoch!=4;
}
static int rr_ready(void *ctx,int scope,const struct rec_channel *ch) {
    (void)ctx;(void)scope;(void)ch;
    if(rr&&rr_cancel_ready) {rr_cancel_ready=0;rec_router_cancel(rr);}
    if(rw_policy_event) {es_event=9;es_change(9);rw_policy_event=0;}
    return rr_available;
}
struct rr_request {int fd;const char *path;const char **names;size_t count;};
static int rr_capture(void *scope,void *ctx) {
    struct rr_request *q=ctx;struct rec_route_input inputs[REC_ROUTER_SCRIPTS];
    for(size_t i=0;i<q->count&&i<REC_ROUTER_SCRIPTS;i++)
        inputs[i]=(struct rec_route_input){q->names[i],NULL};
    rr_borrowed=q->count==2?inputs:NULL;
    rr=rec_router_open(scope,q->fd,q->path,inputs,q->count,3,4,es_review,NULL,
        rr_gate,rr_script_current,NULL,rw_resolve_prompt,rr_ready,"fixture_rec");
    rr_borrowed=NULL;
    return rr?0:-1;
}
int rr_prepare(const char *path,const char **names,size_t count) {
    if(rr||wm_active)return -1;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;
    if(fd<0)return -1;
    struct rr_request q={fd,path,names,count};
    int rc=ctl_writer_run(rr_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
void rr_release(void) {rec_router_close(rr);rr=NULL;}
void rr_reset(void) {
    rr_release();rw_reset();rr_valid=rr_available=1;
    rr_fail_at=rr_allocations=rr_reenter=rr_nested=rr_cancel_ready=rr_mutate_later=0;
    rr_mutate_inputs=0;rr_borrowed=NULL;
    memset(&rr_saved,0,sizeof(rr_saved));memset(&rr_result,0,sizeof(rr_result));
}
int rr_final(const char *text) {return rec_router_final(rr,text,&rr_result);}
void rr_result_copy(struct rec_result *out) {*out=rr_result;}
void rr_saved_copy(struct wt1_dispatch *out) {*out=rr_saved;}
static int rr_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;es_sinks++;rr_saved=*d;
    if(rr_reenter==2) {
        rr_reenter=0;rr_nested=rec_router_take(rr,3,4,rr_sink,NULL);rec_router_cancel(rr);
    }
    return es_sink_rc;
}
int rr_take(uint64_t owner,uint64_t epoch) {return rec_router_take(rr,owner,epoch,rr_sink,NULL);}
void rr_option(int kind,int value) {
    if(kind==0)rr_valid=value;
    else if(kind==1)rr_available=value;
    else if(kind==2) {rr_fail_at=value;rr_allocations=0;}
    else if(kind==3)rr_reenter=value;
    else if(kind==4)rr_cancel_ready=value;
    else if(kind==5)rr_mutate_later=value;
    else if(kind==6)rec_router_cancel(rr);
    else if(kind==7)rr_mutate_inputs=value;
}
int rr_stat(int n) {
    int v[]={rr?rr->status:-1,rr?rr->target:-1,rr?rr->branch:-1,rr_nested,rr_allocations};
    return n<0||n>=5?-1:v[n];
}
#ifdef REC_ROUTER_RUNNER
static int rr_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=rr_fds();
    const char *names[]={"demo.sh","other.sh"};
    const char *raw="# 小爱通道唤醒词: 固定,(播放 OR 点播){query}\nexit 2\n";
    for(int i=0;i<60;i++) {
        uh_init();rr_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        es_write(APPPERSIST "/other.sh","# 小爱通道唤醒词: 其它\nexit 2\n",O_CREAT|O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
        assert(!rr_prepare(APPPERSIST,names,2));assert(!rr_final("点播 A B，C！"));
        assert(rr_result.status==REC_DETERMINISTIC&&rr_result.branch==1&&rr_result.match.index==1);
        assert(!rr_take(3,4)&&rr_take(3,4)<0&&es_sinks==1&&es_matches==1);
        assert(!strcmp(rr_saved.script,"demo.sh")&&!strcmp(rr_saved.match.vars[0].value,"A B，C"));
        rr_release();assert(rr_fds()==before);
        rr_reset();assert(!rr_prepare(APPPERSIST,names,2));assert(!rr_final("固定"));
        rr_option(5,1);assert(rr_take(3,4)<0&&!es_sinks);rr_release();assert(rr_fds()==before);
    }
    rr_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
    assert(!rr_prepare(APPPERSIST,names,2));assert(!rr_final("固定"));
    int count=rr_allocations;rr_release();
    for(int i=1;i<=count;i++) {
        rr_reset();rr_option(2,i);
        int rc=rr_prepare(APPPERSIST,names,2);if(!rc)rc=rr_final("固定");
        assert(rc<0&&rr_take(3,4)<0&&!es_sinks);
        rr_release();assert(rr_fds()==before);
    }
    assert(!es_active&&!es_opens&&!es_closes);rr_reset();
    puts("official finals=60 sink=60 revoke=60 fd_stable=1 no_ASR=1");
    puts("router TU allocation failures refused; FD stable");return 0;
}
#endif
