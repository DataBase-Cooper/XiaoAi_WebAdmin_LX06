/* Original native cfg provides the runner's oracle; no duplicate parser. */
#define _GNU_SOURCE
#include "generator-declaration.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define CHECK(c) do { if(!(c)) { fprintf(stderr,"check failed line %d\n",__LINE__); return 1; } } while(0)
int main(int argc, char **argv) {
    CHECK(argc==2);
    int fd=open(argv[1],O_RDONLY|O_CLOEXEC); CHECK(fd>=0);
    CHECK(lseek(fd,7,SEEK_SET)==7);
    struct cfg *c=malloc(sizeof(*c));
    struct decl_table *t=malloc(sizeof(*t));
    CHECK(c && t && !decl_read_fd(fd,c) && !decl_compile(c,"qishui",t));
    struct gen_field *fields=calloc(c->count,sizeof(*fields));
    size_t n=0; for(int s=0;s<DECL_SCOPES;s++) n+=t->count[s];
    struct gen_candidate *expected=calloc(n,sizeof(*expected));
    CHECK(fields && expected && n);
    for(size_t i=0;i<c->count;i++) {
        fields[i].key=c->entries[i].key;
        fields[i].value=c->arena+c->entries[i].offset;
    }
    size_t at=0;
    for(int s=0;s<DECL_SCOPES;s++) for(size_t i=0;i<t->count[s];i++) {
        struct lx06_match_candidate p;
        CHECK(!decl_candidate(t,(enum decl_scope)s,i,"fixture.sh",&p));
        expected[at++]=(struct gen_candidate){s,p.line,p.phrase,
            s==DECL_CTL?decl_ctl_row(t,i):NULL};
    }
    for(int i=0;i<100;i++) {
        struct gen_summary out, saved;
        memset(&out,0x5a,sizeof(out)); saved=out;
        CHECK(!gen_verify_fd(fd,"qishui",fields,c->count,expected,n,&out));
        CHECK(out.counts[0]==280 && out.counts[1]==280 && out.counts[2]==224 && out.counts[3]==292);
        CHECK(out.phrase_bytes==t->used && out.control_enabled);
        CHECK(lseek(fd,0,SEEK_CUR)==7);
        out=saved;
        CHECK(gen_verify_fd(-1,"qishui",fields,c->count,expected,n,&out)<0);
        CHECK(!memcmp(&out,&saved,sizeof(out)));
        CHECK(gen_verify_fd(fd,"qishui",fields,c->count,expected,n-1,&out)<0);
        CHECK(!memcmp(&out,&saved,sizeof(out)));
        expected[n-1].line++;
        CHECK(gen_verify_fd(fd,"qishui",fields,c->count,expected,n,&out)<0);
        CHECK(!memcmp(&out,&saved,sizeof(out))); expected[n-1].line--;
        const char *row=expected[n-1].ctl_row; expected[n-1].ctl_row="bad => operation";
        CHECK(gen_verify_fd(fd,"qishui",fields,c->count,expected,n,&out)<0);
        CHECK(!memcmp(&out,&saved,sizeof(out))); expected[n-1].ctl_row=row;
        const char *value=fields[0].value; fields[0].value="unknown";
        CHECK(gen_verify_fd(fd,"qishui",fields,c->count,expected,n,&out)<0);
        CHECK(!memcmp(&out,&saved,sizeof(out))); fields[0].value=value;
    }
    CHECK(lseek(fd,0,SEEK_CUR)==7);
    free(expected); free(fields); free(t); free(c); CHECK(!close(fd));
    puts("100 full generated-object checks, 500 atomic refusals, borrowed fd preserved");
    return 0;
}
