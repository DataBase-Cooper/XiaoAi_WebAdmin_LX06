/* Synthetic fsync failures, no changes to original writer implementation. */
#include "token-sync.c"
static int ts_test_fsync_at,ts_test_fsync_calls;
int __real_fsync(int);
int __wrap_fsync(int fd) {
    if(++ts_test_fsync_calls==ts_test_fsync_at){errno=EIO;return -1;}
    return __real_fsync(fd);
}
void ts_test_fault(int at){ts_test_fsync_at=at;ts_test_fsync_calls=0;}
#ifdef TS_NATIVE_RUNNER
#include <assert.h>
#include <dirent.h>
static int ts_fd_count(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d))n++;
    closedir(d);return n;
}
static int ts_current(void *ctx){(void)ctx;return 1;}
int main(int argc,char **argv) {
    assert(argc==3);int scripts=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    int dir=open(argv[2],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(scripts>=0&&dir>=0);
    int descriptors=ts_fd_count();
    const char *keys[]={"host","ca_file","token","spki","phone_allowlist","speaker_allowlist","port"};
    for(int i=0;i<20;i++) {
        struct ts_session *s=ts_open(scripts,dir,"sample.sh",keys);assert(s);
        char body[256];snprintf(body,sizeof(body),"{\"action\":\"save\",\"values\":{\"token\":\"%032u\"}}",(unsigned)i);
        struct ts_profile p={0};int ready=-1;int fault=i%3;
        ts_test_fault(fault);int rc=ts_save(s,body,ts_current,NULL,&p,&ready);
        assert(rc==(fault==1?-1:fault==2?1:0));assert(ready==(!fault));
        if(ready)assert(p.port==18765&&strlen(p.token)==32);
        else {struct ts_profile empty={0};assert(!memcmp(&p,&empty,sizeof(p)));}
        memset(&p,0,sizeof(p));ts_close(s);assert(ts_fd_count()==descriptors);
    }
    close(dir);close(scripts);puts("20 original token save lifecycles, fsync refusal/ambiguity, FD stable");return 0;
}
#endif
