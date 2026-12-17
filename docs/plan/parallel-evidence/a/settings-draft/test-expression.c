#define _GNU_SOURCE
#include "template-matcher.h"
#include "template-expression.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

int main(void) {
    struct expr_program *p=malloc(sizeof(*p)), *saved=malloc(sizeof(*p));
    assert(p && saved);
    long page=sysconf(_SC_PAGESIZE); assert(page>0);
    char *guard=mmap(NULL,(size_t)page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(guard!=MAP_FAILED && !mprotect(guard+page,(size_t)page,PROT_NONE));
    for(int cycle=0;cycle<200;cycle++) {
        const char *pattern="((播放 OR 我要听){query}) AND ((播放 OR 我要听){content})";
        assert(!lx06_expr_compile(pattern,strlen(pattern),p));
        assert(p->branches==4 && p->slots==2);
        for(unsigned i=0;i<p->branches;i++) {
            struct expr_branch b; assert(!lx06_expr_branch(p,i,&b));
            assert(b.count==2 && b.slot_mask==3);
        }
        memcpy(saved,p,sizeof(*p));
        const char *bad="播放{query} OR 我要听{query}";
        assert(lx06_expr_compile(bad,strlen(bad),p)==EXPR_INVALID);
        assert(!memcmp(saved,p,sizeof(*p)));
        /* The source need not have a readable NUL beyond the stated extent. */
        guard[page-1]=(char)0xe4;
        assert(lx06_expr_compile(guard+page-1,1,p)==EXPR_INVALID);
        assert(!memcmp(saved,p,sizeof(*p)));
        struct expr_span spans[2]; size_t count=0;
        const char *list="(播放 OR \"a|b\"){query}|呼叫{name}";
        assert(!lx06_expr_split(list,strlen(list),'|',spans,2,&count) && count==2);
        for(size_t i=0;i<count;i++) assert(!lx06_expr_compile(list+spans[i].offset,spans[i].length,p));
        assert(lx06_expr_split(guard+page-1,1,'|',spans,2,&count)==EXPR_INVALID);
        /* Original matcher remains the only runtime engine; its old path is
         * unchanged by adding this declaration compiler to the same TU. */
        struct lx06_match_candidate c={"a",0,"播放{query}"};
        struct lx06_match_result out;
        assert(!lx06_template_match("播放 A B！",&c,1,&out));
        assert(out.kind==LX06_MATCH_TEMPLATE && out.var_count==1 && !strcmp(out.vars[0].value,"A B"));
    }
    assert(!munmap(guard,(size_t)page*2)); free(p); free(saved);
    puts("200 compile/branch/atomic cycles; original matcher retained"); return 0;
}
