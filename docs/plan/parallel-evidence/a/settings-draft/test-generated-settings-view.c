/* Synthetic host wrapper; the previous implementation and test seams remain. */
#include "test-generated-settings.c"
static int gsv_fail,gsv_allocations;
static void *gsv_malloc(size_t n) {
    if(++gsv_allocations==gsv_fail) return NULL;
    return malloc(n);
}
static void *gsv_calloc(size_t n,size_t z) {
    if(++gsv_allocations==gsv_fail) return NULL;
    return calloc(n,z);
}
#define malloc gsv_malloc
#define calloc gsv_calloc
#include "generated-settings-view.inc"
#undef calloc
#undef malloc
void gsv_test_fault(int n) {gsv_allocations=0;gsv_fail=n;}
int gsv_test_allocations(void) {return gsv_allocations;}
int gsv_test_open(int fd,const char *record,size_t bytes,const struct gen_field *f,size_t nf,
        const struct gen_candidate *c,size_t nc,struct gsv_snapshot **out) {
    struct gs_expected expected={"qishui",f,nf,c,nc};
    return gsv_open(fd,record,bytes,"fixture_rec",&expected,rr_resolve,rr_ready,NULL,out);
}
void gsv_test_close(struct gsv_snapshot *s) {gsv_close(s);}
int gsv_test_render(const struct gsv_snapshot *s,size_t budget,struct gsv_json *out) {
    return gsv_render(s,budget,out);
}
void gsv_test_json_close(struct gsv_json *j) {gsv_json_close(j);}
int gsv_test_legacy(const struct gsv_snapshot *s,char out[CFG_BYTES+1]) {
    return s?ctl_public(&s->object->effective->cfg,&s->overrides,out):-1;
}
int gsv_test_match(struct gsv_snapshot *s,int scope,const char *text,struct rec_result *out) {
    return s?gs_test_match(s->object,scope,text,out):-1;
}
#ifdef GENERATED_VIEW_RUNNER
#include <assert.h>
#include <dirent.h>
#include "generated-settings-expected.generated.h"
static int gsv_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==2);int fd=open(argv[1],O_RDONLY|O_CLOEXEC);assert(fd>=0);
    int before=gsv_fds();size_t bytes=0;
    for(int i=0;i<40;i++) {
        gs_test_config(0,0,NULL);gsv_test_fault(0);struct gsv_snapshot *s=NULL;
        assert(!gsv_test_open(fd,"{}",2,gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
            gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),&s));
        assert(gs_parses==1&&s->object->effective->table.source==&s->object->effective->cfg);
        struct gsv_json full={0},exact={0},refused={0};
        assert(!gsv_render(s,GSV_BYTES,&full)&&full.bytes>CFG_BYTES&&full.data[full.bytes]==0);
        bytes=full.bytes;
        assert(gsv_render(s,bytes-1,&refused)==CFG_CAPACITY&&!refused.data&&!refused.bytes);
        assert(!gsv_render(s,bytes,&exact)&&!strcmp(full.data,exact.data));
        gsv_test_fault(1);
        assert(gsv_render(s,bytes,&refused)==CFG_CAPACITY&&!refused.data&&!refused.bytes);
        gsv_test_fault(0);gsv_json_close(&full);gsv_json_close(&exact);gsv_close(s);
        assert(gs_parses==1&&gsv_fds()==before);
        /* The small projection has exactly the original public JSON bytes. */
        const char *record="{\"lx06_ctl_v1\":\"{\\\"LX06-LOCAL-CHANNEL\\\":\\\"\\\","
            "\\\"小爱通道唤醒词\\\":\\\"\\\",\\\"LX06-QISHUI-CTL\\\":\\\"\\\"}\"}";
        s=NULL;assert(!gsv_test_open(fd,record,strlen(record),gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
            gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),&s));
        char legacy[CFG_BYTES+1];assert(!gsv_test_legacy(s,legacy));
        assert(!gsv_render(s,GSV_BYTES,&full)&&!strcmp(full.data,legacy));
        gsv_json_close(&full);gsv_close(s);assert(gsv_fds()==before);
    }
    assert(!close(fd));
    printf("40 full and 40 small snapshots; full_bytes=%zu; exact/minus-one/allocation boundaries; original JSON identical; FD stable\n",bytes);
    return 0;
}
#endif
