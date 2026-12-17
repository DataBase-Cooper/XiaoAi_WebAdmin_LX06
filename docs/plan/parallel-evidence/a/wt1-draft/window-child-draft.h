/* T13 isolated parent-side lifecycle slice. No service and no new microphone.
 * Parent keeps only its own resource token; release must close/unlink that token,
 * never global CONTROL/QUESTION or the next epoch's tap. */
#ifndef LX06_WINDOW_CHILD_DRAFT_H
#define LX06_WINDOW_CHILD_DRAFT_H
#ifndef LX06_TEST_FIXTURE_ONLY
#error "isolated T13 draft; do not link into production"
#endif
#include "session-owner.h"
#include <sys/wait.h>
#include <sys/prctl.h>
struct wt1_child {
    pid_t pid;
    uint64_t ticks;
    int released;
    void *ctx;
    void (*release)(void *);
};
/* Call in forked child before acquiring ASR. Closes the fork/prctl parent-death race. */
static int wt1_child_parent(pid_t expected) {
    if(expected<=1 || prctl(PR_SET_PDEATHSIG,SIGKILL) || getppid()!=expected)return -1;
    return 0;
}
/* Parent created pid with fork and owns waitpid. Never adopt an arbitrary PID. */
static int wt1_child_adopt(struct wt1_child *c,pid_t pid,void (*release)(void *),void *ctx) {
    if(!c || pid<=1 || !release)return -1;
    memset(c,0,sizeof(*c));c->pid=pid;c->ticks=lx06_process_ticks((unsigned)pid);c->release=release;c->ctx=ctx;
    if(c->ticks)return 0;
    /* webd may already have reaped a very short-lived child. Still retire its
     * exact resource token, rather than leaking it on the missing /proc entry. */
    pid_t got=waitpid(pid,NULL,WNOHANG);
    if(got==pid || (got<0 && errno==ECHILD)) {
        c->released=1;c->release(c->ctx);return 0;
    }
    return -1;
}
static void wt1_child_release(struct wt1_child *c) {
    if(!c->released) {c->released=1;c->release(c->ctx);}
}
/* Nonblocking select-loop hook. ECHILD is terminal, never signal a recycled PID. */
static int wt1_child_reap(struct wt1_child *c,int cancel) {
    if(!c || !c->release)return -1;
    if(c->released)return 1;
    pid_t got=waitpid(c->pid,NULL,WNOHANG);
    if(got==c->pid || (got<0 && errno==ECHILD)) {wt1_child_release(c);return 1;}
    if(got<0)return errno==EINTR?0:-1;
    if(cancel && c->ticks && lx06_process_ticks((unsigned)c->pid)==c->ticks)kill(c->pid,SIGKILL);
    return 0;
}
#endif
