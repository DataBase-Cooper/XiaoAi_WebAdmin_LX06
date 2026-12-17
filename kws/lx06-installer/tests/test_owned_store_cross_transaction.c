#define _GNU_SOURCE
#include "../hooks/wakeword/owned_store.h"
static const unsigned char store_id[16]={1}, txn_id[16]={2};
static const unsigned char other_store[16]={3}, other_txn[16]={4}, zero_id[16]={0};
#define owned_store_open(s,d,dev,ino) owned_store_open(s,d,dev,ino,store_id,txn_id)
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { if (!(x)) { perror(#x); exit(1); } } while (0)

static int fixture(const char *name, struct stat *lock) {
    int d, fd;
    CHECK(mkdir(name,0700)==0);
    d=open(name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW); CHECK(d>=0);
    fd=openat(d,"lock",O_CREAT|O_EXCL|O_RDWR|O_NOFOLLOW,0600); CHECK(fd>=0);
    CHECK(fstat(fd,lock)==0); CHECK(close(fd)==0);
    return d;
}
static void put(int d,const char *name,const char *bytes) {
    int fd=openat(d,name,O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW,0600);
    size_t n=strlen(bytes); CHECK(fd>=0); CHECK(write(fd,bytes,n)==(ssize_t)n); CHECK(close(fd)==0);
}
static void equals(int d,const char *name,const char *expected) {
    char b[128]; int fd=openat(d,name,O_RDONLY|O_NOFOLLOW); ssize_t n;
    CHECK(fd>=0); n=read(fd,b,sizeof(b)); CHECK(n==(ssize_t)strlen(expected));
    CHECK(memcmp(b,expected,(size_t)n)==0); CHECK(close(fd)==0);
}
int main(int argc,char **argv) {
    int a,b,fd,phase; ssize_t n; char record[256]; struct stat sa,sb; struct owned_store s;
    CHECK(argc==2); CHECK(chdir(argv[1])==0);
    a=fixture("store-a",&sa); b=fixture("store-b",&sb);
    put(a,"config","transaction A old config\n");
    put(b,"config","transaction B unrelated config\n");
    put(b,"unknown","preserve unknown bytes\n");
    CHECK(owned_store_open(&s,a,sa.st_dev,sa.st_ino)==0);
    CHECK(owned_store_append(&s,1,NULL,NULL)==0); owned_store_close(&s);
    /* Same inodes with different independently pinned IDs models inode reuse;
     * these checks must not depend on device/inode differences. */
    CHECK((owned_store_open)(&s,a,sa.st_dev,sa.st_ino,other_store,txn_id)==0);
    CHECK(owned_store_phase(&s,&phase)<0); CHECK(owned_store_append(&s,2,NULL,NULL)<0); owned_store_close(&s);
    CHECK((owned_store_open)(&s,a,sa.st_dev,sa.st_ino,store_id,other_txn)==0);
    CHECK(owned_store_phase(&s,&phase)<0); CHECK(owned_store_append(&s,2,NULL,NULL)<0); owned_store_close(&s);
    CHECK((owned_store_open)(&s,a,sa.st_dev,sa.st_ino,zero_id,txn_id)<0);
    CHECK((owned_store_open)(&s,a,sa.st_dev,sa.st_ino,store_id,zero_id)<0);
    fd=openat(a,".owned-phase-1",O_RDONLY|O_NOFOLLOW); CHECK(fd>=0);
    n=read(fd,record,sizeof(record)); CHECK(n>0 && n<(ssize_t)sizeof(record)); CHECK(close(fd)==0);
    fd=openat(b,".owned-phase-1",O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW,0600); CHECK(fd>=0);
    CHECK(write(fd,record,(size_t)n)==n); CHECK(close(fd)==0);
    CHECK(owned_store_open(&s,b,sb.st_dev,sb.st_ino)==0);
    CHECK(owned_store_phase(&s,&phase)<0);
    CHECK(owned_store_phase(&s,&phase)<0);
    owned_store_close(&s);
    equals(a,"config","transaction A old config\n");
    equals(b,"config","transaction B unrelated config\n");
    equals(b,"unknown","preserve unknown bytes\n");
    /* Recreate the source pathname, retaining the original to avoid any cleanup
     * of unknown data. A copied prior journal must not authorize a new store. */
    CHECK(rename("store-a","store-a-old")==0);
    { struct stat fresh; int c=fixture("store-a",&fresh);
      put(c,"config","recreated store data\n");
      fd=openat(c,".owned-phase-1",O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW,0600); CHECK(fd>=0);
      CHECK(write(fd,record,(size_t)n)==n); CHECK(close(fd)==0);
      CHECK((owned_store_open)(&s,c,fresh.st_dev,fresh.st_ino,other_store,other_txn)==0);
      CHECK(owned_store_phase(&s,&phase)<0); CHECK(owned_store_append(&s,2,NULL,NULL)<0); owned_store_close(&s);
      equals(c,"config","recreated store data\n"); CHECK(close(c)==0); }
    /* Every phase is validated against the current transaction. */
    CHECK(owned_store_open(&s,a,sa.st_dev,sa.st_ino)==0);
    CHECK(owned_store_append(&s,2,NULL,NULL)==0); CHECK(owned_store_append(&s,3,NULL,NULL)==0);
    CHECK(owned_store_phase(&s,&phase)==0 && phase==3); owned_store_close(&s);
    fd=openat(a,".owned-phase-2",O_WRONLY|O_NOFOLLOW); CHECK(fd>=0);
    CHECK(pwrite(fd,"X",1,0)==1); CHECK(close(fd)==0);
    CHECK(owned_store_open(&s,a,sa.st_dev,sa.st_ino)==0);
    CHECK(owned_store_phase(&s,&phase)<0); CHECK(owned_store_phase(&s,&phase)<0); owned_store_close(&s);
    equals(a,"config","transaction A old config\n");
    { struct stat mixed; int c=fixture("mixed",&mixed); char prior[256]; ssize_t count;
      put(c,"unrelated","keep mixed data\n");
      CHECK(owned_store_open(&s,c,mixed.st_dev,mixed.st_ino)==0);
      CHECK(owned_store_append(&s,1,NULL,NULL)==0); CHECK(owned_store_append(&s,2,NULL,NULL)==0); owned_store_close(&s);
      fd=openat(c,".owned-phase-2",O_RDONLY|O_NOFOLLOW); CHECK(fd>=0);
      count=read(fd,prior,sizeof(prior)); CHECK(count>0 && count<(ssize_t)sizeof(prior)); CHECK(close(fd)==0);
      CHECK(renameat(c,".owned-phase-1",c,"saved-phase-1")==0);
      CHECK(renameat(c,".owned-phase-2",c,"saved-phase-2")==0);
      CHECK((owned_store_open)(&s,c,mixed.st_dev,mixed.st_ino,store_id,other_txn)==0);
      CHECK(owned_store_append(&s,1,NULL,NULL)==0); owned_store_close(&s);
      fd=openat(c,".owned-phase-2",O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW,0600); CHECK(fd>=0);
      CHECK(write(fd,prior,(size_t)count)==count); CHECK(close(fd)==0);
      CHECK((owned_store_open)(&s,c,mixed.st_dev,mixed.st_ino,store_id,other_txn)==0);
      CHECK(owned_store_phase(&s,&phase)<0); CHECK(owned_store_append(&s,3,NULL,NULL)<0); owned_store_close(&s);
      equals(c,"unrelated","keep mixed data\n"); CHECK(close(c)==0); }
    CHECK(close(a)==0 && close(b)==0);
    puts("foreign phase rejected");
    return 0;
}
