#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

int named_publish(int dir, const void *bytes, size_t len);
#define C(x) do { if (!(x)) { fprintf(stderr,"line %d: %s errno=%d\n",__LINE__,#x,errno); exit(1); } } while(0)
static void content(int d,const char *n,const char *expected) {
    char b[64]={0}; int f=openat(d,n,O_RDONLY|O_NOFOLLOW); ssize_t k;
    C(f>=0); k=read(f,b,sizeof(b)); C(k==(ssize_t)strlen(expected)); C(memcmp(b,expected,(size_t)k)==0); C(close(f)==0);
}
int main(int argc,char **argv) {
    int d,f; C(argc==2); C(chdir(argv[1])==0); C(mkdir("fixture",0700)==0);
    d=open("fixture",O_DIRECTORY|O_RDONLY); C(d>=0);
    C(named_publish(d,"complete",8)==0); content(d,".owned-manifest","complete");
    C(faccessat(d,".owned-stage",F_OK,0)<0 && errno==ENOENT);
    C(named_publish(d,"different",9)<0); content(d,".owned-manifest","complete");
    C(unlinkat(d,".owned-manifest",0)==0);
    f=openat(d,".owned-stage",O_CREAT|O_EXCL|O_WRONLY,0600); C(f>=0); C(write(f,"stale",5)==5); C(close(f)==0);
    C(named_publish(d,"complete",8)<0); content(d,".owned-stage","stale");
    C(faccessat(d,".owned-manifest",F_OK,0)<0 && errno==ENOENT);
    C(unlinkat(d,".owned-stage",0)==0);
    C(symlinkat("victim",d,".owned-stage")==0); C(named_publish(d,"complete",8)<0);
    { struct stat st; C(fstatat(d,".owned-stage",&st,AT_SYMLINK_NOFOLLOW)==0 && S_ISLNK(st.st_mode)); }
    C(close(d)==0); puts("named publication tests passed"); return 0;
}
