/* Host-reviewed policy/storage experiment, not a production supervisor.
 * Own-process lifecycle, hook invalidation and real mico identity discovery
 * remain adapters to integrate and verify separately. No cache replay exists.
 */
#define _GNU_SOURCE
#include "native-audio-circuit.h"
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

#if defined(__arm__)
typedef struct stat64 nac_stat;
extern int __fxstat64(int,int,struct stat64*);
#define NAC_FSTAT(fd,out) __fxstat64(3,(fd),(out))
#else
typedef struct stat nac_stat;
#define NAC_FSTAT(fd,out) fstat((fd),(out))
#endif

#define NAC_WIRE 104U
#define NAC_MARKER "circuit-state"
#define NAC_LOCK "circuit-lock"
static void wipe(void *p,size_t n){volatile unsigned char *v=p;while(n--)*v++=0;}
static void put32(unsigned char*p,uint32_t n){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(n>>(i*8));}
static uint32_t get32(const unsigned char*p){uint32_t n=0;for(unsigned i=0;i<4;i++)n|=(uint32_t)p[i]<<(i*8);return n;}
static void put64(unsigned char*p,uint64_t n){for(unsigned i=0;i<8;i++)p[i]=(unsigned char)(n>>(i*8));}
static uint64_t get64(const unsigned char*p){uint64_t n=0;for(unsigned i=0;i<8;i++)n|=(uint64_t)p[i]<<(i*8);return n;}
/* Accidental-corruption detection only. Ownership/modes/flock are the trust
 * boundary; this non-secret checksum is not a cryptographic authenticator. */
static uint64_t checksum(const unsigned char*p,size_t n){uint64_t h=UINT64_C(14695981039346656037);while(n--){h^=*p++;h*=UINT64_C(1099511628211);}return h;}
static int epoch_valid(const struct nac_epoch*e){return e&&e->pid>1&&e->birth_ticks;}
static int same_process(const struct nac_epoch*a,const struct nac_epoch*b){return a->pid==b->pid&&a->birth_ticks==b->birth_ticks;}
static int same_hashes(const struct nac_epoch*a,const struct nac_epoch*b){return !memcmp(a->exe_sha256,b->exe_sha256,32)&&!memcmp(a->sdk_sha256,b->sdk_sha256,32);}
static int safe_file(int fd,off_t bytes){nac_stat s;return !NAC_FSTAT(fd,&s)&&S_ISREG(s.st_mode)&&s.st_uid==0&&
 (s.st_mode&07777)==0600&&s.st_nlink==1&&s.st_size==bytes;}
