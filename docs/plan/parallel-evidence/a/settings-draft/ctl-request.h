/* T24 native HTTP-owner adapter. No production registration or timeout policy. */
#ifndef LX06_CTL_REQUEST_DRAFT_H
#define LX06_CTL_REQUEST_DRAFT_H
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "T24 request adapter is fixture-only"
#endif
#include <sys/types.h>
#include <time.h>

enum ctl_request_result {
    CTL_REQUEST_OK=0, CTL_REQUEST_CANCELLED=1, CTL_REQUEST_DEADLINE=2,
    CTL_REQUEST_CONTROL=3, CTL_REQUEST_USED=4, CTL_REQUEST_DEPENDENCY=5
};
struct ctl_http_request;
struct ctl_http_slot { struct ctl_http_request *active; };
typedef int (*ctl_request_clock)(void *,struct timespec *);
typedef int (*ctl_request_dependency)(void *);
/* Zero-initialize both objects. Owner retains them and the borrowed fd until
 * finish; no copying/moving, concurrent use, or callbacks after finish. A new
 * request uses a different object until the previous request has finished. */
struct ctl_http_request {
    struct ctl_http_slot *slot;
    int fd,state,reason,in_gate;
    dev_t device;
    ino_t inode;
    mode_t mode;
    struct timespec deadline;
    ctl_request_clock clock;
    void *clock_ctx;
    ctl_request_dependency dependency;
    void *dependency_ctx;
};
int ctl_http_request_begin(struct ctl_http_request *,struct ctl_http_slot *,int,
                           const struct timespec *,ctl_request_clock,void *,
                           ctl_request_dependency,void *);
void ctl_http_request_cancel(struct ctl_http_request *);
void ctl_http_slot_cancel(struct ctl_http_slot *);
int ctl_http_request_start(struct ctl_http_request *);
/* Pass this function and the request directly to the existing native gate.
 * dependency uses the existing owner's 0=current convention, not a new lease.
 * It is checked between two request checks and must not retain any pointers. */
int ctl_http_request_gate(void *);
void ctl_http_request_finish(struct ctl_http_request *);
int ctl_http_request_finished(const struct ctl_http_request *);
#endif
