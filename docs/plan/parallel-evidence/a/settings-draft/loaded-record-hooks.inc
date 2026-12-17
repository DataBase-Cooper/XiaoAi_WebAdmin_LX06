/* Private allocator fault/erasure observer, included after ctl-owner.inc. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "loaded record hooks fixture-only"
#endif
#include <assert.h>
static long lr_fail_at=-1,lr_allocations;
static void *lr_private[3];
static size_t lr_sizes[3];
static int lr_cleared;
void *__real_calloc(size_t,size_t);
void __real_free(void *);
void lr_fault(long index) { lr_fail_at=index;lr_allocations=0; }
long lr_count(void) { return lr_allocations; }
void *__wrap_calloc(size_t count,size_t size) {
    if(lr_allocations++==lr_fail_at) return NULL;
    return __real_calloc(count,size);
}
void lr_watch(struct ctl_revision *revision) {
    assert(revision&&revision->record&&revision->bytes);
    lr_private[0]=revision;lr_sizes[0]=sizeof(*revision);
    lr_private[1]=revision->record;lr_sizes[1]=CFG_BYTES+1;
    lr_private[2]=revision->bytes;lr_sizes[2]=revision->size;
    lr_cleared=0;
}
int lr_clear_count(void) { return lr_cleared; }
void __wrap_free(void *ptr) {
    for(size_t i=0;i<3;i++) if(ptr&&ptr==lr_private[i]) {
        const volatile unsigned char *bytes=ptr;
        for(size_t j=0;j<lr_sizes[i];j++) assert(bytes[j]==0);
        lr_private[i]=NULL;lr_cleared++;
    }
    __real_free(ptr);
}
