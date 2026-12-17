/* Isolated credential-preflight process owner; never installed by production.
 * No provider, account, token, HTTP, model or audio knowledge is present here.
 * An existing session-run lease authorizes a bounded script child. Only a
 * binary lease and a one-byte success/failure result enter private TMP.
 */
#define _GNU_SOURCE
#include <poll.h>
#include <signal.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <time.h>
#include "../../../hooks/xiaoai/session-owner.h"

static volatile sig_atomic_t stopped;
static void stop(int number) { (void)number; stopped=1; }
static uint64_t millis(void) {
    struct timespec ts;
    return clock_gettime(CLOCK_MONOTONIC,&ts) ? 0 :
        (uint64_t)ts.tv_sec*1000U+(uint64_t)ts.tv_nsec/1000000U;
}
struct process { unsigned pid,parent,sid; uint64_t birth; };
static int process_read(unsigned pid,struct process *out) {
    char path[64],data[2048]; snprintf(path,sizeof(path),"/proc/%u/stat",pid);
    int fd=open(path,O_RDONLY|O_CLOEXEC);
    if(fd<0) return -1;
    ssize_t bytes=read(fd,data,sizeof(data)-1); close(fd);
    if(bytes<=0) return -1;
    data[bytes]=0; char *p=strrchr(data,')');
    if(!p||p[1]!=' ') return -1;
    p+=2; memset(out,0,sizeof(*out));out->pid=pid;
    for(unsigned field=3;field<=22;field++) {
        char *end=strchr(p,' ');
        if(!end&&field!=22) return -1;
        if(field==4||field==6||field==22) {
            uint64_t value=0; char *q=p;
            while(q!=end&&*q) {
                if(*q<'0'||*q>'9'||value>(UINT64_MAX-(unsigned)(*q-'0'))/10U) return -1;
                value=value*10U+(unsigned)(*q++-'0');
            }
            if(q==p||(field!=22&&value>UINT32_MAX)) return -1;
            if(field==4) out->parent=(unsigned)value;
            else if(field==6) out->sid=(unsigned)value;
            else out->birth=value;
        }
        if(end) p=end+1;
    }
    return out->birth ? 0 : -1;
}
struct lease { struct lx06_session_record record; char route[LX06_SESSION_NAME_SIZE]; };
static int authorized(const char *route,struct lease *out) {
    memset(out,0,sizeof(*out));
    if(geteuid()!=0||!lx06_session_name_valid(route)||
       !lx06_session_identity(&out->record,out->route)||strcmp(route,out->route)) return 0;
    const struct lx06_session_record *r=&out->record;
    if(r->magic!=LX06_SESSION_MAGIC||r->supervisor<2||r->group<2||r->reserved<3||r->reserved>1024||
       lx06_process_ticks(r->supervisor)!=r->supervisor_ticks||!r->supervisor_ticks||!r->group_ticks) return 0;
    char path[64];LX06_SESSION_STATBUF original,inherited;
    snprintf(path,sizeof(path),"/proc/self/fd/%u",r->reserved);
    if(LX06_SESSION_STAT(LX06_SESSION_FILE,&original)||LX06_SESSION_STAT(path,&inherited)||
       original.st_dev!=inherited.st_dev||original.st_ino!=inherited.st_ino||
       !S_ISREG(original.st_mode)||original.st_uid!=0||(original.st_mode&0777)!=0600) return 0;
    /* Identity() also reports a live orphan; a preflight needs the lock itself. */
    int check=open(LX06_SESSION_FILE,O_RDWR|O_CLOEXEC|O_NOFOLLOW);
    if(check<0) return 0;
    int locked=flock(check,LOCK_EX|LOCK_NB);
    int held=locked<0&&(errno==EWOULDBLOCK||errno==EAGAIN); close(check);
    if(!held) return 0;
    struct process leader,first,current,again;
    if(process_read(r->group,&leader)||leader.birth!=r->group_ticks||leader.parent!=r->supervisor||
       process_read((unsigned)getpid(),&first)||first.sid!=leader.sid||first.birth<leader.birth) return 0;
    current=first;int found=0;
    for(unsigned depth=0;depth<32;depth++) {
        if(current.pid==leader.pid) { found=current.birth==leader.birth;break; }
        if(current.parent<2||current.parent==current.pid||current.sid!=leader.sid||current.birth<leader.birth) return 0;
        unsigned parent=current.parent;uint64_t birth=current.birth;
        if(process_read(parent,&current)||current.birth>birth) return 0;
    }
    return found&&!process_read(first.pid,&again)&&again.birth==first.birth&&again.sid==first.sid&&
        !process_read(leader.pid,&again)&&again.birth==leader.birth;
}
static int same_lease(const struct lease *expected,const char *route) {
    struct lease actual;
    return authorized(route,&actual)&&!memcmp(expected,&actual,sizeof(actual));
}
static int private_directory(const char *path) {
    /* Walk without following any symlink. /tmp alone may be root-sticky 1777. */
    if(!path||strncmp(path,"/tmp/",5)||strlen(path)>500) return -1;
    char copy[512];strcpy(copy,path+1);char *save=NULL,*part=strtok_r(copy,"/",&save);
    int fd=open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    unsigned depth=0;
    while(fd>=0&&part) {
        if(!strcmp(part,".")||!strcmp(part,"..")) { close(fd);return -1; }
        int next=openat(fd,part,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);close(fd);fd=next;
        if(fd<0) break;
        char proc[64];LX06_SESSION_STATBUF st;
        snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
        if(LX06_SESSION_STAT(proc,&st)||st.st_uid!=0||!S_ISDIR(st.st_mode)||
           (depth==0 ? (st.st_mode&07777)!=01777 : (st.st_mode&0022)!=0)) { close(fd);return -1; }
        depth++;part=strtok_r(NULL,"/",&save);
    }
    if(depth<2||fd<0) { if(fd>=0) close(fd);return -1; }
    char proc[64];LX06_SESSION_STATBUF final;
    snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    if(LX06_SESSION_STAT(proc,&final)||(final.st_mode&0777)!=0700) { close(fd);return -1; }
    return fd;
}
static int save_file(int dir,const char *name,const void *data,size_t bytes) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(fd<0) return -1;
    ssize_t count=write(fd,data,bytes);int rc=close(fd);
    return count==(ssize_t)bytes&&!rc ? 0 : -1;
}
static int load_file(int dir,const char *name,void *data,size_t bytes) {
    int fd=openat(dir,name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0) return -1;
    char proc[64];LX06_SESSION_STATBUF st;
    snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    int bad=LX06_SESSION_STAT(proc,&st)||!S_ISREG(st.st_mode)||st.st_uid!=0||
        (st.st_mode&0777)!=0600||st.st_size!=(off_t)bytes;
    ssize_t got=bad ? -1 : read(fd,data,bytes);close(fd);
    return got==(ssize_t)bytes ? 0 : -1;
}
static void drain(pid_t child) {
    /* The unreaped leader reserves this exact PID/PGID during both signals. */
    (void)kill(-child,SIGTERM);poll(NULL,0,100);(void)kill(-child,SIGKILL);
    while(waitpid(child,NULL,0)<0&&errno==EINTR) {}
    while(waitpid(-1,NULL,0)>0||errno==EINTR) {}
}
static int run_child(const char *route,const char *directory,const char *script) {
    struct lease owner;
    if(!authorized(route,&owner)||script[0]!='/'||!strrchr(script,'/')||strcmp(strrchr(script,'/')+1,route)) return 1;
    int dir=private_directory(directory);
    if(dir<0) return 1;
    struct process self;
    if(process_read((unsigned)getpid(),&self)||save_file(dir,"lease",&owner,sizeof(owner))||
       save_file(dir,"runner",&self,sizeof(self))||prctl(PR_SET_CHILD_SUBREAPER,1,0,0,0)) { close(dir);return 1; }
    pid_t parent=getppid();
    if(prctl(PR_SET_PDEATHSIG,SIGTERM)||getppid()!=parent) { close(dir);return 1; }
    pid_t runner=getpid(),child=fork();
    if(child<0) { close(dir);return 1; }
    if(!child) {
        close(dir);signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);signal(SIGHUP,SIG_DFL);
        if(setpgid(0,0)||prctl(PR_SET_PDEATHSIG,SIGTERM)||getppid()!=runner) _exit(126);
        execl("/bin/sh","sh",script,"--wake-auth-preflight",(char*)NULL);_exit(127);
    }
    (void)setpgid(child,child);int success=0;uint64_t deadline=millis()+45000U;
    while(!stopped&&millis()<deadline&&getppid()==parent&&same_lease(&owner,route)) {
        siginfo_t info;memset(&info,0,sizeof(info));
        if(waitid(P_PID,(id_t)child,&info,WEXITED|WNOHANG|WNOWAIT)) break;
        if(info.si_pid==child) { success=info.si_code==CLD_EXITED&&info.si_status==0;break; }
        poll(NULL,0,25);
    }
    drain(child);
    char result=success&&!stopped&&same_lease(&owner,route) ? '0' : '1';
    int saved=save_file(dir,"result",&result,1);close(dir);
    return !saved&&result=='0' ? 0 : 1;
}
int main(int argc,char **argv) {
    if(argc<3) return 2;
    signal(SIGTERM,stop);signal(SIGINT,stop);signal(SIGHUP,stop);
    struct lease owner;
    if(!authorized(argv[2],&owner)) return 1;
    if(argc==3&&!strcmp(argv[1],"--check")) return 0;
    if(argc==5&&!strcmp(argv[1],"--run")) return run_child(argv[2],argv[3],argv[4]);
    if(argc==4&&!strcmp(argv[1],"--cancel")) {
        int dir=private_directory(argv[3]);if(dir<0) return 1;
        struct lease saved;struct process target,actual;
        int valid=!load_file(dir,"lease",&saved,sizeof(saved))&&!memcmp(&owner,&saved,sizeof(saved))&&
            !load_file(dir,"runner",&target,sizeof(target))&&target.pid>1&&
            !process_read(target.pid,&actual)&&target.birth==actual.birth&&target.sid==actual.sid;
        close(dir);
        return valid&&same_lease(&owner,argv[2])&&kill((pid_t)target.pid,SIGTERM)==0 ? 0 : 1;
    }
    if(argc==4&&!strcmp(argv[1],"--lock")) {
        char *end=NULL;long fd=strtol(argv[3],&end,10);
        if(!end||*end||fd<3||fd>1024||(unsigned long)fd==owner.record.reserved) return 2;
        uint64_t deadline=millis()+45000U;
        while(!stopped&&millis()<deadline&&same_lease(&owner,argv[2])) {
            if(!flock((int)fd,LOCK_EX|LOCK_NB)) return 0;
            if(errno!=EWOULDBLOCK&&errno!=EAGAIN&&errno!=EINTR) return 1;
            poll(NULL,0,25);
        }
        return 1;
    }
    if(argc==4&&!strcmp(argv[1],"--barrier")) {
        int dir=private_directory(argv[3]);if(dir<0) return 1;
        uint64_t deadline=millis()+45000U;int rc=1;
        while(!stopped&&millis()<deadline&&same_lease(&owner,argv[2])) {
            struct lease saved;char result=0;
            if(!load_file(dir,"lease",&saved,sizeof(saved))) {
                if(memcmp(&owner,&saved,sizeof(saved))) break;
                if(!load_file(dir,"result",&result,1)) { rc=result=='0' ? 0 : 1;break; }
            }
            poll(NULL,0,25);
        }
        close(dir);return rc;
    }
    return 2;
}
