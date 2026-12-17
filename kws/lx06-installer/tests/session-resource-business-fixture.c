/* Local controlled nonempty work, with an adopted cross-group descendant. */
#define _GNU_SOURCE
#include "session-owner.h"
#include <assert.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/wait.h>
#include <sys/socket.h>
static void file(const char *base,const char *name,const char *value){
    char p[1024];assert(snprintf(p,sizeof p,"%s/%s",base,name)>0);
    int f=open(p,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,0600);assert(f>=0);
    assert(write(f,value,strlen(value))==(ssize_t)strlen(value));assert(!close(f));
}
int main(int argc,char **argv){
    assert(argc==4);const char *mode=argv[1],*base=argv[2];int proof=atoi(argv[3]);
    /* Before any fixture file open can reuse a closed descriptor. */
    assert(!getenv("LX06_SESSION_PROOF_FD"));
    if(proof>=3){errno=0;assert(fcntl(proof,F_GETFD)<0&&errno==EBADF);}
    file(base,"business-started","actual work before controlled completion\n");
    if(!strcmp(mode,"export-lease")){
        int auxiliary=atoi(getenv("LX06_TEST_LEASE_EXPORT_FD"));assert(auxiliary>=3);
        int f=open(LX06_SESSION_FILE,O_RDONLY|O_CLOEXEC);assert(f>=0);struct lx06_session_record r;
        assert(read(f,&r,sizeof r)==(ssize_t)sizeof r);close(f);int lease=(int)r.reserved;
        char byte='x';struct iovec vector={&byte,1};unsigned char control[CMSG_SPACE(sizeof(int))];memset(control,0,sizeof control);
        struct msghdr message={.msg_iov=&vector,.msg_iovlen=1,.msg_control=control,.msg_controllen=sizeof control};
        struct cmsghdr *c=CMSG_FIRSTHDR(&message);c->cmsg_level=SOL_SOCKET;c->cmsg_type=SCM_RIGHTS;c->cmsg_len=CMSG_LEN(sizeof(int));memcpy(CMSG_DATA(c),&lease,sizeof lease);
        assert(sendmsg(auxiliary,&message,MSG_NOSIGNAL)==1);close(auxiliary);
        file(base,"export-ready","original lease OFD duplicated to controlled observer\n");
    }
    int descendant=!strcmp(mode,"descendant")||!strcmp(mode,"early-unlock");
    if(descendant){int ready[2];assert(!pipe(ready));pid_t p=fork();assert(p>=0);
        if(p){close(ready[1]);char value;assert(read(ready[0],&value,1)==1);close(ready[0]);return 0;}
        close(ready[0]);assert(setsid()>0);assert(signal(SIGTERM,SIG_IGN)!=SIG_ERR);
        int f=open(LX06_SESSION_FILE,O_RDONLY|O_CLOEXEC);assert(f>=0);struct lx06_session_record r;
        assert(read(f,&r,sizeof(r))==(ssize_t)sizeof(r));close(f);
        if(!strcmp(mode,"early-unlock"))assert(!flock((int)r.reserved,LOCK_UN));
        close((int)r.reserved);file(base,"descendant-ready","adopted work owns no session lease FD\n");
        assert(write(ready[1],"1",1)==1);close(ready[1]);
    }
    char release[1024];assert(snprintf(release,sizeof release,"%s/release",base)>0);
    for(unsigned i=0;i<1000;i++){
        if(access(release,F_OK)==0){file(base,"business-finished","actual work completed\n");return 0;}
        usleep(5000);
    }
    return 91;
}
