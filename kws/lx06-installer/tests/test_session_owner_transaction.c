/* Offline fixture: real session-run processes contend with the transaction. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <unistd.h>
#include "../hooks/xiaoai/session-owner-transaction.h"
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d: %s errno=%d\n",__LINE__,#x,errno); exit(1); } } while(0)
static const char *runner;
static int calls;
static int run_child(void) {
    pid_t p=fork(); CHECK(p>=0);
    if(!p) { execl(runner,runner,"run","fixture","true",(char *)NULL); _exit(127); }
    int s; CHECK(waitpid(p,&s,0)==p && WIFEXITED(s)); return WEXITSTATUS(s);
}
static int transaction(void *ctx) {
    (void)ctx; ++calls;
    CHECK(run_child()==75); /* actual independent session-run must be excluded */
    return 1;
}
int main(int argc,char **argv) {
    CHECK(argc==3); runner=argv[1];
    CHECK(lx06_session_transaction(transaction,NULL)==0 && calls==1);
    CHECK(run_child()==0);
    int ready[2],release[2]; CHECK(!pipe(ready) && !pipe(release));
    pid_t p=fork(); CHECK(p>=0);
    if(!p) {
        char r[32],w[32]; close(ready[0]); close(release[1]);
        snprintf(r,sizeof r,"%d",release[0]); snprintf(w,sizeof w,"%d",ready[1]);
        execl(runner,runner,"run","fixture","sh","-c",
              "eval 'printf x >&'\"$2\"; eval 'read v <&'\"$1\"", "sh",r,w,(char *)NULL);
        _exit(127);
    }
    close(ready[1]); close(release[0]); char c; CHECK(read(ready[0],&c,1)==1);
    CHECK(lx06_session_transaction(transaction,NULL)<0 && calls==1);
    CHECK(write(release[1],"x\n",2)==2); close(release[1]); close(ready[0]);
    int status; CHECK(waitpid(p,&status,0)==p && WIFEXITED(status) && WEXITSTATUS(status)==0);
    CHECK(lx06_session_transaction(NULL,NULL)<0 && errno==EINVAL);
    int bad=open(argv[2],O_WRONLY|O_TRUNC); CHECK(bad>=0);
    CHECK(write(bad,"bad",3)==3); CHECK(close(bad)==0);
    CHECK(lx06_session_transaction(transaction,NULL)<0 && calls==1);
    CHECK(unlink(argv[2])==0); CHECK(mkdir(argv[2],0700)==0);
    CHECK(lx06_session_transaction(transaction,NULL)<0 && calls==1);
    CHECK(rmdir(argv[2])==0);
    puts("session-owner transaction: PASS"); return 0;
}