static int exact_write(int fd,const unsigned char*p,size_t n){while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=(size_t)k;n-=(size_t)k;}return 0;}
static int sync_fd(int fd){int r;do{r=fsync(fd);}while(r<0&&errno==EINTR);return r;}
static void encode(const struct nac_circuit*c,unsigned char*w){
 memset(w,0,NAC_WIRE);memcpy(w,"NAC1",4);put32(w+4,NAC_WIRE);put32(w+8,c->epoch.pid);
 put32(w+12,c->reason);put64(w+16,c->epoch.birth_ticks);w[24]=(unsigned char)c->attempted;w[25]=(unsigned char)c->disabled;
 memcpy(w+32,c->epoch.exe_sha256,32);memcpy(w+64,c->epoch.sdk_sha256,32);put64(w+96,checksum(w,96));
}
static int decode(struct nac_circuit*c,const unsigned char*w){
 if(memcmp(w,"NAC1",4)||get32(w+4)!=NAC_WIRE||get64(w+96)!=checksum(w,96)||
    w[24]>1||w[25]>1||(w[25]&&!w[24])||get32(w+12)>NAC_EPOCH_CHANGED||
    (w[25]?(get32(w+12)==NAC_NONE):(get32(w+12)!=NAC_NONE)))return -1;
 for(unsigned i=26;i<32;i++)if(w[i])return -1;
 c->epoch.pid=get32(w+8);c->epoch.birth_ticks=get64(w+16);c->reason=get32(w+12);
 c->attempted=w[24];c->disabled=w[25];memcpy(c->epoch.exe_sha256,w+32,32);memcpy(c->epoch.sdk_sha256,w+64,32);
 return epoch_valid(&c->epoch)?0:-1;
}
static int load(struct nac_circuit*c){
 int fd=openat(c->directory_fd,NAC_MARKER,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
 if(fd<0)return errno==ENOENT?1:-1;
 if(!safe_file(fd,(off_t)NAC_WIRE)){close(fd);return -1;}
 unsigned char wire[NAC_WIRE+1];size_t used=0;int good=0;
 while(used<sizeof(wire)){ssize_t n=read(fd,wire+used,sizeof(wire)-used);if(n<0&&errno==EINTR)continue;
  if(n<0)break;
  if(!n){good=used==NAC_WIRE;break;}
  used+=(size_t)n;}
 close(fd);int result=good?decode(c,wire):-1;wipe(wire,sizeof(wire));return result;
}
static int save(struct nac_circuit*c){
 unsigned char wire[NAC_WIRE];encode(c,wire);char name[64];int fd=-1;
 /* Never remove an unknown pre-existing temp node. Bounded collision search
  * permits stale files from an interrupted atomic replacement. */
 for(unsigned i=0;i<16;i++){
  int n=snprintf(name,sizeof(name),".circuit-next-%ld-%u",(long)getpid(),i);
  if(n<=0||(size_t)n>=sizeof(name))break;
  fd=openat(c->directory_fd,name,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
  if(fd>=0)break;
  if(errno!=EEXIST)break;
 }
 if(fd<0){wipe(wire,sizeof(wire));return -1;}
 int result=exact_write(fd,wire,sizeof(wire));if(!result)result=sync_fd(fd);
 if(close(fd)&&!result)result=-1;
 if(!result)result=renameat(c->directory_fd,name,c->directory_fd,NAC_MARKER);
 if(!result)result=sync_fd(c->directory_fd);
 if(result)(void)unlinkat(c->directory_fd,name,0);
 wipe(wire,sizeof(wire));return result;
}
static void stop_once(struct nac_circuit*c,unsigned reason){if(!c->stop_called){c->stop_called=1;if(c->stop_output)c->stop_output(c->context,reason);}}
static int store_or_disable(struct nac_circuit*c){
 if(!save(c))return 0;
 c->attempted=c->disabled=1;c->ready=0;c->reason=NAC_STORAGE_FAILED;
 stop_once(c,NAC_STORAGE_FAILED);return -1;
}
void nac_close(struct nac_circuit*c){if(!c)return;if(c->opened){close(c->lock_fd);close(c->directory_fd);}wipe(c,sizeof(*c));c->directory_fd=c->lock_fd=-1;}
int nac_open(struct nac_circuit*c,const char*directory,const struct nac_epoch*e,nac_stop_output stop,void*context){
 if(!c)return -1;
 memset(c,0,sizeof(*c));c->directory_fd=c->lock_fd=-1;
 if(geteuid()!=0||!directory||directory[0]!='/'||!epoch_valid(e))return -1;
 c->directory_fd=open(directory,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
 if(c->directory_fd<0)return -1;
 nac_stat s;
 if(NAC_FSTAT(c->directory_fd,&s)||!S_ISDIR(s.st_mode)||s.st_uid!=0||(s.st_mode&07777)!=0700)goto fail;
 c->lock_fd=openat(c->directory_fd,NAC_LOCK,O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK,0600);
 if(c->lock_fd<0||!safe_file(c->lock_fd,0)||flock(c->lock_fd,LOCK_EX|LOCK_NB))goto fail;
 c->opened=1;c->stop_output=stop;c->context=context;
 int state=load(c);if(state<0)goto fail;
 if(state==1||!same_process(&c->epoch,e)){
  if(state==0&&c->attempted)stop_once(c,NAC_EPOCH_CHANGED);
  c->epoch=*e;c->attempted=c->disabled=c->ready=c->reason=c->stop_called=0;
 }else if(!same_hashes(&c->epoch,e)){
  c->attempted=c->disabled=1;c->reason=NAC_IDENTITY_CHANGED;
 }else if(c->attempted&&!c->disabled){c->disabled=1;c->reason=NAC_SUPERVISOR_RESTART;}
 if(c->disabled)stop_once(c,c->reason);
 if(store_or_disable(c))goto fail;
 return 0;
fail:
 if(c->lock_fd>=0)close(c->lock_fd);
 if(c->directory_fd>=0)close(c->directory_fd);
 wipe(c,sizeof(*c));c->directory_fd=c->lock_fd=-1;return -1;
}
int nac_claim_attempt(struct nac_circuit*c){
 if(!c||!c->opened||c->attempted||c->disabled)return 0;
 c->attempted=1;return store_or_disable(c)?0:1;
}
int nac_mark_ready(struct nac_circuit*c){if(!c||!c->opened||!c->attempted||c->disabled)return 0;c->ready=1;return 1;}
int nac_trip(struct nac_circuit*c,unsigned reason){
 if(!c||!c->opened||reason==NAC_NONE||reason>NAC_EPOCH_CHANGED)return -1;
 if(c->disabled)return 0;
 c->attempted=c->disabled=1;c->ready=0;c->reason=reason;
 stop_once(c,reason);return store_or_disable(c);
}
int nac_observe_epoch(struct nac_circuit*c,const struct nac_epoch*e){
 if(!c||!c->opened)return -1;
 if(!epoch_valid(e)){(void)nac_trip(c,NAC_METADATA_LOST);return -1;}
 if(same_process(&c->epoch,e))return same_hashes(&c->epoch,e)?0:nac_trip(c,NAC_IDENTITY_CHANGED);
 c->ready=0;stop_once(c,NAC_EPOCH_CHANGED);c->epoch=*e;c->attempted=c->disabled=c->ready=c->reason=c->stop_called=0;
 return store_or_disable(c)?-1:1;
}
enum nac_route nac_choose(const struct nac_circuit*c,enum nac_phase phase){
 if(phase!=NAC_NEW_REQUEST)return NAC_DROP_OLD;
 return c&&c->opened&&c->attempted&&c->ready&&!c->disabled?NAC_NATIVE:NAC_LEGACY;
}
