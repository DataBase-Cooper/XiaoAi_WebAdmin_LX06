#define _GNU_SOURCE
#include "../hooks/wakeword/owned_store.h"
static const unsigned char store_id[16]={1}, txn_id[16]={2};
#define owned_store_open(s,d,dev,ino) owned_store_open(s,d,dev,ino,store_id,txn_id)
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL %s:%d: %s errno=%d\n",__FILE__,__LINE__,#x,errno); exit(1); } } while (0)
static void checkpoint(const char *p, void *arg) { if (!strcmp(p,(const char *)arg)) _exit(77); }
int main(int argc, char **argv) {
    int d, l, status, i, phase; pid_t p; struct stat st; struct owned_store s;
    const char *points[] = {"created", "written", "file-synced", "dir-synced"};
    CHECK(argc==2); CHECK(chdir(argv[1])==0); CHECK(mkdir("store",0700)==0);
    d=open("store",O_RDONLY|O_DIRECTORY|O_NOFOLLOW); CHECK(d>=0);
    l=openat(d,"lock",O_CREAT|O_EXCL|O_RDWR|O_NOFOLLOW,0600); CHECK(l>=0); CHECK(fstat(l,&st)==0); CHECK(close(l)==0);
    l=openat(d,"unrelated",O_CREAT|O_EXCL|O_WRONLY,0600); CHECK(l>=0); CHECK(write(l,"keep",4)==4); CHECK(close(l)==0);
    CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)==0);
    CHECK(owned_store_phase(&s,&phase)==0 && phase==0);
    CHECK(owned_store_append(&s,1,NULL,NULL)==0);
    CHECK(owned_store_phase(&s,&phase)==0 && phase==1);
    CHECK(owned_store_phase(&s,&phase)==0 && phase==1);
    CHECK(owned_store_append(&s,3,NULL,NULL)<0);
    p=fork(); CHECK(p>=0); if (!p) { int r=owned_store_append(&s,2,NULL,NULL); _exit(r<0?0:1); }
    CHECK(waitpid(p,&status,0)==p && WIFEXITED(status) && WEXITSTATUS(status)==0);
    CHECK(owned_store_phase(&s,&phase)==0 && phase==1);
    p=fork(); CHECK(p>=0); if (!p) { struct owned_store t; int r=owned_store_open(&t,d,st.st_dev,st.st_ino); _exit(r<0 && (errno==EWOULDBLOCK || errno==EAGAIN)?0:1); }
    CHECK(waitpid(p,&status,0)==p && WIFEXITED(status) && WEXITSTATUS(status)==0);
    { char b[5]={0}; l=openat(d,"unrelated",O_RDONLY|O_NOFOLLOW); CHECK(l>=0); CHECK(read(l,b,4)==4 && !strcmp(b,"keep")); CHECK(close(l)==0); }
    CHECK(renameat(d,"lock",d,"old-lock")==0); CHECK(owned_store_phase(&s,&phase)<0);
    owned_store_close(&s); CHECK(close(d)==0);
    for(i=0;i<4;i++) { char dir[32]; snprintf(dir,sizeof(dir),"fault%d",i); CHECK(mkdir(dir,0700)==0); d=open(dir,O_RDONLY|O_DIRECTORY); CHECK(d>=0); l=openat(d,"lock",O_CREAT|O_EXCL|O_RDWR,0600); CHECK(l>=0); CHECK(fstat(l,&st)==0); CHECK(close(l)==0);
      p=fork(); CHECK(p>=0); if(!p){ struct owned_store t; if(owned_store_open(&t,d,st.st_dev,st.st_ino)<0) _exit(90); owned_store_append(&t,1,checkpoint,(void*)points[i]); _exit(91); }
      CHECK(waitpid(p,&status,0)==p && WIFEXITED(status) && WEXITSTATUS(status)==77);
      CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)==0);
      if(i==0) { CHECK(owned_store_phase(&s,&phase)<0); CHECK(owned_store_phase(&s,&phase)<0); }
      else { CHECK(owned_store_phase(&s,&phase)==0 && phase==1); CHECK(owned_store_phase(&s,&phase)==0 && phase==1); CHECK(owned_store_append(&s,2,NULL,NULL)==0); CHECK(owned_store_append(&s,3,NULL,NULL)==0); }
      owned_store_close(&s); CHECK(close(d)==0);
    }
    CHECK(mkdir("bad",0700)==0); d=open("bad",O_RDONLY|O_DIRECTORY); CHECK(d>=0); CHECK(symlinkat("../store/lock",d,"lock")==0); CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino)<0); CHECK(close(d)==0);
    puts("owned-store tests passed"); return 0;
}
