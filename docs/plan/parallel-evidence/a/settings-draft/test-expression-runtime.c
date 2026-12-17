#define _GNU_SOURCE
#include "template-matcher.h"
#include "template-runtime.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

int main(void) {
    long page=sysconf(_SC_PAGESIZE); assert(page>0);
    char *guard=mmap(NULL,(size_t)page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(guard!=MAP_FAILED && !mprotect(guard+page,(size_t)page,PROT_NONE));
    for(int cycle=0;cycle<200;cycle++) {
        struct lx06_match_candidate c={"a",0,"{a}X{b} AND aX{c}"};
        struct lx06_match_result out, saved; int branch=-1;
        assert(!lx06_expr_template_match("aXbXc",&c,1,&out,&branch,EXPR_MATCH_STEPS));
        assert(out.kind==LX06_MATCH_TEMPLATE && out.fixed_chars==3 && branch==0);
        assert(out.var_count==3 && !strcmp(out.vars[0].value,"aXb"));
        saved=out; branch=77;
        assert(lx06_expr_template_match("aXbXc",&c,1,&out,&branch,1)==EXPR_CAPACITY);
        assert(!memcmp(&out,&saved,sizeof(out)) && branch==77);
        c.phrase="呼叫{name} OR 打微信电话给{who}";
        assert(!lx06_expr_template_match("打微信电话给 A B！",&c,1,&out,&branch,EXPR_MATCH_STEPS));
        assert(branch==1 && out.var_count==1 && !strcmp(out.vars[0].name,"who"));
        assert(!strcmp(out.vars[0].value,"A B"));
        c.phrase="甲 OR 乙";
        assert(!lx06_template_match("乙",&c,1,&out) && out.kind==LX06_MATCH_TEMPLATE);
        struct lx06_match_candidate conflict[2]={{"a",7,"(播放 OR 我要听){query}"},
                                                 {"b",0,"我要听{song}"}};
        assert(!lx06_expr_template_match("我要听晴天",conflict,2,&out,&branch,EXPR_MATCH_STEPS));
        assert(out.kind==LX06_MATCH_REJECT && out.var_count==0 && branch==-1);
        saved=out; branch=77;
        guard[page-2]=(char)0xe4; guard[page-1]=0;
        assert(lx06_expr_template_match(guard+page-2,&c,1,&out,&branch,EXPR_MATCH_STEPS)==EXPR_INVALID);
        assert(!memcmp(&out,&saved,sizeof(out)) && branch==77);
        /* Raw text is C-string based; final NUL may sit at page boundary. */
        memcpy(guard+page-4,"甲",3); guard[page-1]=0;
        assert(!lx06_expr_template_match(guard+page-4,&c,1,&out,&branch,EXPR_MATCH_STEPS));
        assert(out.kind==LX06_MATCH_TEMPLATE && branch==0);
        c.phrase="给{names*}"; saved=out; branch=77;
        assert(lx06_expr_template_match("给张三",&c,1,&out,&branch,EXPR_MATCH_STEPS)==EXPR_LIST_PENDING);
        assert(!memcmp(&out,&saved,sizeof(out)) && branch==77);
    }
    assert(!munmap(guard,(size_t)page*2));
    puts("200 runtime cycles; union/splits/atomic/guard/original entry"); return 0;
}
