/* Probe only the local resident helper, never a cloud-selected executable. */
#ifndef LX06_MEMORY_ROUTE_H
#define LX06_MEMORY_ROUTE_H
#include <signal.h>
#include <sys/wait.h>
#include <time.h>
#ifndef LX06_MEMORY_DIR
#define LX06_MEMORY_DIR "/tmp/lx06-memory-v1"
#endif
static inline int memory_match(const char *utterance) {
    struct stat st;
    if (!utterance || !*utterance || strlen(utterance)>420 ||
        lstat(LX06_MEMORY_DIR,&st) || !S_ISDIR(st.st_mode) ||
        st.st_uid!=geteuid() || (st.st_mode & 0077) ||
        access(LX06_MEMORY_DIR "/engine",X_OK)) return 0;
    pid_t pid=fork();
    if (!pid) {
        char *args[]={"engine","match","probe",(char *)utterance,NULL};
        char *env[]={"PATH=/usr/bin:/bin",NULL};
        execve(LX06_MEMORY_DIR "/engine",args,env);
        _exit(127);
    }
    if (pid<0) return 0;
    for(int i=0;i<50;i++){
        int status;
        pid_t p=waitpid(pid,&status,WNOHANG);
        if(p==pid)return WIFEXITED(status)&&WEXITSTATUS(status)==0;
        if(p<0 && errno!=EINTR)return 0;
        struct timespec pause={0,2000000};
        nanosleep(&pause,NULL);
    }
    kill(pid,SIGKILL);
    while(waitpid(pid,NULL,0)<0 && errno==EINTR){}
    return 0;
}
#endif
