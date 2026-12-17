/* Test instrumentation only. Included after the existing real-source harness.
 * Compiler/match counters observe native calls; faults cover the set's own
 * allocations. Original parser/writer memory is not included in these counts. */
#include "test-matcher-set-hooks.h"
#undef calloc
#undef free
static size_t ecs_map_calls,ecs_map_failure;
void ecs_map_fail_after(size_t n) {ecs_map_failure=n?ecs_map_calls+n:0;}
void *ecs_map_malloc(size_t n) {
    ecs_map_calls++;
    es_change(9);
    return ecs_map_calls==ecs_map_failure?NULL:malloc(n);
}
static int ecs_hook_row=-1,ecs_hook_cancel;
static unsigned ecs_steps;
void ecs_step(unsigned row) {
    ecs_steps++;
    if((int)row!=ecs_hook_row) return;
    ecs_hook_row=-1;
    if(ecs_hook_cancel) decl_expr_guard_cancel(es->window,0);
    else es_change(9);
}
void ecs_arm(int row,int mutation) {
    ecs_hook_row=row;ecs_hook_cancel=mutation==4;ecs_steps=0;
    es_config(9,mutation,0,0);
}
unsigned ecs_pattern_checks(void) {return ecs_steps;}
extern int ecs_decl_usage(struct decl_expr_guard *,struct expr_set_usage *);
extern int ecs_decl_probe(struct decl_expr_guard *,const char *,struct lx06_match_result *,int *,unsigned);
extern size_t ecs_decl_map_bytes(struct decl_expr_guard *);
int ecs_usage(struct expr_set_usage *out) {return ecs_decl_usage(es?es->window:NULL,out);}
size_t ecs_map_bytes(void) {return ecs_decl_map_bytes(es?es->window:NULL);}
void ecs_cancel(void) {if(es) decl_expr_guard_cancel(es->window,0);}
/* Read-only test probe of the already borrowed set; no reader or dispatch.
 * Never accept external captures or substitute another cfg/map. */
int ecs_probe(const char *text,struct lx06_match_result *out,int *branch,unsigned budget) {
    return ecs_decl_probe(es?es->window:NULL,text,out,branch,budget);
}
#ifdef COMPILED_SOURCE_RUNNER
int main(void) {
    uh_first_init();int before=es_fds();
    const char *raw="# LX06-PHONE-APPS: demo\n"
        "# LX06-DEMO-CTL: (播放 OR 我要听){query} => play value={query}\n"
        "# LX06-DEMO-CTL: 点播{query} => queue value={query}\nexit 2\n";
    for(int i=0;i<80;i++) {
        uh_init();es_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        assert(!es_prepare(APPPERSIST,"demo","official"));
        /* The refactored original synchronous mapper retains its signature
         * and behavior too. Exercise it before measuring the compiled path. */
        struct decl_table *legacy=calloc(1,sizeof(*legacy));assert(legacy);
        struct decl_expr_control compatibility={0};
        assert(!decl_compile(&es->source->effective,"demo",legacy));
        assert(!decl_expr_prepare_control(legacy,"demo.sh","我要听 A B，C！",&compatibility));
        assert(compatibility.branch==1&&!strcmp(compatibility.op,"play")&&
               !strcmp(compatibility.params[0].value,"A B，C"));
        memset(legacy,0,sizeof(*legacy));free(legacy);
        unsigned long compiles=test_compiles();
        int before_matches=es_matches;
        struct lx06_listen_outcome out;
        assert(es_poll("我要听 A B，C！",10,&out)==1&&out.branch==1);
        assert(!es_take(3,4)&&es_take(3,4)<0&&es_sinks==1&&es_matches==before_matches+1);
        assert(test_compiles()==compiles&&!es_active);
        assert(!strcmp(es_params.params[0].value,"A B，C"));
        es_release();assert(!test_live()&&es_fds()==before);
        es_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        assert(!es_prepare(APPPERSIST,"demo","local"));
        ecs_arm(0,1);
        assert(es_poll("我要听示例",10,&out)==1&&out.status==LX06_LISTEN_CANCELLED);
        assert(es_take(3,4)<0&&!es_sinks&&!es_active);
        es_release();assert(!test_live()&&es_fds()==before);
    }
    for(size_t n=1;n<=3;n++) {
        es_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        test_fail_after(n);assert(es_prepare(APPPERSIST,"demo","local")<0);
        test_fail_after(0);assert(!es_opens&&!test_live()&&es_fds()==before);
    }
    for(size_t n=1;n<=2;n++) {
        es_reset();assert(!es_prepare(APPPERSIST,"demo","local"));
        unsigned long compiles=test_compiles();
        test_fail_after(n);struct lx06_listen_outcome out;
        assert(es_poll("播放示例",10,&out)==1&&out.status==LX06_LISTEN_ASR_FAIL);
        test_fail_after(0);assert(es_take(3,4)<0&&!es_sinks&&!es_active);
        assert(test_compiles()==compiles);es_release();
        assert(!test_live()&&es_fds()==before);
    }
    for(size_t n=1;n<=2;n++) {
        es_reset();ecs_map_fail_after(n);
        assert(es_prepare(APPPERSIST,"demo","local")<0);
        ecs_map_fail_after(0);assert(!es_opens&&!test_live()&&es_fds()==before);
    }
    es_reset();puts("compiled source cycles=80 sink=80 midmatch_revoke=80 fd_stable=1");
    puts("set_build_faults=3 set_match_faults=2 rematch=0 retained_heap_final=0");return 0;
}
#endif
