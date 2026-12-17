/* Real protected-file/flock/atomic-replace fixtures for an independent policy.
 * Synthetic software hashes only. No mico, account, snapshot, SDK or network. */
#define _GNU_SOURCE
#include "native-audio-circuit.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static unsigned checks,write_calls,sync_calls,fail_write,fail_sync;
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"circuit fixture line %u: %s\n",(unsigned)__LINE__,#x);exit(1);}}while(0)
ssize_t __real_write(int,const void*,size_t);
int __real_fsync(int);
ssize_t __wrap_write(int fd,const void*p,size_t n){write_calls++;if(fail_write){fail_write--;errno=ENOSPC;return -1;}return __real_write(fd,p,n);}
int __wrap_fsync(int fd){sync_calls++;if(fail_sync){fail_sync--;errno=EIO;return -1;}return __real_fsync(fd);}
struct stopped {unsigned calls,reason,writes;struct nac_circuit*c;};
static void stopped(void*context,unsigned reason){struct stopped*s=context;s->calls++;s->reason=reason;s->writes=write_calls;CHECK(nac_choose(s->c,NAC_NEW_REQUEST)!=NAC_NATIVE);}
static struct nac_epoch epoch(unsigned pid,uint64_t ticks,unsigned tag){struct nac_epoch e;memset(&e,0,sizeof(e));e.pid=pid;e.birth_ticks=ticks;
 for(unsigned i=0;i<32;i++){e.exe_sha256[i]=(unsigned char)(tag+i);e.sdk_sha256[i]=(unsigned char)(tag+i+32);}return e;}
static void folder(char*name){strcpy(name,"/tmp/lx06-circuit-XXXXXX");CHECK(mkdtemp(name)!=NULL);CHECK(!chmod(name,0700));}
static void path(char*out,size_t cap,const char*dir,const char*leaf){int n=snprintf(out,cap,"%s/%s",dir,leaf);CHECK(n>0&&(size_t)n<cap);}
static void cleanup(const char*dir){char name[256];const char*files[]={"circuit-state","circuit-lock","target","duplicate"};
 for(unsigned i=0;i<sizeof(files)/sizeof(files[0]);i++){path(name,sizeof(name),dir,files[i]);if(unlink(name))CHECK(errno==ENOENT);}
 for(unsigned i=0;i<16;i++){char leaf[64];int n=snprintf(leaf,sizeof(leaf),".circuit-next-%ld-%u",(long)getpid(),i);CHECK(n>0&&(size_t)n<sizeof(leaf));path(name,sizeof(name),dir,leaf);if(unlink(name))CHECK(errno==ENOENT);}
 CHECK(!rmdir(dir));}
