#define _GNU_SOURCE
#include "../hooks/wakeword/owned_store.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL %d: %s errno=%d\n",__LINE__,#x,errno); exit(1); } } while (0)
static void repair_crc(unsigned char *p) {
    uint32_t c=0xffffffffU; size_t i; int b;
    for(i=0;i<OWNED_MANIFEST_SIZE-4;i++) { c^=p[i]; for(b=0;b<8;b++) c=(c>>1)^(0xedb88320U & (0U-(c&1U))); }
    c=~c; for(i=0;i<4;i++) p[OWNED_MANIFEST_SIZE-4+i]=(unsigned char)(c>>(i*8));
}
int main(int argc,char **argv) {
    const unsigned char sid[16]={1}, tid[16]={2};
    struct owned_store s,t; struct owned_store_manifest m, out;
    struct stat st; unsigned char bytes[OWNED_MANIFEST_SIZE], copy[OWNED_MANIFEST_SIZE];
    int d,l,i; size_t j;
    CHECK(argc==2); CHECK(chdir(argv[1])==0); CHECK(mkdir("store",0700)==0);
    d=open("store",O_RDONLY|O_DIRECTORY); CHECK(d>=0);
    l=openat(d,"lock",O_CREAT|O_EXCL|O_RDWR,0600); CHECK(l>=0); CHECK(fstat(l,&st)==0); CHECK(close(l)==0);
    l=openat(d,"config",O_CREAT|O_EXCL|O_RDWR,0600); CHECK(l>=0); CHECK(write(l,"legacy",6)==6); CHECK(close(l)==0);
    CHECK(owned_store_open(&s,d,st.st_dev,st.st_ino,sid,tid)==0);
    memset(&m,0,sizeof(m)); m.operation=OWNED_MANIFEST_RENAME;
    for(i=0;i<3;i++) { snprintf(m.entry[i].old_name,sizeof(m.entry[i].old_name),"old%d",i); snprintf(m.entry[i].new_name,sizeof(m.entry[i].new_name),"new%d",i); m.entry[i].old_dev=st.st_dev; m.entry[i].new_dev=st.st_dev; m.entry[i].old_ino=10+i; m.entry[i].new_ino=20+i; }
    CHECK(owned_store_manifest_encode(&s,&m,bytes,sizeof(bytes))==0);
    CHECK(owned_store_manifest_validate(&s,bytes,sizeof(bytes),&out)==0);
    CHECK(out.operation==m.operation && !strcmp(out.entry[2].new_name,"new2") && out.entry[1].old_ino==11);
    for(j=0;j<sizeof(bytes);j++) { memcpy(copy,bytes,sizeof(copy)); copy[j]^=1; CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0); }
    CHECK(owned_store_manifest_validate(&s,bytes,sizeof(bytes)-1,&out)<0);
    /* Recompute CRC to reach semantic checks, rather than just checksum rejection. */
    memcpy(copy,bytes,sizeof(copy)); copy[0]^=1; repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    memcpy(copy,bytes,sizeof(copy)); copy[64]=2; repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    memcpy(copy,bytes,sizeof(copy)); copy[8]^=1; repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    memcpy(copy,bytes,sizeof(copy)); copy[24]^=1; repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    memcpy(copy,bytes,sizeof(copy)); copy[40]^=1; repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    memcpy(copy,bytes,sizeof(copy)); copy[65+6]=1; repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    memcpy(copy,bytes,sizeof(copy)); memset(copy+65,'a',64); repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    memcpy(copy,bytes,sizeof(copy)); memcpy(copy+65+64,copy+65,64); repair_crc(copy); CHECK(owned_store_manifest_validate(&s,copy,sizeof(copy),&out)<0);
    strcpy(m.entry[1].new_name,m.entry[0].old_name); CHECK(owned_store_manifest_encode(&s,&m,copy,sizeof(copy))<0);
    strcpy(m.entry[1].new_name,"../bad"); CHECK(owned_store_manifest_encode(&s,&m,copy,sizeof(copy))<0);
    strcpy(m.entry[1].new_name,"new1"); m.entry[1].old_ino=0; CHECK(owned_store_manifest_encode(&s,&m,copy,sizeof(copy))<0);
    CHECK(mkdir("other",0700)==0); l=open("other",O_RDONLY|O_DIRECTORY); CHECK(l>=0); i=openat(l,"lock",O_CREAT|O_EXCL|O_RDWR,0600); CHECK(i>=0); CHECK(fstat(i,&st)==0); CHECK(close(i)==0);
    CHECK(owned_store_open(&t,l,st.st_dev,st.st_ino,sid,tid)==0); CHECK(owned_store_manifest_validate(&t,bytes,sizeof(bytes),&out)<0); owned_store_close(&t); CHECK(close(l)==0);
    { char b[7]={0}; l=openat(d,"config",O_RDONLY); CHECK(l>=0); CHECK(read(l,b,sizeof(b))==6); CHECK(!strcmp(b,"legacy")); CHECK(close(l)==0); }
    CHECK(renameat(d,"lock",d,"replaced-lock")==0); CHECK(owned_store_manifest_validate(&s,bytes,sizeof(bytes),&out)<0);
    owned_store_close(&s); CHECK(close(d)==0); puts("manifest tests passed"); return 0;
}
