/* HOST ONLY native failures against the same original STATUS peer. */
#ifndef LX06_KEEPER_SESSION_FIXTURE
#error "extension budget probe is fixture-only"
#endif
#include "test-extension-budget-client.c"
#include <dirent.h>
#include <stdio.h>
static int rxb_clear(const void *bytes,size_t size) {
    const unsigned char *p=bytes;
    for(size_t i=0;i<size;i++)if(p[i])return 0;
    return 1;
}
static int rxb_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int count=0;struct dirent *e;
    while((e=readdir(d)))if(e->d_name[0]!='.')count++;
    assert(!closedir(d));return count;
}
int main(void) {
    struct lk_request q={0};q.magic=LK_MAGIC;q.action=LK_STATUS;
    struct lk_reply r;int baseline=rxb_fds(),cases=0;
    memset(&r,0xa5,sizeof(r));
    assert(rxx_exchange(&q,&r,500)<0&&errno==EACCES&&rxb_clear(&r,sizeof(r)));cases++;
    assert(rxb_config(0,3)<0&&errno==EINVAL&&!rxb.active);cases++;
    assert(rxb_config(1000,0)<0&&errno==EINVAL&&!rxb.active);cases++;
    assert(!rxb_config(INT64_MAX,3));
    assert(rxb_begin()<0&&errno==EOVERFLOW&&!rxb.active);cases++;
    assert(!rxb_config(2000,3)&&!rxb_begin());int64_t until=rxb.until;
    assert(rxb_begin()<0&&errno==EBUSY&&rxb.until==until);
    assert(rxb_config(10000,100)<0&&errno==EBUSY&&rxb.until==until);cases++;
    for(int i=0;i<3;i++)assert(!rxx_exchange(&q,&r,500)&&r.magic==LK_MAGIC&&rxb.until==until);
    assert(rxx_exchange(&q,&r,500)<0&&errno==E2BIG&&rxb_clear(&r,sizeof(r)));
    assert(rxb.used==3&&rxb_finish()<0&&errno==E2BIG&&!rxb.active);cases++;
    for(int kind=1;kind<=3;kind++) {
        assert(!rxb_config(2000,128)&&!rxb_begin());
        assert(!rxx_exchange(&q,&r,500));unsigned used=rxb.used;
        rxb_fault(kind==3?1:kind,kind==3?-1000000:kind==1?10000:1);
        assert(rxx_exchange(&q,&r,500)<0&&errno==(kind==1?ETIMEDOUT:EIO));
        assert(rxb.used==used&&rxb_clear(&r,sizeof(r)));
        rxb_fault(kind==2?2:1,0);
        assert(rxb_current()<0&&rxx_exchange(&q,&r,500)<0&&rxb.used==used);
        assert(rxb_finish()<0&&!rxb.active);cases++;
    }
    assert(!rxb_config(2000,128));rxb_fault(3,3000);assert(!rxb_begin());
    assert(rxx_exchange(&q,&r,500)<0&&errno==ETIMEDOUT&&rxb_clear(&r,sizeof(r))&&rxb.used==1);
    rxb_fault(1,0);rxb_fault(3,0);
    assert(rxx_exchange(&q,&r,500)<0&&rxb.used==1&&rxb_finish()<0);cases++;
    assert(!rxb_config(2000,128)&&!rxb_begin());rxb_fault(3,1);
    /* A successful per-RPC exchange consumes time in the shared owner. */
    for(int i=0;i<20;i++)assert(!rxx_exchange(&q,&r,500));
    assert(rxb.used==20&&!rxb_finish()&&!rxb.active);cases++;
    assert(!rxb_config(2000,128)&&!rxb_begin());
    assert(rxx_exchange(&q,&r,0)<0&&errno==EINVAL&&rxb.used==0&&rxb_clear(&r,sizeof(r)));
    assert(rxb_finish()<0);cases++;
    assert(!rxb_config(2000,128)&&!rxb_begin());q.action=LK_STOP;
    assert(rxb_call(&q,&r,500)<0&&errno==EINVAL&&rxb.used==0&&rxb_clear(&r,sizeof(r)));
    assert(rxb_finish()<0);q.action=LK_STATUS;cases++;
    assert(!rxb_config(2000,128)&&!rxb_begin());
    assert(!rxx_exchange(&q,&r,500)&&!rxb_finish());cases++;
    assert(rxb_current()<0&&errno==EACCES&&!rxb.active&&rxb_fds()==baseline);
    printf("budget_cases=%d fd_delta=0 sticky_failure=1 same_absolute_deadline=1 actual_status_rpc=28\n",cases);
    return 0;
}