static unsigned descriptors(void){DIR*d=opendir("/proc/self/fd");CHECK(d!=NULL);unsigned n=0;while(readdir(d))n++;CHECK(!closedir(d));return n;}
static void write_file(const char*dir,const char*leaf,const void*p,size_t n){char name[256];path(name,sizeof(name),dir,leaf);int fd=open(name,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,0600);CHECK(fd>=0);CHECK(__real_write(fd,p,n)==(ssize_t)n);CHECK(!close(fd));}
static void read_marker(const char*dir,unsigned char*out){char name[256];path(name,sizeof(name),dir,"circuit-state");int fd=open(name,O_RDONLY|O_CLOEXEC);CHECK(fd>=0);CHECK(read(fd,out,104)==104);CHECK(!close(fd));}
static void normal_and_crash(void){
 char dir[64];folder(dir);struct nac_epoch e=epoch(90,1000,1);struct nac_circuit c,other;struct stopped s={0,0,0,&c};
 CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(nac_choose(&c,NAC_NEW_REQUEST)==NAC_LEGACY);
 CHECK(!nac_mark_ready(&c));CHECK(nac_open(&other,dir,&e,NULL,NULL)==-1);
 CHECK(nac_claim_attempt(&c)==1);CHECK(!nac_claim_attempt(&c));CHECK(nac_mark_ready(&c)==1);
 CHECK(nac_choose(&c,NAC_NEW_REQUEST)==NAC_NATIVE);
 for(unsigned phase=1;phase<7;phase++)CHECK(nac_choose(&c,(enum nac_phase)phase)==NAC_DROP_OLD);
 unsigned before=write_calls;CHECK(!nac_trip(&c,NAC_BROKER_EXIT));CHECK(s.calls==1&&s.reason==NAC_BROKER_EXIT&&s.writes==before);
 CHECK(c.disabled&&!c.ready&&!nac_claim_attempt(&c));CHECK(nac_choose(&c,NAC_NEW_REQUEST)==NAC_LEGACY);
 CHECK(!nac_trip(&c,NAC_CONFIG_CHANGED));CHECK(s.calls==1&&c.reason==NAC_BROKER_EXIT);
 nac_close(&c);CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(c.disabled&&c.reason==NAC_BROKER_EXIT&&!nac_claim_attempt(&c));
 e.birth_ticks++;CHECK(nac_observe_epoch(&c,&e)==1);CHECK(!c.attempted&&!c.disabled&&!c.ready);
 CHECK(nac_claim_attempt(&c)==1);CHECK(nac_mark_ready(&c)==1);
 /* Simulate a supervisor crash: close FDs without a clean trip. */
 nac_close(&c);CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(c.disabled&&c.reason==NAC_SUPERVISOR_RESTART);
 CHECK(!nac_claim_attempt(&c));nac_close(&c);cleanup(dir);
}
static void all_reasons_and_epoch(void){
 for(unsigned reason=NAC_SUPERVISOR_RESTART;reason<=NAC_EPOCH_CHANGED;reason++){
  char dir[64];folder(dir);struct nac_epoch e=epoch(91,2000,2);struct nac_circuit c;struct stopped s={0,0,0,&c};
  CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(nac_claim_attempt(&c)==1);CHECK(nac_mark_ready(&c)==1);
  CHECK(!nac_trip(&c,reason));CHECK(s.calls==1&&s.reason==reason);CHECK(!nac_mark_ready(&c));
  nac_close(&c);CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(c.disabled&&c.reason==reason);nac_close(&c);cleanup(dir);
 }
 char dir[64];folder(dir);struct nac_epoch e=epoch(92,3000,3),changed=e;struct nac_circuit c;struct stopped s={0,0,0,&c};
 CHECK(!nac_open(&c,dir,&e,stopped,&s));nac_close(&c);
 CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(nac_claim_attempt(&c)==1);CHECK(nac_mark_ready(&c)==1);
 changed.exe_sha256[0]^=1;CHECK(!nac_observe_epoch(&c,&changed));CHECK(c.disabled&&c.reason==NAC_IDENTITY_CHANGED);
 CHECK(!nac_claim_attempt(&c));nac_close(&c);CHECK(!nac_open(&c,dir,&changed,stopped,&s));CHECK(c.disabled);nac_close(&c);
 changed.pid++;CHECK(!nac_open(&c,dir,&changed,stopped,&s));CHECK(!c.disabled&&!c.attempted);
 CHECK(nac_claim_attempt(&c)==1);CHECK(nac_mark_ready(&c)==1);changed.birth_ticks++;
 CHECK(nac_observe_epoch(&c,&changed)==1);CHECK(!c.ready&&!c.disabled&&!c.attempted);CHECK(s.reason==NAC_EPOCH_CHANGED);
 CHECK(nac_claim_attempt(&c)==1);CHECK(nac_mark_ready(&c)==1);
 CHECK(nac_observe_epoch(&c,NULL)==-1);CHECK(c.disabled&&c.reason==NAC_METADATA_LOST);nac_close(&c);cleanup(dir);
}
static void storage_failures(void){
 for(unsigned which=0;which<2;which++){
  char dir[64];folder(dir);struct nac_epoch e=epoch(93,4000,4);struct nac_circuit c;struct stopped s={0,0,0,&c};
  CHECK(!nac_open(&c,dir,&e,stopped,&s));if(which)fail_sync=1;else fail_write=1;
  CHECK(nac_claim_attempt(&c)==0);CHECK(c.disabled&&c.reason==NAC_STORAGE_FAILED&&s.calls==1);
  CHECK(!fail_write&&!fail_sync&&!nac_mark_ready(&c));nac_close(&c);cleanup(dir);
 }
 char dir[64];folder(dir);struct nac_epoch e=epoch(94,5000,5);struct nac_circuit c;struct stopped s={0,0,0,&c};
 CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(nac_claim_attempt(&c)==1);CHECK(nac_mark_ready(&c)==1);
 fail_write=1;unsigned before=write_calls;CHECK(nac_trip(&c,NAC_CONFIG_CHANGED)==-1);
 CHECK(s.calls==1&&s.writes==before&&!c.ready&&c.disabled);
 nac_close(&c);CHECK(!nac_open(&c,dir,&e,stopped,&s));CHECK(c.disabled&&!nac_claim_attempt(&c));nac_close(&c);cleanup(dir);
}
static void unsafe_storage(void){
 for(unsigned which=0;which<10;which++){
  char dir[64],name[256],target[256];folder(dir);struct nac_epoch e=epoch(95,6000,6);struct nac_circuit c;
  CHECK(!nac_open(&c,dir,&e,NULL,NULL));nac_close(&c);unsigned char wire[105]={0};read_marker(dir,wire);
  path(name,sizeof(name),dir,"circuit-state");path(target,sizeof(target),dir,"target");
  switch(which){
   case 0:CHECK(!chmod(dir,0777));break;
   case 1:CHECK(!chmod(name,0644));break;
   case 2:CHECK(!unlink(name));write_file(dir,"target","keep",4);CHECK(!symlink(target,name));break;
   case 3:CHECK(!unlink(name));CHECK(!mkfifo(name,0600));break;
   case 4:path(target,sizeof(target),dir,"duplicate");CHECK(!link(name,target));break;
   case 5:write_file(dir,"circuit-state",wire,103);break;
   case 6:write_file(dir,"circuit-state",wire,105);break;
   case 7:wire[32]^=1;write_file(dir,"circuit-state",wire,104);break;
   case 8:path(name,sizeof(name),dir,"circuit-lock");CHECK(!unlink(name));write_file(dir,"target","keep",4);CHECK(!symlink(target,name));break;
   case 9:path(name,sizeof(name),dir,"circuit-lock");CHECK(!chmod(name,0644));break;
  }
  unsigned before=descriptors();for(unsigned i=0;i<20;i++){CHECK(nac_open(&c,dir,&e,NULL,NULL)==-1);CHECK(nac_choose(&c,NAC_NEW_REQUEST)==NAC_LEGACY);}
  CHECK(descriptors()==before);CHECK(!chmod(dir,0700));cleanup(dir);
 }
}
static void input_and_stale_temp(void){
 struct nac_epoch e=epoch(96,7000,7),bad=e;struct nac_circuit c;char dir[64];folder(dir);
 CHECK(nac_open(NULL,dir,&e,NULL,NULL)==-1);CHECK(nac_open(&c,NULL,&e,NULL,NULL)==-1);
 CHECK(nac_open(&c,"relative",&e,NULL,NULL)==-1);bad.pid=1;CHECK(nac_open(&c,dir,&bad,NULL,NULL)==-1);
 bad=e;bad.birth_ticks=0;CHECK(nac_open(&c,dir,&bad,NULL,NULL)==-1);
 char leaf[64];int n=snprintf(leaf,sizeof(leaf),".circuit-next-%ld-0",(long)getpid());CHECK(n>0&&(size_t)n<sizeof(leaf));
 write_file(dir,leaf,"stale",5);CHECK(!nac_open(&c,dir,&e,NULL,NULL));CHECK(nac_claim_attempt(&c)==1);
 CHECK(nac_trip(&c,0)==-1);CHECK(nac_trip(&c,100)==-1);CHECK(nac_mark_ready(&c)==1);
 nac_close(&c);CHECK(nac_choose(&c,NAC_NEW_REQUEST)==NAC_LEGACY);cleanup(dir);nac_close(NULL);
}
int main(void){
 CHECK(geteuid()==0);unsigned before=descriptors();normal_and_crash();all_reasons_and_epoch();storage_failures();unsafe_storage();input_and_stale_temp();
 CHECK(descriptors()==before);CHECK(write_calls>0&&sync_calls>0);
 printf("{\"passed\":true,\"assertions\":%u,\"real_process_supervision_tested\":false,\"hook_invalidation_integrated\":false}\n",checks);return 0;
}
