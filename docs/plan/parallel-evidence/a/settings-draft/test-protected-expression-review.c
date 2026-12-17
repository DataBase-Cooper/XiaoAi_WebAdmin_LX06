#include "test-expression-review.c"
static int gpr_fault,gpr_allocations;
static void *gpr_calloc(size_t n,size_t size) {
    return ++gpr_allocations==gpr_fault?NULL:calloc(n,size);
}
#define calloc gpr_calloc
#include "protected-expression-review.inc"
#undef calloc
void gpr_test_fault(int n) {gpr_allocations=0;gpr_fault=n;}
#ifdef PROTECTED_EXPRESSION_REVIEW_RUNNER
#include <assert.h>
int main(void) {
    for(int loop=0;loop<160;loop++) {
        struct gpr_hit h,old;
        memset(&h,0x5a,sizeof(h));old=h;
        gpr_test_fault(1);
        assert(gpr_resolve("小爱同学 OR 测试甲","小爱同学",EXPR_MATCH_STEPS,&h)==EXPR_CAPACITY);
        assert(!memcmp(&h,&old,sizeof(h)));
        gpr_test_fault(0);
        assert(!gpr_resolve("测试甲 OR 小爱同学","小爱同学",EXPR_MATCH_STEPS,&h));
        assert(h.kind==LX06_MATCH_TEMPLATE&&h.branch==1&&!h.variables);
        assert(!gpr_resolve("小{a} AND 小爱{b}","小爱同学",EXPR_MATCH_STEPS,&h));
        assert(h.kind==LX06_MATCH_TEMPLATE&&h.branch==0&&h.variables==2);
        old=h;
        assert(gpr_resolve("小{a} AND 小爱{b}","小爱同学",1,&h)==EXPR_CAPACITY);
        assert(!memcmp(&h,&old,sizeof(h)));
        assert(gpr_resolve("小爱同学 OR 订{names*}","小爱同学",EXPR_MATCH_STEPS,&h)==EXPR_LIST_PENDING);
        assert(!memcmp(&h,&old,sizeof(h)));
        assert(gpr_resolve("bad{","小爱同学",EXPR_MATCH_STEPS,&h)==EXPR_INVALID);
        assert(!memcmp(&h,&old,sizeof(h)));
        assert(!gpr_resolve("小{a} AND 大{b}","小爱同学",EXPR_MATCH_STEPS,&h));
        assert(h.kind==LX06_MATCH_NONE);
    }
    puts("160 protected expression cycles; 960 native calls; 160 wrapper allocation refusals; outputs atomic");
    return 0;
}
#endif
