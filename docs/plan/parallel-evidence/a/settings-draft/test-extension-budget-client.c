/* HOST ONLY: a serialized borrow shares one absolute deadline and RPC cap.
 * 2000ms/128 are test driver inputs, not product settings or timing promises. */
#ifndef LX06_KEEPER_SESSION_FIXTURE
#error "extension budget client is fixture-only"
#endif
#define _GNU_SOURCE
#include <time.h>
#include <assert.h>
#include <stdint.h>
static int rxb_clock_gettime(clockid_t,struct timespec *);
#define clock_gettime rxb_clock_gettime
#include "keeper_client.h"
#undef clock_gettime

static int64_t rxb_ms=2000,rxb_offset,rxb_step,rxb_late_start;
static unsigned rxb_limit=128;
static int rxb_clock_failed;
static struct {
    int active,failed,busy;
    int64_t until,last;
    unsigned used,starts,statuses;
} rxb;
static int rxb_clock_gettime(clockid_t clock,struct timespec *value) {
    assert(clock==CLOCK_MONOTONIC);
    if(rxb_clock_failed) {errno=EIO;return -1;}
    int rc=clock_gettime(clock,value);
    if(!rc) {
        value->tv_sec+=rxb_offset/1000;value->tv_nsec+=(rxb_offset%1000)*1000000;
        if(value->tv_nsec>=1000000000) {value->tv_sec++;value->tv_nsec-=1000000000;}
        if(value->tv_nsec<0) {value->tv_sec--;value->tv_nsec+=1000000000;}
    }
    return rc;
}
static int rxb_fail(int error) {
    if(!rxb.failed) rxb.failed=error;
    errno=rxb.failed;return -1;
}
int rxb_current(void) {
    if(!rxb.active) {errno=EACCES;return -1;}
    if(rxb.failed) {errno=rxb.failed;return -1;}
    int64_t now=lk_now_ms();
    if(now<0||now<rxb.last) return rxb_fail(EIO);
    rxb.last=now;
    return now>=rxb.until?rxb_fail(ETIMEDOUT):0;
}
int rxb_config(int64_t ms,unsigned limit) {
    if(rxb.active) {errno=EBUSY;return -1;}
    if(ms<1||!limit) {errno=EINVAL;return -1;}
    rxb_ms=ms;rxb_limit=limit;rxb_offset=rxb_step=rxb_late_start=0;rxb_clock_failed=0;return 0;
}
void rxb_fault(int kind,int value) {
    assert(value>=-1000000000&&value<=1000000000);
    if(kind==1) rxb_offset=value;
    else if(kind==2) rxb_clock_failed=!!value;
    else if(kind==3) {assert(value>=0);rxb_step=value;}
    else {assert(kind==4&&value>=0);rxb_late_start=value;}
}
int rxb_begin(void) {
    if(rxb.active) {errno=EBUSY;return -1;}
    memset(&rxb,0,sizeof(rxb));
    int64_t now=lk_now_ms();
    if(now<0) {errno=EIO;return -1;}
    if(now>INT64_MAX-rxb_ms) {errno=EOVERFLOW;return -1;}
    rxb.until=now+rxb_ms;rxb.last=now;rxb.active=1;return 0;
}
int rxb_finish(void) {
    if(!rxb.active) {errno=EACCES;return -1;}
    int rc=rxb_current(),error=errno;
    assert(!rxb.busy);rxb.active=0;rxb.until=rxb.last=0;
    if(rc) errno=error;
    return rc;
}
int64_t rxb_value(int key) {
    switch(key) {
    case 0:return rxb.active;case 1:return rxb.failed;case 2:return rxb.used;
    case 3:return rxb.starts;case 4:return rxb.statuses;case 5:return rxb.until;
    default:assert(0);return -1;
    }
}
static int rxb_call(const struct lk_request *q,struct lk_reply *r,int timeout) {
    memset(r,0,sizeof(*r));
    if(rxb_current()) return -1;
    if(rxb.busy) return rxb_fail(EBUSY);
    if(timeout<1) return rxb_fail(EINVAL);
    if(q->action!=LK_START&&q->action!=LK_STATUS) return rxb_fail(EINVAL);
    if(rxb.used>=rxb_limit) return rxb_fail(E2BIG);
    /* Addition is only needed if the per-call bound is tighter. Passing an
     * absolute deadline prevents a scheduling gap from granting fresh time. */
    int64_t until=rxb.until;
    if(until-rxb.last>timeout) until=rxb.last+timeout;
    rxb.used++;if(q->action==LK_START)rxb.starts++;else rxb.statuses++;
    rxb.busy=1;
    int rc=lk_call_until(q,r,until),error=errno;
    rxb.busy=0;
    /* Explicit virtual elapsed-time seam. Ordinary cases use the real clock. */
    int64_t elapsed=rxb_step+(q->action==LK_START?rxb_late_start:0);
    assert(rxb_offset<=INT64_MAX-elapsed);rxb_offset+=elapsed;
    if(rc) rxb_fail(error);
    if(rxb_current()) {memset(r,0,sizeof(*r));return -1;}
    return 0;
}
#define lk_call rxb_call
#include "test-extension-exchange-client.c"
#undef lk_call
