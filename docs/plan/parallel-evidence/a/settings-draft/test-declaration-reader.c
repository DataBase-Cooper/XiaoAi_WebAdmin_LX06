/* Private deterministic I/O faults and sanitizer runner. No product hooks. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
static int fault, calls, allocations;
void decl_test_fault(int mode) { fault=mode; calls=allocations=0; }
static ssize_t test_pread(int fd, void *buf, size_t n, off_t at) {
    calls++;
    if(fault==1 && n>3) n=3;
    if(fault==2 && calls==1) { errno=EINTR; return -1; }
    if(fault==3 && calls==1) { errno=EIO; return -1; }
    if(fault==4 && calls==1) return 0;
    if(fault==8 && calls==2) { errno=EIO; return -1; }
    ssize_t got=pread(fd,buf,n,at);
    if(calls==1) {
        if(fault==5) {
            struct stat st;
            if(!fstat(fd,&st) && pwrite(fd,"x",1,st.st_size)!=1) abort();
        }
        if(fault==6) {
            struct timespec times[2]={{10,0},{20,0}};
            if(futimens(fd,times)) abort();
        }
        if(fault==7 && fchmod(fd,0400)) abort();
        if(fault==9 && ftruncate(fd,0)) abort();
    }
    return got;
}
static void *test_malloc(size_t n) {
    allocations++;
    if((fault==101 && allocations==1) || (fault==102 && allocations==2)) return NULL;
    return malloc(n);
}
static void *test_calloc(size_t n, size_t m) {
    if(fault==103) return NULL;
    return calloc(n,m);
}
#define pread test_pread
#define malloc test_malloc
#define calloc test_calloc
#include "declaration-reader.c"
#undef pread
#undef malloc
#undef calloc
_Static_assert(CFG_BYTES==8192,"user records must keep the original budget");
size_t decl_test_cfg_size(void) { return sizeof(struct cfg); }
size_t decl_test_table_size(void) { return sizeof(struct decl_table); }
size_t decl_test_used(const struct decl_table *t) { return t->used; }
size_t decl_test_count(const struct decl_table *t, int s) {
    return s<0 || s>=DECL_SCOPES?0:t->count[s];
}
int decl_test_override(const struct cfg *c, const char *key, const char *value, struct cfg *out) {
    const struct cfg_override edit={key,value};
    return cfg_effective(c,&edit,1,out);
}
#ifdef DECL_RUNNER
#define CHECK(c) do { if(!(c)) { fprintf(stderr,"check failed line %d\n",__LINE__); return 1; } } while(0)
int main(int argc, char **argv) {
    CHECK(argc==2);
    int fd=open(argv[1],O_RDONLY|O_CLOEXEC); CHECK(fd>=0);
    struct cfg *c=malloc(sizeof(*c)), *saved=malloc(sizeof(*saved));
    struct decl_table *t=malloc(sizeof(*t)), *prior=malloc(sizeof(*prior));
    CHECK(c && saved && t && prior);
    for(int i=0;i<30;i++) {
        decl_test_fault(i%3); CHECK(!decl_read_fd(fd,c));
        CHECK(!decl_compile(c,"qishui",t));
        CHECK(t->count[0]==280 && t->count[1]==280 && t->count[2]==224 && t->count[3]==292);
        struct lx06_match_result r;
        for(int s=0;s<DECL_SCOPES;s++) {
            CHECK(!decl_match(t,(enum decl_scope)s,"qishui.sh","点播晴天",&r));
            CHECK(r.kind==LX06_MATCH_TEMPLATE && r.index==223);
        }
        CHECK(!decl_match(t,DECL_CTL,"qishui.sh","别循环了",&r));
        CHECK(r.kind==LX06_MATCH_EXACT && r.index>=280);
        *saved=*c; *prior=*t;
        const int modes[]={3,4,8,101,102};
        for(size_t j=0;j<sizeof(modes)/sizeof(*modes);j++) {
            decl_test_fault(modes[j]); CHECK(decl_read_fd(fd,c)<0);
            CHECK(!memcmp(c,saved,sizeof(*c)));
        }
        decl_test_fault(103); CHECK(decl_compile(c,"qishui",t)==CFG_CAPACITY);
        CHECK(!memcmp(t,prior,sizeof(*t)));
    }
    free(prior); free(t); free(saved); free(c); CHECK(!close(fd));
    puts("30 full reads/compiles, 150 matches, 180 atomic refusals"); return 0;
}
#endif
