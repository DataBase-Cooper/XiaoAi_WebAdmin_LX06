#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
int named_publish(int, const void *, size_t);
int __real_fsync(int);
static int fail_dir, hits;
int __wrap_fsync(int fd) {
    struct stat st;
    if (fstat(fd,&st)<0) return -1;
    if ((S_ISDIR(st.st_mode) ? 1 : 0) == fail_dir) { ++hits; errno=EIO; return -1; }
    return __real_fsync(fd);
}
#define C(x) do { if (!(x)) { fprintf(stderr,"line %d: %s errno=%d\n",__LINE__,#x,errno); exit(1); } } while(0)
static void check(int d,const char *name) { char b[5]={0}; int f=openat(d,name,O_RDONLY|O_NOFOLLOW); C(f>=0); C(read(f,b,4)==4); C(memcmp(b,"data",4)==0); C(close(f)==0); }
int main(int argc,char **argv) {
    int d; C(argc==2); C(chdir(argv[1])==0); C(mkdir("fault",0700)==0); d=open("fault",O_DIRECTORY|O_RDONLY); C(d>=0);
    fail_dir=0; C(named_publish(d,"data",4)<0 && errno==EIO && hits==1); check(d,".owned-stage"); C(faccessat(d,".owned-manifest",F_OK,0)<0 && errno==ENOENT);
    C(named_publish(d,"data",4)<0); check(d,".owned-stage"); C(unlinkat(d,".owned-stage",0)==0);
    hits=0; fail_dir=1; C(named_publish(d,"data",4)<0 && errno==EIO && hits==1); check(d,".owned-manifest"); C(faccessat(d,".owned-stage",F_OK,0)<0 && errno==ENOENT);
    C(named_publish(d,"other",5)<0); check(d,".owned-manifest"); C(close(d)==0); puts("named publication fsync fault tests passed"); return 0;
}
