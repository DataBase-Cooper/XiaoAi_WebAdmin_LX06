/* Test-only allocation observation for recognition-owner.inc, not a product
 * allocator. Observe actual bytes immediately before the real free. */
#include <assert.h>
static int ro_fail_at,ro_allocations,ro_live,ro_uncleared;
static size_t ro_bytes,ro_peak;
static struct {void *p;size_t size;} ro_blocks[32];
void ro_fault(int at) {assert(!ro_live);ro_fail_at=at;ro_allocations=ro_uncleared=0;ro_bytes=ro_peak=0;}
int ro_memory(int index) {int values[]={ro_allocations,ro_live,ro_uncleared,(int)ro_peak};return index<0||index>3?-1:values[index];}
static void *ro_calloc(size_t n,size_t size) {
    if(++ro_allocations==ro_fail_at) return NULL;
    void *p=calloc(n,size);if(!p) return NULL;
    for(size_t i=0;i<sizeof(ro_blocks)/sizeof(*ro_blocks);i++) if(!ro_blocks[i].p) {
        ro_blocks[i].p=p;ro_blocks[i].size=n*size;ro_live++;ro_bytes+=n*size;
        if(ro_bytes>ro_peak) ro_peak=ro_bytes;
        return p;
    }
    assert(0);return NULL;
}
static void ro_free(void *p) {
    if(!p) return;
    for(size_t i=0;i<sizeof(ro_blocks)/sizeof(*ro_blocks);i++) if(ro_blocks[i].p==p) {
        const unsigned char *bytes=p;
        for(size_t n=0;n<ro_blocks[i].size;n++) if(bytes[n]) {ro_uncleared++;break;}
        ro_bytes-=ro_blocks[i].size;ro_blocks[i].p=NULL;ro_live--;free(p);return;
    }
    assert(0);
}
