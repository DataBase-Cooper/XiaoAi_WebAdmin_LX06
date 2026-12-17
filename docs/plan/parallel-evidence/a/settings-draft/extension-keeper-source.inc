/* HOST ONLY: source lifetime equals the existing joint budget owner. The
 * phase/job/state owners remain unique. No fresh identity after a failure,
 * named STOP, recovery, execution, persistent result or file deletion power. */
#ifndef LX06_EXTENSION_KEEPER_SOURCE_FIXTURE
#error "extension keeper source is fixture-only"
#endif
#include <stdio.h>
#include <stdlib.h>
#include "source-proc.generated.h"
static struct {
    struct lk_instance fixed;
    int active,has_source,busy,failed,probes,bound,reads,starts,uncertain,action,call_reads;
} rks;
static int rks_injected;
void rxb_fault(int,int);
static int rks_reader(int64_t pid,struct lk_instance *out,void *opaque) {
    assert(opaque==&rks&&rks.active&&rks.busy);
    rks.reads++;rks.call_reads++;
    if(rks_injected==1) return -1;
    struct procinfo p={0};
    if(pid<=0||pid>INT32_MAX||read_proc((pid_t)pid,&p)!=1) return -1;
    *out=(struct lk_instance){p.pid,p.ticks,p.uid};
    if(rks_injected==2) out->uid=61000;
    if((rks_injected==3&&rks.action==LK_START)||rks_injected==6||
       (rks_injected==4&&rks.action==LK_START&&rks.call_reads==3))
        out->start_ticks^=UINT64_C(1)<<40;
    if(rks_injected==5) rxb_fault(1,10000);
    return 0;
}
static int rks_begin(void) {
    if(rks.active) {errno=EBUSY;return -1;}
    memset(&rks,0,sizeof(rks));rks.active=1;return 0;
}
static void rks_finish(void) {
    assert(rks.active&&!rks.busy);
    /* Retain only test outcome counters. A later owner cannot reuse source. */
    memset(&rks.fixed,0,sizeof(rks.fixed));rks.has_source=0;rks.active=0;
}
static void rks_budget_failure(const struct lk_request *q) {
    if(q->action==LK_START) rks.uncertain=1;
}
static int rks_call(const struct lk_request *q,struct lk_reply *reply,int64_t until) {
    memset(reply,0,sizeof(*reply));
    if(!rks.active) {errno=EACCES;return -1;}
    if(rks.busy) {errno=EBUSY;return -1;}
    if(rks.failed) {errno=rks.failed;return -1;}
    if(q->action!=LK_START&&q->action!=LK_STATUS) {errno=EOPNOTSUPP;return -1;}
    if(!rks.has_source&&q->action!=LK_STATUS) {errno=EACCES;return -1;}
    rks.busy=1;rks.action=(int)q->action;rks.call_reads=0;
    int rc;
    if(!rks.has_source) {
        struct lk_request status={0};status.magic=LK_MAGIC;status.action=LK_STATUS;
        /* The first original admission packet must itself be canonical STATUS. */
        if(memcmp(q,&status,sizeof(status))) {errno=EPROTO;rc=-1;}
        else {
            rks.probes++;
            rc=lk_probe_instance_until(reply,&rks.fixed,rks_reader,&rks,until);
            if(!rc) rks.has_source=1;
        }
    } else {
        rks.bound++;if(q->action==LK_START) rks.starts++;
        rc=lk_call_expected_until(q,reply,&rks.fixed,rks_reader,&rks,until);
        /* This is conservative uncertainty, never an exit/cleanup receipt.
         * It may include a zero-send failure; no replay or status adoption. */
        if(rc&&q->action==LK_START) rks.uncertain=1;
    }
    int error=errno;rks.busy=0;
    if(rc) {rks.failed=error?error:EIO;errno=rks.failed;}
    return rc;
}
void rks_fault(int value) {assert(value>=0&&value<=6);rks_injected=value;}
int64_t rks_value(int key) {
    switch(key) {
    case 0:return rks.active;case 1:return rks.has_source;case 2:return rks.probes;
    case 3:return rks.bound;case 4:return rks.reads;case 5:return rks.failed;
    case 6:return rks.uncertain;case 7:return rks.starts;
    case 8:return rks.fixed.pid;case 9:return (int64_t)rks.fixed.start_ticks;
    default:assert(0);return -1;
    }
}
