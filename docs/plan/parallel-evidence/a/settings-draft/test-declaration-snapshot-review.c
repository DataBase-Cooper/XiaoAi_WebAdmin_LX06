#include "test-static-branch-review.c"
static int gdr_fault,gdr_allocations;
static void *gdr_test_calloc(size_t n,size_t size) {
    return ++gdr_allocations==gdr_fault?NULL:calloc(n,size);
}
static void *gdr_test_malloc(size_t n) {
    return ++gdr_allocations==gdr_fault?NULL:malloc(n);
}
#define calloc gdr_test_calloc
#define malloc gdr_test_malloc
#include "declaration-snapshot-review.inc"
#undef malloc
#undef calloc
void gdr_test_fault(int n) {gdr_fault=n;gdr_allocations=0;}
#ifdef DECLARATION_SNAPSHOT_REVIEW_RUNNER
#include <assert.h>
#include <dirent.h>
#include "generated-settings-expected.generated.h"
static int gdr_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==2);int fd=open(argv[1],O_RDONLY|O_CLOEXEC);assert(fd>=0);
    int before=gdr_fds();
    for(int loop=0;loop<40;loop++) {
        gs_test_config(0,0,NULL);gdr_test_fault(0);
        struct gsv_snapshot *original=NULL;
        assert(!gsv_test_open(fd,"{}",2,gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
            gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),&original));
        struct gsr_source src;assert(!gsr_source(original,&src));
        struct gdr_snapshot *copy=(void *)1;
        gdr_test_fault(1);
        assert(gdr_copy(src.cfg,src.table,"{}",2,&copy)==CFG_CAPACITY&&copy==(void *)1);
        gdr_test_fault(0);
        assert(gdr_copy(src.cfg,src.table,"{",1,&copy)==CFG_INVALID&&copy==(void *)1);
        assert(!gdr_copy(src.cfg,src.table,"{}",2,&copy));
        assert(copy->table.source==&copy->cfg&&copy->table.count[3]==292);
        struct gsv_json expected={0};assert(!gsr_render(original,GSV_BYTES,&expected));
        gsv_close(original); /* every original loan is now invalid */
        struct gdr_source source,retained;
        assert(!gdr_source(copy,&source));retained=source;
        copy->table.source=NULL;
        assert(gdr_source(copy,&source)==CFG_INVALID&&!memcmp(&source,&retained,sizeof(source)));
        copy->table.source=&copy->cfg;
        struct gsv_json out={0};gdr_test_fault(1);
        assert(gdr_render(copy,GSV_BYTES,&out)==CFG_CAPACITY&&!out.data&&!out.bytes);
        gdr_test_fault(0);assert(!gdr_render(copy,GSV_BYTES,&out));
        assert(out.bytes==expected.bytes&&!memcmp(out.data,expected.data,out.bytes));
        gdr_close(copy); /* public JSON remains owned after both sources close */
        assert(out.data[out.bytes]==0);gsr_json_close(&out);gsr_json_close(&expected);
        assert(gs_parses==1&&gdr_fds()==before);
    }
    assert(!close(fd));
    puts("40 declaration copy/render cycles; 80 allocation refusals; one parse; original loans closed; FD stable");
    return 0;
}
#endif
