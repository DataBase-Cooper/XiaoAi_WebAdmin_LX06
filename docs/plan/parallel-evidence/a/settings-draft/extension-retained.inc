/* HOST ONLY / PROVISIONAL(P-20261113-1841-A). STATUS observations retain
 * responsibility. Absence is NOT exit, reaping, completion or persistence. */
#ifndef LX06_EXTENSION_RETAINED_FIXTURE
#error "retained observation is fixture-only"
#endif
#include "retained-validator.generated.h"
enum { RKO_UNOBSERVED=0,RKO_PRESENT,RKO_ABSENT,RKO_UNKNOWN };
static struct {
    int state,last,calls,error,busy;
} rko;
static int rko_fail(int error) {
    rko.state=RKO_UNKNOWN;rko.error=error?error:EIO;
    errno=rko.error;return -1;
}
/* One STATUS per explicit call, after same-owner cancellation closed the
 * business borrow. The existing joint deadline/cap is the ONLY budget. */
int rko_observe(void) {
    if(rko.busy) {errno=EBUSY;return -1;}
    if(!rkc.enabled||!rkc.pending) {errno=EACCES;return -1;}
    if(rko.state==RKO_UNKNOWN) {errno=rko.error;return -1;}
    /* No START reply means no job to adopt, even if STATUS knows its name. */
    if(!rkc.has_job) return rko_fail(ENODATA);
    if(!rkc.attempted) {errno=EACCES;return -1;}
    /* An observed disappearance cannot be resurrected by a later name lookup. */
    if(rko.state==RKO_ABSENT) {errno=EALREADY;return -1;}
    if(!rks.active||!rxb.active||!rks.has_source||rks.busy)
        return rko_fail(EACCES);
    if(!lki_equal(&rkc.keeper,&rks.fixed)) return rko_fail(ESTALE);
    rko.busy=1;rko.calls++;
    struct lk_request q={0};struct lk_reply reply={0};struct lk_job_info fresh={0};
    q.magic=LK_MAGIC;q.action=LK_STATUS;
    int rc=rxb_call(&q,&reply,500),error=errno,found=0;
    if(!rc) {
        if(!lki_equal(&rkc.keeper,&rks.fixed)) error=ESTALE;
        else if(rko_envelope(&reply)) error=EPROTO;
        else {
            for(unsigned i=0;i<reply.jobs;i++)
                if(!strcmp(reply.job[i].name,rkc.start.name)) found=1;
            if(found&&(rko_select(&reply,&rkc.start,&fresh)||
                       memcmp(&fresh,&rkc.job,sizeof(fresh)))) error=ESTALE;
            else error=0;
        }
    }
    memset(&reply,0,sizeof(reply));memset(&fresh,0,sizeof(fresh));
    rko.busy=0;
    if(rc||error) return rko_fail(error);
    rko.last=rko.state=found?RKO_PRESENT:RKO_ABSENT;
    return rko.state;
}
int rko_value(int key) {
    switch(key) {
    case 0:return rko.state;case 1:return rko.last;case 2:return rko.calls;
    case 3:return rko.error;case 4:return rko.busy;default:assert(0);return -1;
    }
}
