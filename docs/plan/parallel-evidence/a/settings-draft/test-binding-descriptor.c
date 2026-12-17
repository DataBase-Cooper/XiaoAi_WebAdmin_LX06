/* TMP-only fault injection. No product hook or process-wide permanent limit. */
#include <stdarg.h>
#include <sys/resource.h>
static char bd_wake[4096];
static int bd_mode,bd_hits,bd_error,bd_close_error,bd_own_left,bd_foreign_left;
static int bd_original=-1,bd_fill[1024],bd_count,bd_limited,bd_full,bd_remove_fault,bd_removes;
static struct rlimit bd_limit;
static void (*bd_event)(int);
static int bd_in_event;
int __real_fcntl(int,int,...);
int __real_close(int);
int __real_unlinkat(int,const char *,int);
#ifdef BD_UNINSTALL
int bd_prior_unlinkat(int,const char *,int);
#endif
void bd_config(const char *wake,int mode,int remove_fault) {
    assert(!bd_limited&&!bd_count&&bd_original<0&&strlen(wake)<sizeof(bd_wake));
    strcpy(bd_wake,wake);bd_mode=mode;bd_remove_fault=remove_fault;
    bd_hits=bd_error=bd_close_error=bd_own_left=bd_foreign_left=bd_full=bd_removes=0;
}
void bd_callback(void (*callback)(int)) {bd_event=callback;}
int bd_value(int i) {
    int v[]={bd_hits,bd_error,bd_close_error,bd_own_left,bd_foreign_left,bd_full,bd_removes,
             bd_original>=0||bd_limited||bd_count};
    return i<0||i>7?-1:v[i];
}
static int bd_target(int fd) {
    char proc[80],path[4200],wanted[4200];snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    ssize_t n=readlink(proc,path,sizeof(path)-1);if(n<0)return 0;path[n]=0;
    snprintf(wanted,sizeof(wanted),"%s/official_bind.tmp",bd_wake);return !strcmp(path,wanted);
}
static void bd_exhaust(void) {
    /* Leave hard limit intact. Fill holes under a small temporary soft limit;
     * F_DUPFD's minimum remains valid, so the KERNEL returns EMFILE, not EINVAL.
     * Keep every filler until original writer close: cleanup has no spare fd. */
    DIR *d=opendir("/proc/self/fd");assert(d);struct dirent *e;int highest=3;
    while((e=readdir(d))) {char *end;long n=strtol(e->d_name,&end,10);if(!*end&&n>highest)highest=(int)n;}
    assert(!closedir(d)&&highest+8<1024&&!getrlimit(RLIMIT_NOFILE,&bd_limit));
    struct rlimit limit=bd_limit;limit.rlim_cur=(rlim_t)(highest+8);
    assert(limit.rlim_cur<=bd_limit.rlim_cur&&!setrlimit(RLIMIT_NOFILE,&limit));bd_limited=1;
    for(;;) {int f=open("/dev/null",O_RDONLY|O_CLOEXEC);if(f<0){assert(errno==EMFILE);break;}
        assert(bd_count<1024);bd_fill[bd_count++]=f;}
    bd_full=1;
}
int __wrap_fcntl(int fd,int command,...) {
    if(command==F_GETFD||command==F_GETFL)return __real_fcntl(fd,command);
    va_list args;va_start(args,command);int arg=va_arg(args,int);va_end(args);
    assert(command==F_DUPFD_CLOEXEC||command==F_SETFD||command==F_SETFL);
    if(command!=F_DUPFD_CLOEXEC||!bd_mode||!bd_target(fd))return __real_fcntl(fd,command,arg);
    bd_hits++;assert(bd_original<0);bd_original=fd;
    if(bd_event){bd_in_event=1;bd_event(3000);bd_in_event=0;}
    if(bd_mode==3) {bd_exhaust();assert(__real_fcntl(fd,command,arg)==-1&&errno==EMFILE);}
    else errno=bd_mode==2?ENFILE:EMFILE;
    bd_error=errno;return -1;
}
int __wrap_unlinkat(int dir,const char *name,int flags) {
    if(bd_original>=0&&!bd_in_event&&!strcmp(name,"official_bind.tmp")) {
        bd_removes++;if(bd_remove_fault){errno=EACCES;return -1;}
    }
#ifdef BD_UNINSTALL
    return bd_prior_unlinkat(dir,name,flags);
#else
    return __real_unlinkat(dir,name,flags);
#endif
}
int __wrap_close(int fd) {
    if(fd!=bd_original)return __real_close(fd);
    int saved=errno;struct stat original,named;char path[4200];
    assert(!fstat(fd,&original));snprintf(path,sizeof(path),"%s/official_bind.tmp",bd_wake);
    if(!lstat(path,&named)) {
        bd_own_left=named.st_dev==original.st_dev&&named.st_ino==original.st_ino;
        bd_foreign_left=!bd_own_left;
    } else assert(errno==ENOENT);
    bd_close_error=saved;int rc=__real_close(fd);bd_original=-1;
    if(bd_limited) {assert(!setrlimit(RLIMIT_NOFILE,&bd_limit));bd_limited=0;}
    while(bd_count)assert(!__real_close(bd_fill[--bd_count]));
    errno=saved;return rc;
}
