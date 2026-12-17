/* Original deadline candidate, compiled separately to preserve its exact ABI. */
#ifndef LX06_KEEPER_SESSION_FIXTURE
#error "extension exchange client is fixture-only"
#endif
#define _GNU_SOURCE
#include "keeper_client.h"
#include <assert.h>
#include <stdlib.h>
static uint64_t calls,start_calls,status_calls,elapsed_ns,max_ns;
static uint64_t rxx_clock_ns(void) {
    struct timespec value;assert(!clock_gettime(CLOCK_MONOTONIC,&value));
    return (uint64_t)value.tv_sec*UINT64_C(1000000000)+(uint64_t)value.tv_nsec;
}
uint64_t rxx_metric(int key) {
    switch(key) {case 0:return calls;case 1:return start_calls;case 2:return status_calls;
        case 3:return elapsed_ns;case 4:return max_ns;default:abort();}
}
int rxx_exchange(const struct lk_request *q,struct lk_reply *r,int timeout) {
    assert(q->action==LK_START||q->action==LK_STATUS);
    uint64_t before=rxx_clock_ns();int rc=lk_call(q,r,timeout),saved=errno;
    uint64_t elapsed=rxx_clock_ns()-before;calls++;elapsed_ns+=elapsed;
    if(elapsed>max_ns)max_ns=elapsed;
    if(q->action==LK_START)start_calls++;else status_calls++;
    errno=saved;return rc;
}
int64_t rxx_now(void) {return lk_now_ms();}
int rxx_start(const struct lk_request *q,struct lk_reply *r,void *ctx) {
    (void)ctx;assert(q->action==LK_START);return rxx_exchange(q,r,500);
}
int rxx_status(struct lk_reply *r,void *ctx) {
    (void)ctx;struct lk_request q={0};q.magic=LK_MAGIC;q.action=LK_STATUS;
    return rxx_exchange(&q,r,500);
}
void rxx_control(const char *command) {
    const char *value=getenv("LX06_SESSION_CONTROL_FD");assert(value);
    int fd=atoi(value);char reply[512];
    assert(send(fd,command,strlen(command),MSG_NOSIGNAL)==(ssize_t)strlen(command));
    struct pollfd p={fd,POLLIN,0};assert(poll(&p,1,2000)>0);
    assert(recv(fd,reply,sizeof(reply),MSG_TRUNC)>0);
}
