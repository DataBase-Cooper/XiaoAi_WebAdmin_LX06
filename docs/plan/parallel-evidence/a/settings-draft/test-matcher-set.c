#define _GNU_SOURCE
#include "matcher-set.h"
#include "test-matcher-set-hooks.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

static int valid(void *ctx, uint64_t revision) {
    return revision==42 && (!ctx || *(int *)ctx);
}
static unsigned long elapsed_ns(struct timespec a, struct timespec b) {
    return (unsigned long)(b.tv_sec-a.tv_sec)*1000000000ul+(unsigned long)(b.tv_nsec-a.tv_nsec);
}
int main(void) {
    struct lx06_match_candidate rows[]={{"a",0,"{a}X{b} AND aX{c}"},
        {"a",1,"呼叫{name} OR 打电话给{who}"},{"a",2,"exact"}};
    struct expr_set *set=NULL;
    size_t start=test_allocations();
    assert(!lx06_expr_set_build(rows,3,42,EXPR_SET_MAX_BYTES,&set));
    size_t build_calls=test_allocations()-start;
    struct expr_set_usage usage;
    assert(!lx06_expr_set_usage(set,&usage) && usage.candidates==3 && usage.programs==3);
    assert(usage.used_bytes==usage.reserved_bytes && usage.reserved_bytes<=EXPR_SET_MAX_BYTES);
    unsigned long compiled=test_compiles();
    size_t baseline=test_live();
    long page=sysconf(_SC_PAGESIZE); assert(page>0);
    char *guard=mmap(NULL,(size_t)page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(guard!=MAP_FAILED && !mprotect(guard+page,(size_t)page,PROT_NONE));
    struct timespec a,b;
    assert(!clock_gettime(CLOCK_MONOTONIC,&a));
    for(int i=0;i<100;i++) {
        struct lx06_match_result out, saved; int branch=-1;
        test_expect_all_clear(1);
        assert(!lx06_expr_set_match(set,"aXbXc",42,valid,NULL,&out,&branch,EXPR_MATCH_STEPS));
        test_expect_all_clear(0);
        assert(out.kind==LX06_MATCH_TEMPLATE && out.fixed_chars==3 && branch==0);
        assert(!strcmp(out.vars[0].value,"aXb") && out.var_count==3);
        assert(test_live()==baseline && test_compiles()==compiled);
        saved=out; branch=77;
        for(size_t allocation=1;allocation<=2;allocation++) {
            test_fail_after(allocation);
            assert(lx06_expr_set_match(set,"aXbXc",42,valid,NULL,&out,&branch,EXPR_MATCH_STEPS)==EXPR_CAPACITY);
            test_fail_after(0);
            assert(!memcmp(&out,&saved,sizeof(out)) && branch==77 && test_live()==baseline);
        }
        assert(lx06_expr_set_match(set,"aXbXc",42,valid,NULL,&out,&branch,1)==EXPR_CAPACITY);
        assert(!memcmp(&out,&saved,sizeof(out)) && branch==77 && test_live()==baseline);
        int revoked=0;
        assert(lx06_expr_set_match(set,"exact",42,valid,&revoked,&out,&branch,EXPR_MATCH_STEPS)==EXPR_SOURCE_STALE);
        assert(!memcmp(&out,&saved,sizeof(out)) && branch==77);
        guard[page-2]=(char)0xe4; guard[page-1]=0;
        assert(lx06_expr_set_match(set,guard+page-2,42,valid,NULL,&out,&branch,EXPR_MATCH_STEPS)==EXPR_INVALID);
        assert(!memcmp(&out,&saved,sizeof(out)) && branch==77);
        memcpy(guard+page-6,"exact",6);
        assert(!lx06_expr_set_match(set,guard+page-6,42,valid,NULL,&out,&branch,EXPR_MATCH_STEPS));
        assert(out.kind==LX06_MATCH_EXACT && branch==-1);
    }
    assert(!clock_gettime(CLOCK_MONOTONIC,&b));
    assert(test_compiles()==compiled && test_live()==baseline);
    test_expect_clear(set); lx06_expr_set_free(set); assert(!test_live());
    /* Every allocation point in construction must fail atomically. */
    for(size_t allocation=1;allocation<=build_calls;allocation++) {
        set=(struct expr_set *)(uintptr_t)1;
        test_fail_after(allocation);
        assert(lx06_expr_set_build(rows,3,42,EXPR_SET_MAX_BYTES,&set)==EXPR_CAPACITY);
        test_fail_after(0);
        assert(set==(struct expr_set *)(uintptr_t)1 && !test_live());
    }
    /* The sanitizer also runs the actual largest candidate set and a legal
     * 255-byte raw capture; ctypes-only boundary checks are insufficient. */
    struct lx06_match_candidate *many=calloc(EXPR_SET_MAX_ROWS,sizeof(*many));
    assert(many);
    for(int i=0;i<EXPR_SET_MAX_ROWS;i++)
        many[i]=(struct lx06_match_candidate){i==EXPR_SET_MAX_ROWS-1?"b":"a",i,"甲{query}"};
    set=NULL;
    assert(!lx06_expr_set_build(many,EXPR_SET_MAX_ROWS,42,EXPR_SET_MAX_BYTES,&set));
    struct lx06_match_result boundary; int selected=-1;
    assert(!lx06_expr_set_match(set,"甲乙",42,valid,NULL,&boundary,&selected,EXPR_MATCH_STEPS));
    assert(boundary.kind==LX06_MATCH_REJECT && boundary.var_count==0 && selected==-1);
    test_expect_clear(set); lx06_expr_set_free(set);
    free(many); assert(!test_live());
    struct lx06_match_candidate scalar={"a",0,"播放{query}"};
    assert(!lx06_expr_set_build(&scalar,1,42,EXPR_SET_MAX_BYTES,&set));
    char text[512]="播放", raw[257]="";
    for(int i=0;i<64;i++) { if(i) strcat(raw," "); strcat(raw,"甲"); }
    strcat(text,raw);
    assert(!lx06_expr_set_match(set,text,42,valid,NULL,&boundary,&selected,EXPR_MATCH_STEPS));
    assert(boundary.kind==LX06_MATCH_TEMPLATE && strlen(boundary.vars[0].value)==255);
    assert(!strcmp(boundary.vars[0].value,raw));
    test_expect_clear(set); lx06_expr_set_free(set); assert(!test_live());
    assert(!munmap(guard,(size_t)page*2));
    printf("100 compiled-object cycles; arena=%zu used=%zu scratch=%zu peak_heap=%zu elapsed_ns=%lu boundary_rows=1024\n",
           usage.reserved_bytes,usage.used_bytes,usage.match_scratch_bytes,test_peak(),elapsed_ns(a,b));
    return 0;
}
