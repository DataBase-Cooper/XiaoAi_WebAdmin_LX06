#include "test-matcher-set-hooks.h"
#undef calloc
#undef free
#include <assert.h>
#include <stdint.h>
/* Single-thread test instrumentation; candidate has no globals. */
struct allocation { void *p; size_t n; };
static struct allocation blocks[4096];
static size_t live_bytes, peak_bytes, calls, failure;
static void *must_clear;
static int all_clear;
unsigned long test_compile_calls;
void *test_calloc(size_t n, size_t k) {
    calls++;
    if(failure && calls==failure) return NULL;
    if(k && n>SIZE_MAX/k) return NULL;
    void *p=calloc(n,k);
    if(!p) return NULL;
    for(unsigned i=0;i<4096;i++) if(!blocks[i].p) {
        blocks[i]=(struct allocation){p,n*k}; live_bytes+=n*k;
        if(live_bytes>peak_bytes) peak_bytes=live_bytes;
        return p;
    }
    abort();
}
void test_free(void *p) {
    if(!p) return;
    for(unsigned i=0;i<4096;i++) if(blocks[i].p==p) {
        if(p==must_clear || all_clear) {
            const unsigned char *bytes=p;
            for(size_t at=0;at<blocks[i].n;at++) assert(!bytes[at]);
            if(p==must_clear) must_clear=NULL;
        }
        live_bytes-=blocks[i].n; blocks[i]=(struct allocation){0}; free(p); return;
    }
    abort();
}
size_t test_live(void) { return live_bytes; }
size_t test_peak(void) { return peak_bytes; }
void test_reset_peak(void) { peak_bytes=live_bytes; }
size_t test_allocations(void) { return calls; }
unsigned long test_compiles(void) { return test_compile_calls; }
void test_fail_after(size_t n) { failure=n?calls+n:0; }
void test_expect_clear(void *p) { must_clear=p; }
void test_expect_all_clear(int yes) { all_clear=yes; }
