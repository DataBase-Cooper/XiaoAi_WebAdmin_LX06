#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
int __real_execv(const char *,char *const[]);
int __real_execvp(const char *,char *const[]);
int __real_setenv(const char *,const char *,int);
static void change(const char *mode){
    const char *source=getenv("FIXTURE_SOURCE"),*replacement=getenv("FIXTURE_REPLACEMENT");
    if(!strcmp(mode,"rename"))assert(source&&replacement&&!rename(replacement,source));
    else if(!strcmp(mode,"write")){
        assert(source&&replacement);int from=open(replacement,O_RDONLY),to=open(source,O_WRONLY|O_TRUNC);assert(from>=0&&to>=0);
        char bytes[4096];ssize_t n;
        while((n=read(from,bytes,sizeof bytes))>0){ssize_t at=0;while(at<n){ssize_t done=write(to,bytes+at,(size_t)(n-at));assert(done>0);at+=done;}}
        assert(!n&&!close(from)&&!close(to));
    }else if(!strcmp(mode,"record")){
        const char *record=getenv("FIXTURE_RECORD"),*next=getenv("FIXTURE_NEXT_RECORD");assert(record&&next&&!rename(next,record));
    }else assert(!strcmp(mode,"fail"));
}
int __wrap_setenv(const char *name,const char *value,int overwrite){
    int rc=__real_setenv(name,value,overwrite);const char *mode=getenv("FIXTURE_DURING_OVERLAY");
    if(mode&&!strcmp(name,"DEMO_MESSAGE")){char copy[32];assert(strlen(mode)<sizeof copy);strcpy(copy,mode);unsetenv("FIXTURE_DURING_OVERLAY");change(copy);}
    return rc;
}
static int before_exec(int bound){
    if(bound){
        struct stat st;assert(!fstat(9,&st));int flags=fcntl(9,F_GETFD);assert(flags>=0&&!(flags&FD_CLOEXEC));
        const char *log=getenv("FIXTURE_FD_LOG");assert(log);FILE *f=fopen(log,"a");assert(f);
        fprintf(f,"{\"inode\":%llu,\"offset\":%lld,\"cloexec\":%d}\n",(unsigned long long)st.st_ino,(long long)lseek(9,0,SEEK_CUR),!!(flags&FD_CLOEXEC));assert(!fclose(f));
    }
    const char *mode=getenv("FIXTURE_AT_EXEC");if(!mode)return 0;
    char copy[32];assert(strlen(mode)<sizeof copy);strcpy(copy,mode);unsetenv("FIXTURE_AT_EXEC");change(copy);
    if(!strcmp(copy,"fail")){errno=ENOENT;return -1;}return 0;
}
int __wrap_execv(const char *file,char *const argv[]){
    assert(!strcmp(file,"/bin/sh"));if(before_exec(1))return -1;
    const char *busybox=getenv("FIXTURE_BUSYBOX");return __real_execv(busybox?busybox:file,argv);
}
int __wrap_execvp(const char *file,char *const argv[]){
    if(before_exec(0))return -1;return __real_execvp(file,argv);
}
