/* Actual original deadline-candidate lk_call; private START-only host peer. */
#ifndef LX06_KEEPER_START_FIXTURE
#error "keeper START client is fixture-only"
#endif
#define _GNU_SOURCE
#include "keeper_client.h"
#include <assert.h>
#include <dirent.h>
#include <stdio.h>
static int fd_count(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;struct dirent *e;
    while((e=readdir(d)))if(e->d_name[0]!='.')n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==2);
    struct lk_request q={0},before;struct lk_reply r;
    q.magic=LK_MAGIC;q.action=LK_START;q.flags=LK_LOG_OFF;q.argc=5;
    strcpy(q.name,"ext-00000000000000000000000000000000");
    const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/example/input.json",
                        "/data/uploads/example.sh","example-action"};
    for(unsigned i=0;i<5;i++)strcpy(q.argv[i],args[i]);
    if(!strcmp(argv[1],"invalid"))q.reserved=1;
    before=q;memset(&r,0xa5,sizeof(r));int n=fd_count();
    int rc=lk_call(&q,&r,1000),error=rc?errno:0;
    int cleared=1;for(unsigned i=0;i<sizeof(r);i++)if(((unsigned char *)&r)[i])cleared=0;
    assert(!memcmp(&before,&q,sizeof(q))&&fd_count()==n);
    printf("rc=%d error=%d cleared=%d pid=%lld ticks=%llu jobs=%u job_pid=%lld job_ticks=%llu uid=%u fd_delta=0\n",
        rc,error,cleared,(long long)r.pid,(unsigned long long)r.start_ticks,r.jobs,
        (long long)r.job[0].pid,(unsigned long long)r.job[0].start_ticks,r.job[0].uid);
    return 0;
}
