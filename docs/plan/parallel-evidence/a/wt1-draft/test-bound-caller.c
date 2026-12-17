/* Synthetic synchronous host owner around original native/poll callers.
 * No native registration, process dispatch, audio, settings lock acquisition
 * or production lease. The provider already owns its effective cfg. */
#ifndef LX06_BOUND_CALLER_FIXTURE
#error "bound caller is fixture-only"
#endif
#include "test-bound-channel.c"
static struct bc_fixture *be_fixture;
static bound_resolve be_resolver;
static void *be_context;
static int be_calls;
#ifdef LX06_BOUND_SOURCE_FIXTURE
static int bs_dependency(const char *,uint64_t,uint64_t);
#endif
static int be_current(void *ctx,const char *script,uint64_t owner,uint64_t epoch) {
    char actual[65];
#ifdef LX06_BOUND_SOURCE_FIXTURE
    if(bs_dependency(script,owner,epoch)) return -1;
#endif
    if(bc_current(ctx,script,owner,epoch) || !lx06_scripts_allowed() ||
       !cr_official_kws_enabled() ||
       !lx06_official_marker(APPPERSIST,script) ||
       lx06_official_bind_read_at(LX06_OFFICIAL_BIND_PATH,actual,sizeof(actual))!=1 ||
       strcmp(actual,script)) return -1;
    /* While the original caller is entered, also retain its exact participant.
     * After return this remains an observation, never an owner lease. */
    return wm_active?wake_mutation_guard(wm_active,wm_gate,wm_gate_context):0;
}
static int cr_bound_handoff(const char *id) {
    struct bc_fixture *f=be_fixture;be_calls++;
    wm_check_lock();
    if(!f || f->channel || !id || strlen(id)>64) return -1;
    strcpy(f->selected,id);
    struct lx06_listen_asr a={f,bc_asr_open,bc_asr_close,bc_asr_feed,
                             bc_asr_poll,bc_asr_readers,bc_asr_speech};
    f->channel=bound_channel_resolve_open(be_resolver,be_context,id,"official","小爱同学",
        f->owner,f->epoch,be_current,f,&a,1000);
    return f->channel?0:-1;
}
int be_attach(struct bc_fixture *f,bound_resolve resolve,void *context,
              uint64_t owner,uint64_t epoch) {
    if(be_fixture || !f || f->channel) return -1;
    be_fixture=f;be_resolver=resolve;be_context=context;be_calls=0;
    f->owner=owner;f->epoch=epoch;return 0;
}
void be_detach(void) {be_fixture=NULL;be_resolver=NULL;be_context=NULL;}
int be_handoffs(void) {return be_calls;}
#ifdef BOUND_CALLER_RUNNER
#include <dirent.h>
#define BE_CHECK(v) do {if(!(v)) {fprintf(stderr,"bound caller line %d\n",__LINE__);return 1;}} while(0)
static const struct cfg *be_runner_cfg;
static int be_resolves;
static int be_runner_resolve(void *ctx,const char *id,uint64_t owner,uint64_t epoch,
                             const struct cfg **out) {
    (void)ctx;
    if(strcmp(id,"demo.sh") || owner!=3 || epoch!=4) return -1;
    be_resolves++;*out=be_runner_cfg;return 0;
}
static int be_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    BE_CHECK(argc==2);uh_first_init();int before=be_fds();
    struct cfg *c=malloc(sizeof(*c));BE_CHECK(c);
    int fd=open(argv[1],O_RDONLY|O_CLOEXEC);BE_CHECK(fd>=0);
    BE_CHECK(!decl_read_fd(fd,c));BE_CHECK(!close(fd));be_runner_cfg=c;
    for(int i=0;i<30;i++) {
        uh_init();wm_config(0,1,0,0);cr_config(0,0,0);
        struct bc_fixture *f=bc_fixture_new();BE_CHECK(f);
        BE_CHECK(!be_attach(f,be_runner_resolve,NULL,3,4));
        struct wake_mutation_call receipt;
        BE_CHECK(!cr_run(2,1,NULL,NULL,NULL,NULL,&receipt));
        BE_CHECK(receipt.entered&&receipt.result==1&&!receipt.release_failed);
        BE_CHECK(!cr_run(1,1,NULL,NULL,NULL,NULL,&receipt));
        BE_CHECK(receipt.entered&&!receipt.result&&!receipt.release_failed);
        BE_CHECK(be_handoffs()==1&&be_resolves==i+1&&f->active==1);
        BE_CHECK(!bc_final(f,"播放晴天"));
        struct lx06_listen_outcome out;
        BE_CHECK(bc_poll(f,1001,&out)==1&&out.status==LX06_LISTEN_HIT&&!f->active);
        BE_CHECK(!bc_take(f,3,4,NULL)&&bc_take(f,3,4,NULL)==-1);
        BE_CHECK(!strcmp(f->saved.script,"demo.sh")&&f->saved.match.var_count==1);
        be_detach();bc_fixture_free(f);BE_CHECK(be_fds()==before);
    }
    free(c);puts("bound caller rounds=30 native=30 poll=30 resolve=30 sink=30 fd_stable=1");return 0;
}
#endif
