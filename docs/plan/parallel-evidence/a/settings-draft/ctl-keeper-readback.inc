/* Host fixture only. Include after ORIGINAL keeper_status_read/app_name_safe.
 * No daemon, RPC implementation, cache policy, process probing or mutation.
 * Synchronous single-thread scope, matching the existing webd owner. */
#ifndef LX06_CTL_KEEPER_READBACK_DRAFT_INC
#define LX06_CTL_KEEPER_READBACK_DRAFT_INC
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "keeper readback is fixture-only"
#endif
#include <errno.h>
struct ctl_keeper_view {
    int available, safe, target_present;
    uint32_t jobs, members;
    uint64_t rss_kb, budget_kb;
};
/* Only rejects recursion into this adapter. This is NOT a public owner lease,
 * a thread lock, or authorization to start/stop/recover/forget any job. */
static int ctl_keeper_reading;
static int ctl_keeper_read_guarded(const char *name,ctl_request_dependency gate,
        void *context,struct ctl_keeper_view *out) {
    struct ctl_keeper_view next={0};
    char selected[LK_NAME_LEN];
    int rc=-4;
    if(!out||!gate||!app_name_safe(name)) return -1;
    if(ctl_keeper_reading) return -4;
    memcpy(selected,name,strlen(name)+1);
    ctl_keeper_reading=1;
    if(gate(context)) goto done;
    /* Always force the EXISTING status reader, including its existing 500ms
     * RPC budget and SO_PEERCRED checks. Never reuse a successful old cache
     * as current status when this read fails. No fallback to app .pid/.st. */
    next.available=keeper_status_read(1);
    if(next.available) {
        next.safe=!!keeper_cached.safe_mode;
        next.jobs=keeper_cached.jobs;
        next.rss_kb=keeper_cached.rss_kb;
        next.budget_kb=keeper_cached.budget_kb;
        for(unsigned i=0;i<keeper_cached.jobs;i++) {
            const struct lk_job_info *job=&keeper_cached.job[i];
            if(!strncmp(job->name,selected,sizeof(job->name))) {
                next.target_present=1;next.members=job->members;break;
            }
        }
    }
    /* Freeze only the public numeric projection before calling dependencies:
     * a callback can refresh the original cache, but cannot replace this read.
     * Session/cancellation/deadline checks remain the existing request gate. */
    if(gate(context)) goto done;
    *out=next;rc=0;
done:
    ctl_keeper_reading=0;return rc;
}
#endif
