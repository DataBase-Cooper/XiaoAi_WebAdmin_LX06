#define _POSIX_C_SOURCE 200809L
#include "ctl-request.h"
#include <sys/socket.h>
#include <sys/stat.h>
#include <poll.h>
#include <stddef.h>

enum { REQUEST_EMPTY, REQUEST_READY, REQUEST_RUNNING, REQUEST_FINISHED };
static int request_time_valid(const struct timespec *t) {
    return t&&t->tv_sec>=0&&t->tv_nsec>=0&&t->tv_nsec<1000000000L;
}
static int request_system_clock(void *ctx,struct timespec *out) {
    (void)ctx; return clock_gettime(CLOCK_MONOTONIC,out);
}
static int request_refuse(struct ctl_http_request *r,int reason) {
    if(!r->reason) r->reason=reason;
    return r->reason;
}
void ctl_http_request_cancel(struct ctl_http_request *r) {
    if(r&&(r->state==REQUEST_READY||r->state==REQUEST_RUNNING))
        (void)request_refuse(r,CTL_REQUEST_CANCELLED);
}
void ctl_http_slot_cancel(struct ctl_http_slot *slot) {
    if(slot) { ctl_http_request_cancel(slot->active); slot->active=NULL; }
}
int ctl_http_request_begin(struct ctl_http_request *r,struct ctl_http_slot *slot,int fd,
                           const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
                           ctl_request_dependency dependency,void *dependency_ctx) {
    struct stat st; int type=0; socklen_t n=sizeof(type);
    /* Validate completely before cancelling the currently authorized request. */
    if(!r||!slot||(r->state!=REQUEST_EMPTY&&r->state!=REQUEST_FINISHED)||
       !request_time_valid(deadline)||fd<0||fstat(fd,&st)||!S_ISSOCK(st.st_mode)||
       getsockopt(fd,SOL_SOCKET,SO_TYPE,&type,&n)||n!=sizeof(type)||type!=SOCK_STREAM)
        return CTL_REQUEST_CONTROL;
    struct ctl_http_request next={.slot=slot,.fd=fd,.state=REQUEST_READY,
        .device=st.st_dev,.inode=st.st_ino,.mode=st.st_mode,.deadline=*deadline,
        .clock=clock?clock:request_system_clock,.clock_ctx=clock_ctx,
        .dependency=dependency,.dependency_ctx=dependency_ctx};
    ctl_http_slot_cancel(slot);
    *r=next; slot->active=r;
    return CTL_REQUEST_OK;
}
static int request_check(struct ctl_http_request *r) {
    struct stat st; struct timespec now={0};
    if(r->state!=REQUEST_RUNNING) return CTL_REQUEST_USED;
    if(r->reason) return r->reason;
    if(r->slot->active!=r) return request_refuse(r,CTL_REQUEST_CANCELLED);
    if(fstat(r->fd,&st)||st.st_dev!=r->device||st.st_ino!=r->inode||st.st_mode!=r->mode)
        return request_refuse(r,CTL_REQUEST_CANCELLED);
    /* Never read/peek, consume SO_ERROR, dup/close, or change socket flags.
     * A readable FIN alone is compatible with a valid response half-close. */
    struct pollfd p={.fd=r->fd,.events=0};
    if(poll(&p,1,0)<0) return request_refuse(r,CTL_REQUEST_CONTROL);
    if(p.revents&(POLLERR|POLLHUP|POLLNVAL)) return request_refuse(r,CTL_REQUEST_CANCELLED);
    if(r->clock(r->clock_ctx,&now)||!request_time_valid(&now))
        return request_refuse(r,CTL_REQUEST_CONTROL);
    /* The injected clock is synchronous too; it may retire this slot. */
    if(r->state!=REQUEST_RUNNING) return CTL_REQUEST_USED;
    if(r->reason) return r->reason;
    if(r->slot->active!=r) return request_refuse(r,CTL_REQUEST_CANCELLED);
    if(now.tv_sec>r->deadline.tv_sec||
       (now.tv_sec==r->deadline.tv_sec&&now.tv_nsec>=r->deadline.tv_nsec))
        return request_refuse(r,CTL_REQUEST_DEADLINE);
    return CTL_REQUEST_OK;
}
int ctl_http_request_start(struct ctl_http_request *r) {
    if(!r||r->state!=REQUEST_READY) return CTL_REQUEST_USED;
    r->state=REQUEST_RUNNING; /* Every attempt is consumed, including refusal. */
    return request_check(r);
}
int ctl_http_request_gate(void *ctx) {
    struct ctl_http_request *r=ctx; int rc;
    if(!r||r->state!=REQUEST_RUNNING) return CTL_REQUEST_USED;
    if(r->in_gate) return request_refuse(r,CTL_REQUEST_CONTROL);
    r->in_gate=1;
    rc=request_check(r);
    if(!rc&&r->dependency) {
        int dependency=r->dependency(r->dependency_ctx);
        rc=request_check(r); /* Cancellation/expiry during dependency validation. */
        if(!rc&&dependency) rc=request_refuse(r,CTL_REQUEST_DEPENDENCY);
    }
    r->in_gate=0; return rc;
}
void ctl_http_request_finish(struct ctl_http_request *r) {
    if(!r||r->state==REQUEST_EMPTY||r->state==REQUEST_FINISHED) return;
    /* No post-rename check: close/cancel cannot undo an already committed save.
     * An old finally must not detach a newer request in this slot. */
    if(r->slot->active==r) r->slot->active=NULL;
    r->state=REQUEST_FINISHED;
}
int ctl_http_request_finished(const struct ctl_http_request *r) {
    return r&&r->state==REQUEST_FINISHED;
}
