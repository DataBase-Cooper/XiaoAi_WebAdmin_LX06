#include "test-protected-expression-review.c"
static int gpb_fault,gpb_allocations;
static void *gpb_calloc(size_t n,size_t size) {
    return ++gpb_allocations==gpb_fault?NULL:calloc(n,size);
}
#define calloc gpb_calloc
#include "static-branch-review.inc"
#undef calloc
void gpb_test_fault(int n) {gpb_allocations=0;gpb_fault=n;}
#ifdef STATIC_BRANCH_REVIEW_RUNNER
#include <assert.h>
int main(void) {
    for(int loop=0;loop<160;loop++) {
        struct gpb_hits h,old;
        memset(&h,0x5a,sizeof(h));memcpy(&old,&h,sizeof(h));
        gpb_test_fault(1);
        assert(gpb_static("小爱同学 OR 测试甲","小爱同学",EXPR_MATCH_STEPS,&h)==EXPR_CAPACITY);
        assert(!memcmp(&h,&old,sizeof(h)));
        gpb_test_fault(0);
        assert(!gpb_static("(小{a}同学 AND 小爱{b}) OR 小爱同学","小爱同学",EXPR_MATCH_STEPS,&h));
        assert(h.branches==2&&h.inspected==2&&h.matched==2);
        assert(!gpb_static("(小爱同学 OR 测试甲) AND 小爱同学","小爱同学",EXPR_MATCH_STEPS,&h));
        assert(h.branches==2&&h.inspected==3&&h.matched==1);
        memcpy(&old,&h,sizeof(h));
        assert(gpb_static("小爱同学 OR 测试甲","小爱同学",1,&h)==EXPR_CAPACITY);
        assert(!memcmp(&h,&old,sizeof(h)));
        assert(gpb_static("小爱同学 OR 订{names*}","小爱同学",EXPR_MATCH_STEPS,&h)==EXPR_LIST_PENDING);
        assert(!memcmp(&h,&old,sizeof(h)));
        assert(gpb_static("bad{","小爱同学",EXPR_MATCH_STEPS,&h)==EXPR_INVALID);
        assert(!memcmp(&h,&old,sizeof(h)));
        assert(!gpb_static("小{a} OR 大{b}","小爱同学",EXPR_MATCH_STEPS,&h));
        assert(!h.inspected&&!h.matched);
    }
    puts("160 static branch cycles; 960 native calls; 160 allocation refusals; outputs atomic");
    return 0;
}
#endif
