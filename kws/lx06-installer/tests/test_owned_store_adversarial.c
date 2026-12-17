#define _GNU_SOURCE
#include "../hooks/wakeword/owned_store.h"
static const unsigned char store_id[16]={1}, txn_id[16]={2};
#define owned_store_open(s,d,dev,ino) owned_store_open(s,d,dev,ino,store_id,txn_id)
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL %d: %s errno=%d\n",__LINE__,#x,errno); exit(1); } } while (0)
static int fsync_call, fail_at;
int __real_fsync(int);
int __wrap_fsync(int fd) { if (++fsync_call==fail_at) { errno=EIO; return -1; } return __real_fsync(fd); }
static int fixture(const char *name, struct stat *st) {
    int d,l; CHECK(mkdir(name,0700)==0); d=open(name,O_RDONLY|O_DIRECTORY); CHECK(d>=0);
    l=openat(d,"lock",O_CREAT|O_EXCL|O_RDWR,0600); CHECK(l>=0); CHECK(fstat(l,st)==0); CHECK(close(l)==0); return d;
}
int main(int argc,char **argv) {
    int d,l,p,status,phase,i; char name[32]; struct stat st; struct owned_store s,t;
    CHECK(argc==2); CHECK(chdir(argv[1])==0);
    d=fixture("hardlink",&st); CHECK(linkat(d,"lock",d,"extra",0)==0); CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)<0); CHECK(close(d)==0);
    d=fixture("replacement",&st); CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)==0); CHECK(renameat(d,"lock",d,"original")==0);
    l=openat(d,"lock",O_CREAT|O_EXCL|O_RDWR,0600); CHECK(l>=0); CHECK(close(l)==0); CHECK(owned_store_phase(&s,&phase)<0); CHECK(owned_store_append(&s,1,NULL,NULL)<0); owned_store_close(&s); CHECK(close(d)==0);
    for(i=1;i<=3;i++) {
        snprintf(name,sizeof(name),"sync%d",i); d=fixture(name,&st); CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)==0);
        fsync_call=0; fail_at=i; errno=0; CHECK(owned_store_append(&s,1,NULL,NULL)<0 && errno==EIO); CHECK(fsync_call==i); fail_at=0;
        if(i==1) { CHECK(owned_store_phase(&s,&phase)==0 && phase==0); }
        else { CHECK(owned_store_phase(&s,&phase)==0 && phase==1); }
        owned_store_close(&s); CHECK(close(d)==0);
    }
    d=fixture("inherit",&st); CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)==0);
    p=fork(); CHECK(p>=0); if(!p) { if(owned_store_phase(&s,&phase)==0 || errno!=ECHILD) _exit(1); if(owned_store_append(&s,1,NULL,NULL)==0 || errno!=ECHILD) _exit(2); owned_store_close(&s); _exit(0); }
    CHECK(waitpid(p,&status,0)==p && WIFEXITED(status) && WEXITSTATUS(status)==0); CHECK(owned_store_open(&t,d,st.st_dev,st.st_ino)<0 && (errno==EWOULDBLOCK || errno==EAGAIN));
    owned_store_close(&s); CHECK(owned_store_open(&t,d,st.st_dev,st.st_ino)==0); owned_store_close(&t); CHECK(close(d)==0);
    { int gate[2]; char b='x'; CHECK(pipe(gate)==0); d=fixture("retained",&st); CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)==0);
      p=fork(); CHECK(p>=0); if(!p) { close(gate[1]); if(read(gate[0],&b,1)!=1) _exit(1); owned_store_close(&s); _exit(0); }
      CHECK(close(gate[0])==0); owned_store_close(&s); CHECK(owned_store_open(&t,d,st.st_dev,st.st_ino)<0 && (errno==EWOULDBLOCK || errno==EAGAIN));
      CHECK(write(gate[1],&b,1)==1); CHECK(close(gate[1])==0); CHECK(waitpid(p,&status,0)==p && WIFEXITED(status) && WEXITSTATUS(status)==0);
      CHECK(owned_store_open(&t,d,st.st_dev,st.st_ino)==0); CHECK(owned_store_append(&t,1,NULL,NULL)==0); owned_store_close(&t);
      p=fork(); CHECK(p>=0); if(!p) { if(owned_store_open(&t,d,st.st_dev,st.st_ino)<0) _exit(1); if(owned_store_phase(&t,&phase)<0 || phase!=1) _exit(2); owned_store_close(&t); _exit(0); }
      CHECK(waitpid(p,&status,0)==p && WIFEXITED(status) && WEXITSTATUS(status)==0); CHECK(close(d)==0); }
    d=fixture("partial",&st); l=openat(d,".owned-phase-1",O_CREAT|O_EXCL|O_WRONLY,0600); CHECK(l>=0); CHECK(write(l,"LX06",4)==4); CHECK(close(l)==0); CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)==0); CHECK(owned_store_phase(&s,&phase)<0); owned_store_close(&s); CHECK(close(d)==0);
    puts("owned-store adversarial tests passed"); return 0;
}
