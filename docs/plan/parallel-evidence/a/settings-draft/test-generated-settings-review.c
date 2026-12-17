/* Synthetic wrapper: one original helper/reader/expression matcher TU. */
#include "test-generated-settings-view.c"
static int gsr_fail,gsr_allocations;
static void *gsr_malloc(size_t n) {
    return ++gsr_allocations==gsr_fail?NULL:malloc(n);
}
#define malloc gsr_malloc
#include "generated-settings-review.inc"
#undef malloc
void gsr_test_fault(int n) {gsr_allocations=0;gsr_fail=n;}
#ifdef GENERATED_REVIEW_RUNNER
#include <assert.h>
#include <dirent.h>
#include "generated-settings-expected.generated.h"
static int gsr_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==2);int fd=open(argv[1],O_RDONLY|O_CLOEXEC);assert(fd>=0);
    int before=gsr_fds();
    for(int loop=0;loop<40;loop++) {
        gs_test_config(0,0,NULL);gsv_test_fault(0);
        struct gsv_snapshot *s=NULL;
        assert(!gsv_test_open(fd,"{}",2,gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
            gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),&s));
        struct gsr_source source={0};assert(!gsr_source(s,&source));
        assert(source.cfg==source.table->source&&source.table->count[3]==292);
        struct gsr_source retained=source;
        s->object->effective->table.source=NULL;
        assert(gsr_source(s,&source)==CFG_INVALID&&!memcmp(&source,&retained,sizeof(source)));
        s->object->effective->table.source=&s->object->effective->cfg;
        int resolves=rr_resolves,checks=rr_checks;
        for(int scope=0;scope<DECL_SCOPES;scope++) {
            for(size_t i=0;i<source.table->count[scope];i++) {
                struct lx06_match_candidate c;
                assert(!decl_candidate(source.table,scope,i,"fixture",&c));
                assert(gsr_compatible(c.phrase)==1);
                struct a_pattern shape;assert(a_describe(c.phrase,&shape));
            }
            struct lx06_match_candidate c={"fixture",0,"点播{query}"};int index=-1;
            assert(a_resolve("点播晴天",&c,1,&index)==LX06_MATCH_TEMPLATE&&index==0);
        }
        assert(!gsr_compatible("(播放 OR 点播){query}"));
        gsr_test_fault(1);assert(gsr_compatible("点播{query}")==CFG_CAPACITY);gsr_test_fault(0);
        struct gsv_json json={0};assert(!gsr_render(s,GSV_BYTES,&json));
        assert(json.bytes>CFG_BYTES&&gs_parses==1&&rr_resolves==resolves&&rr_checks==checks);
        gsv_close(s); /* the JSON survives, borrowed source pointers do not */
        assert(json.data[json.bytes]==0);gsr_json_close(&json);
        assert(!json.data&&!json.bytes&&gsr_fds()==before);
        struct gsr_source unchanged=source;
        assert(gsr_source(NULL,&source)==CFG_INVALID&&!memcmp(&source,&unchanged,sizeof(source)));
    }
    assert(!close(fd));
    puts("40 full snapshot/accessor/compatibility cycles; 160 current matcher witnesses; one parse; FD stable");
    return 0;
}
#endif
