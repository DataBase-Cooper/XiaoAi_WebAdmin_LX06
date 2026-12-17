#include "test-generated-settings-review.c"
static int ger_fault,ger_allocations;
static void *ger_calloc(size_t n,size_t size) {
    return ++ger_allocations==ger_fault?NULL:calloc(n,size);
}
#define calloc ger_calloc
#include "expression-review.inc"
#undef calloc
void ger_test_fault(int n) {ger_allocations=0;ger_fault=n;}
#ifdef EXPRESSION_REVIEW_RUNNER
#include <assert.h>
int main(void) {
    for(int loop=0;loop<160;loop++) {
        struct ger_shape s,old;
        memset(&s,0x5a,sizeof(s));old=s;
        for(int fault=1;fault<=4;fault++) {
            ger_test_fault(fault);
            assert(ger_describe("(播放 OR 点播){query}",0,&s)==EXPR_CAPACITY);
            assert(!memcmp(&s,&old,sizeof(s)));
        }
        ger_test_fault(0);
        assert(!ger_describe("(播放 OR 点播){query}",1,&s));
        assert(s.branches==2&&s.syntax&&s.supported&&s.count==2&&s.fixed==2);
        assert(s.segments[1].variable&&s.segments[1].minimum==1&&s.segments[1].maximum==64);
        assert(!ger_describe("甲{query} AND 乙{song}",0,&s)&&!s.supported);
        unsigned conditions=99;
        assert(!ger_describe_condition("甲{query} AND 甲{song}",0,1,&conditions,&s));
        assert(conditions==2&&s.supported&&s.count==2&&s.fixed==1);
        assert(s.segments[1].variable&&s.segments[1].maximum==32);
        old=s;conditions=99;
        assert(ger_describe_condition("甲 AND 甲",0,2,&conditions,&s)==EXPR_INVALID);
        assert(conditions==99&&!memcmp(&s,&old,sizeof(s)));
        for(int fault=1;fault<=4;fault++) {
            ger_test_fault(fault);
            assert(ger_describe_condition("甲{query} AND 甲{song}",0,0,&conditions,&s)==EXPR_CAPACITY);
            assert(conditions==99&&!memcmp(&s,&old,sizeof(s)));
        }
        ger_test_fault(0);
        assert(!ger_describe("订{names*}的票",0,&s)&&!s.supported);
        assert(!ger_describe("\"测试甲\"",0,&s)&&s.supported&&s.syntax&&!s.variables);
        struct lx06_match_candidate c[]={{"a",0,"(播放 OR 点播){query}"},{"b",1,"点播{song}"}};
        int index=-1;assert(a_resolve("点播晴天",c,2,&index)==3);
        struct lx06_match_candidate both[]={{"a",0,"甲{a}乙 AND 甲{b}乙"},{"b",1,"甲{c}乙"}};
        assert(a_resolve("甲x乙",both,2,&index)==3);
        both[1].script="a";
        assert(a_resolve("甲x乙",both,2,&index)==2&&index==0);
        both[0].line=2;
        assert(a_resolve("甲x乙",both,2,&index)==2&&index==1);
        both[1].script="b";both[0].phrase="甲{a}乙 AND 甲丙{b}";
        assert(a_resolve("甲丙x乙",both,2,&index)==2&&index==0);
    }
    puts("160 expression/AND cycles; 800 native resolutions; 1280 allocation refusals; outputs atomic");
    return 0;
}
#endif
