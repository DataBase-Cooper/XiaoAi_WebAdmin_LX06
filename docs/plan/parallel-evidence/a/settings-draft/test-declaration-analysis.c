/* Native accessor/matcher boundary runner; only synthetic caller fixture. */
#ifndef LX06_REV11_ANALYSIS_FIXTURE
#error "declaration analysis runner is fixture-only"
#endif
#include "declaration-reader.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
size_t da_capacity(void);
const char *da_app(const struct decl_table *);
size_t da_count(const struct decl_table *,int);
int da_owned(const struct decl_table *,const struct cfg *);
const char *da_control(const struct decl_table *,int);
#define CHECK(x) do { if(!(x)) { fprintf(stderr,"analysis boundary failed %d\n",__LINE__); return 1; } } while(0)
int main(int argc,char **argv) {
    CHECK(argc==2);
    int fd=open(argv[1],O_RDONLY);CHECK(fd>=0);
    struct cfg *c=calloc(1,sizeof(*c)),*other=calloc(1,sizeof(*other));
    struct decl_table *t=calloc(1,sizeof(*t));
    struct lx06_match_candidate *items=calloc(CFG_CANDIDATES+1,sizeof(*items));
    CHECK(c&&other&&t&&items);
    CHECK(da_capacity()==1024&&da_count(NULL,0)==SIZE_MAX&&da_app(NULL)==NULL);
    CHECK(!da_owned(NULL,c)&&da_control(NULL,0)==NULL);
    const size_t counts[]={280,280,224,292};
    for(int i=0;i<30;i++) {
        CHECK(!decl_read_fd(fd,c)&&!decl_compile(c,"qishui",t));
        CHECK(da_owned(t,c)&&!da_owned(t,other)&&!strcmp(da_app(t),"qishui"));
        CHECK(da_count(t,-1)==SIZE_MAX&&da_count(t,4)==SIZE_MAX&&da_control(t,3)==NULL);
        for(int field=0;field<3;field++) CHECK(da_control(t,field)!=NULL);
        for(int scope=0;scope<4;scope++) {
            CHECK(da_count(t,scope)==counts[scope]);
            for(size_t n=0;n<counts[scope];n++) CHECK(!decl_candidate(t,(enum decl_scope)scope,n,"one",&items[n]));
            struct lx06_match_result out;
            CHECK(!lx06_template_match("点播晴天",items,(int)counts[scope],&out));
            CHECK(out.kind==LX06_MATCH_TEMPLATE&&out.index==223);
            items[counts[scope]]=(struct lx06_match_candidate){"two",0,items[223].phrase};
            CHECK(!lx06_template_match("点播晴天",items,(int)counts[scope]+1,&out));
            CHECK(out.kind==LX06_MATCH_REJECT);
            CHECK(lx06_template_match("x",items,CFG_CANDIDATES+1,&out)==-1);
        }
        for(size_t n=0;n<counts[0];n++) CHECK(!decl_candidate(t,DECL_OFFICIAL,n,"one",&items[n]));
        for(size_t n=counts[0];n<CFG_CANDIDATES;n++)
            items[n]=(struct lx06_match_candidate){"one",(int)n,"unmatched"};
        struct lx06_match_result out;
        CHECK(!lx06_template_match("点播晴天",items,CFG_CANDIDATES,&out));
        CHECK(out.kind==LX06_MATCH_TEMPLATE&&out.index==223);
    }
    free(items);free(t);free(other);free(c);CHECK(!close(fd));
    puts("analysis native: 30 projections, 240 full-list matcher calls, 30 capacity-1024 calls; boundaries OK");
    return 0;
}
