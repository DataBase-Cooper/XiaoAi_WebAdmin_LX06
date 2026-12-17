#define _GNU_SOURCE
#include "../hooks/wakeword/owned_store.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define C(x) do { if (!(x)) { fprintf(stderr,"line %d: %s errno=%d\n",__LINE__,#x,errno); exit(1); } } while(0)
int main(int argc,char **argv) {
    const unsigned char sid[16]={1},tid[16]={2}; struct owned_store s; struct owned_store_manifest m;
    struct stat st; unsigned char b[OWNED_MANIFEST_SIZE],other[OWNED_MANIFEST_SIZE]; int d,l,i,k,phase; char n[16];
    C(argc==2); C(chdir(argv[1])==0); C(mkdir("store",0700)==0); d=open("store",O_RDONLY|O_DIRECTORY); C(d>=0);
    l=openat(d,"lock",O_CREAT|O_EXCL|O_RDWR,0600); C(l>=0); C(fstat(l,&st)==0); C(close(l)==0);
    C(owned_store_open(&s,d,st.st_dev,st.st_ino,sid,tid)==0); memset(&m,0,sizeof(m)); m.operation=OWNED_MANIFEST_RENAME;
    for(i=0;i<3;i++) for(k=0;k<2;k++) { struct owned_manifest_entry *e=&m.entry[i]; char *name=k?e->new_name:e->old_name; snprintf(name,64,"item%d%d",i,k); if(i==0) C(mkdirat(d,name,0700)==0); else { l=openat(d,name,O_CREAT|O_EXCL|O_RDWR,0600); C(l>=0); C(close(l)==0); } C(fstatat(d,name,&st,AT_SYMLINK_NOFOLLOW)==0); if(k) {e->new_dev=st.st_dev;e->new_ino=st.st_ino;} else {e->old_dev=st.st_dev;e->old_ino=st.st_ino;} }
    C(owned_store_manifest_encode(&s,&m,b,sizeof(b))==0);
    { struct owned_store_pins p; C(owned_store_pin_manifest(&s,b,sizeof(b),&p)==0); C(fstat(p.fd[0],&st)==0); C(st.st_ino==(ino_t)m.entry[0].old_ino); owned_store_unpin(&p); }
    C(owned_store_bind(&s,b,sizeof(b))==0); C(owned_store_bind(&s,b,sizeof(b))<0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)==0 && phase==0);
    { struct owned_store_manifest changed=m; strcpy(changed.entry[1].old_name,"otherfile"); l=openat(d,"otherfile",O_CREAT|O_EXCL|O_RDWR,0600); C(l>=0); C(fstat(l,&st)==0); C(close(l)==0); changed.entry[1].old_ino=st.st_ino; changed.entry[1].old_dev=st.st_dev; C(owned_store_manifest_encode(&s,&changed,other,sizeof(other))==0); C(owned_store_bound_phase(&s,other,sizeof(other),&phase)<0); }
    C(linkat(d,"item10",d,"hardlink",0)==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)<0); C(unlinkat(d,"hardlink",0)==0);
    memcpy(other,b,sizeof(b)); other[100]^=1; C(owned_store_bound_phase(&s,other,sizeof(other),&phase)<0);
    C(renameat(d,"item00",d,"moved")==0); C(mkdirat(d,"item00",0700)==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)<0);
    C(unlinkat(d,"item00",AT_REMOVEDIR)==0); C(renameat(d,"moved",d,"item00")==0);
    C(renameat(d,"item10",d,"moved")==0); l=openat(d,"item10",O_CREAT|O_EXCL|O_RDWR,0600); C(l>=0); C(close(l)==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)<0); C(unlinkat(d,"item10",0)==0); C(symlinkat("moved",d,"item10")==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)<0);
    C(unlinkat(d,"item10",0)==0); C(renameat(d,"moved",d,"item10")==0);
    C(owned_store_append(&s,1,NULL,NULL)==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)<0); C(unlinkat(d,".owned-phase-1",0)==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)==0);
    C(unlinkat(d,"item20",0)==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)<0);
    snprintf(n,sizeof(n),"item20"); l=openat(d,n,O_CREAT|O_EXCL|O_RDWR,0600); C(l>=0); C(close(l)==0); C(owned_store_bound_phase(&s,b,sizeof(b),&phase)<0);
    owned_store_close(&s); C(close(d)==0); puts("bind tests passed"); return 0;
}
