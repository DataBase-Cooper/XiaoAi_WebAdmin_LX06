/* One existing parser/matcher fixture; synthetic model availability only. */
#define lx06_expr_template_match rec_original_match
#include "test-declaration-reader.c"
#undef lx06_expr_template_match
static int rec_match_calls, rec_fault, rec_allocations;
static void *rec_malloc(size_t n) {
    if(++rec_allocations==rec_fault) return NULL;
    return malloc(n);
}
static void *rec_calloc(size_t n,size_t m) {
    if(++rec_allocations==rec_fault) return NULL;
    return calloc(n,m);
}
int rec_test_calls(void) { return rec_match_calls; }
void rec_test_reset(int at) { rec_match_calls=rec_allocations=0; rec_fault=at; }
int lx06_expr_template_match(const char *text,const struct lx06_match_candidate *c,
                             int n,struct lx06_match_result *out,int *b,unsigned budget) {
    rec_match_calls++;
    return rec_original_match(text,c,n,out,b,budget);
}
#define malloc rec_malloc
#define calloc rec_calloc
#include "recognition-policy.inc"
#undef malloc
#undef calloc
#ifdef REC_RUNNER
#include <assert.h>
#include <dirent.h>
static int fd_count(void) {
    DIR *d=opendir("/proc/self/fd"); assert(d);
    int n=0; while(readdir(d)) n++;
    assert(!closedir(d)); return n;
}
static int ready(void *ctx,int scope,const struct rec_channel *ch) {
    (void)scope; (void)ch; return *(int *)ctx;
}
int main(void) {
    const char *header="# LX06-PHONE-APPS: demo\n"
        "# 小爱通道唤醒词: 暂停,(播放 OR 我要听){query}\n"
        "# LX06-LOCAL-CHANNEL: 暂停|(播放 OR 我要听){query}\n"
        "# LX06-DEMO-PLAY-TPL: 暂停|(播放 OR 我要听){query}\n"
        "# LX06-DEMO-CTL: 暂停 => pause\n"
        "# LX06-DEMO-CTL: (播放 OR 我要听){query} => play value={query}\n";
    struct cfg *c=malloc(sizeof(*c)); struct decl_table *t=malloc(sizeof(*t));
    assert(c && t && !cfg_parse(header,strlen(header),c) && !decl_compile(c,"demo",t));
    int initial=fd_count(), model=1;
    for(int loop=0;loop<100;loop++) {
        for(int mask=1;mask<8;mask++) {
            struct rec_settings s; rec_defaults(&s); s.channels_present=1;
            s.fixed_enabled=!!(mask&1); s.regex_enabled=!!(mask&2); s.model_enabled=!!(mask&4);
            s.official.mode=mask==4?REC_MODEL:REC_REGEX;
            s.official.connection_id="example"; s.official.prompt="Example prompt";
            s.local.mode=REC_OFF; s.local.wake_dispatch=REC_LISTEN;
            struct rec_effective e; assert(!rec_validate(t,&s,ready,&model,&e));
            assert(e.paths[DECL_LOCAL]==0 && e.wake_dispatch==REC_DIRECT);
            struct rec_result r;
            rec_test_reset(0);
            assert(!rec_match(t,&s,ready,&model,DECL_CTL,"demo.sh","暂停",&r));
            assert(r.status==((mask&1)?REC_DETERMINISTIC:
                                  (mask&4)?REC_MODEL_PENDING:REC_UNRECOGNIZED));
            assert(rec_match_calls==((mask&3)?1:0));
            assert(!rec_match(t,&s,ready,&model,DECL_CTL,"demo.sh","我要听 A B，C！",&r));
            assert(r.status==((mask&2)?REC_DETERMINISTIC:
                                  (mask&4)?REC_MODEL_PENDING:REC_UNRECOGNIZED));
            if(mask&2) assert(r.match.index==1 && r.branch==1 &&
                              !strcmp(r.match.vars[0].value,"A B，C"));
            assert(fd_count()==initial);
        }
        struct rec_settings s; rec_defaults(&s);
        struct rec_effective e;
        struct rec_result r, saved; memset(&saved,0x5a,sizeof(saved));
        /* All allocation sites belonging to this new TU, before matcher. */
        rec_test_reset(0); assert(!rec_match(t,&s,NULL,NULL,DECL_CTL,"demo.sh","暂停",&r));
        int allocations=rec_allocations;
        for(int fault_at=1;fault_at<=allocations;fault_at++) {
            r=saved; rec_test_reset(fault_at);
            assert(rec_match(t,&s,NULL,NULL,DECL_CTL,"demo.sh","暂停",&r)==CFG_CAPACITY);
            assert(!memcmp(&r,&saved,sizeof(r)));
        }
        rec_test_reset(0); s.channels_present=1; s.official.mode=REC_MODEL;
        s.official.connection_id="example"; s.official.prompt="Example prompt";
        s.model_enabled=1; model=0;
        memset(&e,0x5a,sizeof(e)); struct rec_effective before=e;
        assert(rec_validate(t,&s,ready,&model,&e)==CFG_INVALID && !memcmp(&e,&before,sizeof(e)));
        model=1; assert(!rec_validate(t,&s,ready,&model,&e));
        assert(e.paths[0]==(REC_FIXED_PATH|REC_MODEL_PATH));
    }
    free(t); free(c); assert(fd_count()==initial);
    puts("100 policy cycles; 700 nonempty combinations; original indices/B; allocation failures; FD stable");
    return 0;
}
#endif
