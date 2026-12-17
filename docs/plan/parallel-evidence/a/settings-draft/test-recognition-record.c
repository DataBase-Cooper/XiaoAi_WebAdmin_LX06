/* Original helper/store + previous recognition fixture; no product entry. */
#define main rr_original_helper_main
#include "script-settings.c"
#undef main
#include "test-recognition-policy.c"
static int rr_fail_at,rr_allocations;
static void *rr_malloc(size_t n) {return ++rr_allocations==rr_fail_at?NULL:malloc(n);}
static void *rr_calloc(size_t n,size_t m) {return ++rr_allocations==rr_fail_at?NULL:calloc(n,m);}
#define malloc rr_malloc
#define calloc rr_calloc
#include "recognition-record.inc"
#undef malloc
#undef calloc
static int rr_available=1,rr_prompt_mode,rr_resolves,rr_checks;
static int rr_ready(void *ctx,int scope,const struct rec_channel *ch) {
    (void)ctx;(void)scope;(void)ch;rr_checks++;return rr_available;
}
static int rr_resolve(void *ctx,int scope,const char *connection,const char *override,char out[CFG_BYTES+1]) {
    (void)ctx;(void)scope;rr_resolves++;
    if(strcmp(connection,"example")||rr_prompt_mode==1) return -1;
    if(rr_prompt_mode==2) { memset(out,'x',CFG_BYTES+1);return 0; }
    if(rr_prompt_mode==3) {strcpy(out," ");return 0;}
    if(rr_prompt_mode==4) {out[0]=(char)0xff;out[1]=0;return 0;}
    strcpy(out,rec_content(override)?override:"Connection default");return 0;
}
void rr_config(int available,int prompt,int failure) {
    rr_available=available;rr_prompt_mode=prompt;rr_fail_at=failure;
    rr_resolves=rr_checks=rr_allocations=0;rec_test_reset(0);
}
int rr_stat(int n) {int v[]={rr_resolves,rr_checks,rr_allocations};return n<0||n>2?-1:v[n];}
int rr_load(const struct cfg *c,const char *record,struct rec_record **out) {
    return rec_record_open(c,record,"fixture_rec","demo",rr_resolve,rr_ready,NULL,out);
}
int rr_reload(const struct cfg *defaults,struct rec_record **out) {
    int dir=cfg_store_open(0);if(dir<0)return -1;
    char record[CFG_BYTES+1];int rc=cfg_store_read(dir,"demo.sh",record);
    close(dir);
    if(rc>=0)rc=rr_load(defaults,record,out);
    memset(record,0,sizeof(record));return rc;
}
void rr_close(struct rec_record *r) {rec_record_close(r);}
int rr_view(const struct rec_record *r,struct rec_settings *s,struct rec_effective *e) {
    if(!r||!s||!e)return -1;
    *s=r->settings;*e=r->effective;return 0;
}
int rr_match(const struct rec_record *r,int scope,const char *text,struct rec_result *out) {
    return rec_match(&r->table,&r->settings,rr_ready,NULL,scope,"demo.sh",text,out);
}
int rr_merge(const struct cfg *c,const char *current,const char *policy,char *out) {
    return rec_record_merge(c,current,"fixture_rec","demo",policy,rr_resolve,rr_ready,NULL,out);
}
struct rr_edit {const struct cfg *defaults;const char *policy;int deny;};
static int rr_edit(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct rr_edit *e=ctx;return rr_merge(e->defaults,current,e->policy,next);
}
static int rr_guard(void *ctx) {return ((struct rr_edit *)ctx)->deny;}
int rr_save(const struct cfg *defaults,const char *policy,int deny) {
    int dir=cfg_store_open(0);if(dir<0)return -1;
    int lock=openat(dir,".lock",O_WRONLY|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);
    struct rr_edit e={defaults,policy,deny};
    int rc=lock<0?-1:cfg_store_guarded_locked(dir,lock,"demo.sh",rr_edit,rr_guard,&e);
    if(lock>=0)close(lock);
    close(dir);return rc;
}
#ifdef REC_RECORD_RUNNER
#include <assert.h>
#include <dirent.h>
static int rr_fds(void) {DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;assert(!closedir(d));return n;}
int main(void) {
    struct cfg *c=malloc(sizeof(*c));assert(c);
    const char *header="# LX06-PHONE-APPS: demo\n# 小爱通道唤醒词: 暂停,播放{query}\n"
        "# LX06-LOCAL-CHANNEL: 暂停|播放{query}\n# LX06-DEMO-CTL: 暂停 => pause\n"
        "# LX06-DEMO-CTL: 播放{query} => play value={query}\n";
    assert(!cfg_parse(header,strlen(header),c));int initial=rr_fds();
    const char *policy="{\"recognition\":{\"fixed_enabled\":false},\"channels\":{\"local\":{\"mode\":\"off\",\"wake_dispatch\":\"listen\"}}}";
    char *next=malloc(CFG_BYTES+1);assert(next);
    for(int loop=0;loop<100;loop++) {
        rr_config(1,0,0);assert(!rr_merge(c,"{\"opaque\":\"fixture_private\"}",policy,next));
        struct rec_record *r=NULL;assert(!rr_load(c,next,&r));
        assert(!r->settings.fixed_enabled&&r->effective.local_mode==REC_OFF&&r->effective.wake_dispatch==REC_DIRECT);
        struct rec_result result;assert(!rr_match(r,DECL_OFFICIAL,"播放 A B，C！",&result));
        assert(result.status==REC_DETERMINISTIC&&result.match.index==1&&!strcmp(result.match.vars[0].value,"A B，C"));
        rr_close(r);assert(rr_fds()==initial);
        rr_config(1,0,0);assert(!rr_load(c,next,&r));int allocations=rr_allocations;rr_close(r);
        for(int i=1;i<=allocations;i++) {
            rr_config(1,0,i);r=(void *)(uintptr_t)1;
            assert(rr_load(c,next,&r)==CFG_CAPACITY&&r==(void *)(uintptr_t)1);
        }
        rr_config(1,0,0);assert(!rr_merge(c,"{}",policy,next));allocations=rr_allocations;
        for(int i=1;i<=allocations;i++) {
            memset(next,0x5a,CFG_BYTES+1);rr_config(1,0,i);
            assert(rr_merge(c,"{}",policy,next)==CFG_CAPACITY);
            for(size_t j=0;j<CFG_BYTES+1;j++)assert(next[j]==0x5a);
        }
    }
    rr_config(1,0,0);free(next);free(c);assert(rr_fds()==initial);
    puts("100 record cycles; same cfg/CTL/matcher; atomic allocation refusal; FD stable");return 0;
}
#endif
