/* Standalone supervisor experiment, never installed/enabled by a builder.
 * It observes a fingerprinted mico and controls only its exact forked broker.
 * A strict V-subscription client exists; the matching hook is a separate
 * experiment. Without a valid authenticated peer/metadata, no broker launches.
 * A capture candidate is never advertised as production audio READY. Host builds alone
 * accept a synthetic framed notification pipe and fake /proc observations.
 */
#define _GNU_SOURCE
#define OPENSSL_SUPPRESS_DEPRECATED /* Published stock OpenSSL1.0 SHA256 ABI. */
#include "native-audio-circuit.h"
#include "native-config-lifecycle-wire.h"
#include "native-voice-readiness.h"
#include "native-broker-supervision-wire.h"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#include "session-owner.h"
#pragma GCC diagnostic pop
#include <openssl/sha.h>
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

/* Modern cross headers redirect stat to newer glibc entry points. The stock
 * ARM glibc2.25 ABI exposes the explicit version3 stat64 functions instead. */
#if defined(__arm__)
typedef struct stat64 nas_stat;
extern int __fxstat64(int,int,struct stat64*);
extern int __lxstat64(int,const char*,struct stat64*);
#define NAS_FSTAT(fd,out) __fxstat64(3,(fd),(out))
#define NAS_LSTAT(path,out) __lxstat64(3,(path),(out))
#else
typedef struct stat nas_stat;
#define NAS_FSTAT(fd,out) fstat((fd),(out))
#define NAS_LSTAT(path,out) lstat((path),(out))
#endif

#ifndef NAS_MICO_SHA256
#define NAS_MICO_SHA256 "e7d03a1ddc5cd95caabfe6b87b0114236d2f54de07fd66b4e1f738252132f606"
#endif
#ifndef NAS_SDK_SHA256
#define NAS_SDK_SHA256 "6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45"
#endif
#define NAS_FILE_MAX (4U*1024U*1024U)
#define NAS_NOTIFY_BYTES NAS_LIFECYCLE_BYTES
#define NAS_FULL_AUDIT_MS 750U
#define NAS_LIGHT_POLL_MS 50
enum { NAS_WAIT=1,NAS_OBSERVED=2,NAS_LAUNCHED=3,NAS_DISABLED=4,NAS_HOST_READY=5,NAS_STOPPED=6,NAS_EXIT=7,NAS_REFUSED=8,
 NAS_FULL_SCAN=9,NAS_SCAN_TOTAL=10,NAS_CAP_READY=11,NAS_CAP_WITHDRAWN=12,NAS_CAPTURE_BUSY=13 };
static volatile sig_atomic_t stopping;
static void stop_signal(int signal_number){(void)signal_number;stopping=1;}
/* Keep component/socket descriptors out of0..2 even when init closed stdio.
 * Otherwise the child's /dev/null redirection could overwrite its exec/status
 * descriptor. This touches only missing standard descriptors of this process. */
static int ensure_stdio(void){
 for(int fd=0;fd<3;fd++){
  if(fcntl(fd,F_GETFD)>=0)continue;
  if(errno!=EBADF)return -1;
  int sink=open("/dev/null",O_RDWR|O_CLOEXEC);if(sink<0)return -1;
  if(sink!=fd){int result=dup2(sink,fd);close(sink);if(result<0)return -1;}
  else if(fcntl(fd,F_SETFD,0)){close(fd);return -1;}
 }
 return 0;
}
static uint64_t millis(void){struct timespec ts;if(clock_gettime(CLOCK_MONOTONIC,&ts))return 0;return(uint64_t)ts.tv_sec*1000U+(uint64_t)ts.tv_nsec/1000000U;}
static void diagnostic(unsigned event,unsigned code,unsigned pid){printf("{\"event\":%u,\"code\":%u,\"pid\":%u,\"at_ms\":%llu}\n",event,code,pid,(unsigned long long)millis());fflush(stdout);}
static int decimal(const char*p,uint64_t*out){
 if(!p||!*p||strlen(p)>20)return -1;
 uint64_t value=0;
 for(;*p;p++){if(*p<'0'||*p>'9'||value>(UINT64_MAX-(unsigned)(*p-'0'))/10U)return -1;value=value*10U+(unsigned)(*p-'0');}
 *out=value;return 0;
}
static int decode_sha(const char*text,unsigned char*out){
 if(strlen(text)!=64)return -1;
 for(unsigned i=0;i<32;i++){unsigned value=0;for(unsigned j=0;j<2;j++){unsigned char ch=(unsigned char)text[i*2U+j];
  unsigned v=ch>='0'&&ch<='9'?(unsigned)(ch-'0'):ch>='a'&&ch<='f'?(unsigned)(ch-'a')+10U:99U;
  if(v>15)return -1;
  value=value*16U+v;}out[i]=(unsigned char)value;}return 0;
}
static int equal_stat(const nas_stat*a,const nas_stat*b){return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&
 a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;}
static int trusted_fd(int fd,nas_stat*out){return !NAS_FSTAT(fd,out)&&S_ISREG(out->st_mode)&&out->st_uid==0&&!(out->st_mode&022)&&out->st_nlink==1&&out->st_size>0&&out->st_size<=(off_t)NAS_FILE_MAX;}
struct component{const char*path;nas_stat stat;unsigned char sha[32];int hashed;};
static int component_open(struct component*c,const unsigned char*expected){
 int fd=open(c->path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(fd<0)return -1;nas_stat before,after;
 if(!trusted_fd(fd,&before)){close(fd);return -1;}
 if(!c->hashed||!equal_stat(&before,&c->stat)){
  SHA256_CTX digest;unsigned char block[8192],result[32];size_t total=0;int good=SHA256_Init(&digest)==1;
  while(good){ssize_t n=read(fd,block,sizeof(block));if(n<0&&errno==EINTR)continue;if(n<0){good=0;break;}if(!n)break;
   if((size_t)n>NAS_FILE_MAX-total||SHA256_Update(&digest,block,(size_t)n)!=1){good=0;break;}total+=(size_t)n;}
  if(!good||SHA256_Final(result,&digest)!=1||NAS_FSTAT(fd,&after)||!equal_stat(&before,&after)||total!=(size_t)before.st_size||
     (expected&&memcmp(result,expected,32))){close(fd);return -1;}
  memcpy(c->sha,result,32);c->stat=before;c->hashed=1;
 }
 if(expected&&memcmp(c->sha,expected,32)){close(fd);return -1;}return fd;
}
struct process{uint32_t pid,parent;uint64_t ticks;};
static int proc_path(char*out,size_t cap,const char*root,unsigned pid,const char*leaf){int n=snprintf(out,cap,"%s/%u/%s",root,pid,leaf);return n>0&&(size_t)n<cap?0:-1;}
static int read_bounded(const char*path,char*out,size_t cap){int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);if(fd<0)return -1;size_t used=0;
 while(used<cap-1){ssize_t n=read(fd,out+used,cap-1-used);if(n<0&&errno==EINTR)continue;if(n<0){close(fd);return -1;}if(!n)break;used+=(size_t)n;}
 char extra;ssize_t n=read(fd,&extra,1);close(fd);if(n!=0||!used)return -1;out[used]=0;return 0;}
static int process_read(const char*root,unsigned pid,struct process*out){
 char path[PATH_MAX],data[4096];if(proc_path(path,sizeof(path),root,pid,"stat")||read_bounded(path,data,sizeof(data)))return -1;
 char*first=strchr(data,' '),*last=strrchr(data,')');if(!first||!last||first>=last||last[1]!=' '||last[2]=='Z')return -1;
 *first=0;uint64_t parsed;if(decimal(data,&parsed)||parsed!=pid)return -1;char*p=last+2;memset(out,0,sizeof(*out));out->pid=pid;
 for(unsigned field=3;field<=22;field++){
  char*end=strchr(p,' ');if(field!=22&&!end)return -1;
  if(field==4||field==22){char saved=end?*end:0;if(end)*end=0;uint64_t value=0;int bad=decimal(p,&value);if(end)*end=saved;
   if(bad||(field==4&&value>UINT32_MAX))return -1;
   if(field==4)out->parent=(uint32_t)value;else out->ticks=value;}
  if(end)p=end+1;
 }
 return out->ticks?0:-1;
}
static int exe_matches(const char*root,unsigned pid,const struct component*component){
 char path[PATH_MAX],link[PATH_MAX];if(proc_path(path,sizeof(path),root,pid,"exe"))return 0;
 ssize_t n=readlink(path,link,sizeof(link)-1);if(n<0||(size_t)n>=sizeof(link)-1)return 0;link[n]=0;if(strcmp(link,component->path))return 0;
 /* Following this special symlink is intentional; a real /proc path is the
  * kernel's executable reference. A fake root is allowed only in host builds. */
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 0;nas_stat s;
 int good=!NAS_FSTAT(fd,&s)&&equal_stat(&s,&component->stat);close(fd);return good;
}
/* /proc maps grows as stock creates threads/dlopen mappings. Prove the
 * exact SDK line with bounded memory; never confuse a >64 KiB listing with
 * an unloaded SDK. Caller still rechecks the immutable process identity.
 * Each kernel line is bounded independently and total work remains finite. */
static int sdk_mapped(const char*root,unsigned pid,const struct component*sdk){
  char path[PATH_MAX],line[PATH_MAX+256];
  if(proc_path(path,sizeof(path),root,pid,"maps"))return 0;
  int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);if(fd<0)return 0;
  FILE*input=fdopen(fd,"r");if(!input){close(fd);return 0;}
  size_t total=0;int found=0;
  while(fgets(line,sizeof(line),input)){
    size_t bytes=strlen(line);
    if(!bytes||bytes>NAS_FILE_MAX-total)break;
    total+=bytes;
    /* A truncated line may not be joined to a later valid-looking record. */
    if(line[bytes-1]!='\n'&&!feof(input))break;
    if(line[bytes-1]=='\n')line[--bytes]=0;
    unsigned long start,stop,offset;unsigned device_major,device_minor;unsigned long long inode;char permissions[5];int consumed=0;
    int count=sscanf(line,"%lx-%lx %4s %lx %x:%x %llu %n",&start,&stop,permissions,&offset,&device_major,&device_minor,&inode,&consumed);
    if(count==7&&consumed>0&&start<stop&&!strcmp(line+consumed,sdk->path)&&inode==(unsigned long long)sdk->stat.st_ino&&
       device_major==major(sdk->stat.st_dev)&&device_minor==minor(sdk->stat.st_dev)){found=1;break;}
  }
  fclose(input);return found;
}
struct options{const char*directory,*mico,*sdk,*broker,*worker,*client,*socket,*proc_root,*export_dir;int notify_fd,supervised;};
static int options_read(int argc,char**argv,struct options*out){
 memset(out,0,sizeof(*out));out->proc_root="/proc";out->notify_fd=-1;unsigned seen=0;
 for(int i=1;i<argc;i+=2){if(i+1>=argc)return -1;const char*value=argv[i+1];unsigned bit=0;const char**target=NULL;
  if(!strcmp(argv[i],"--state-dir")){target=&out->directory;bit=1;}
  else if(!strcmp(argv[i],"--mico-exe")){target=&out->mico;bit=2;}
  else if(!strcmp(argv[i],"--sdk")){target=&out->sdk;bit=4;}
  else if(!strcmp(argv[i],"--broker")){target=&out->broker;bit=8;}
  else if(!strcmp(argv[i],"--worker")){target=&out->worker;bit=16;}
  else if(!strcmp(argv[i],"--snapshot-client")){target=&out->client;bit=32;}
  else if(!strcmp(argv[i],"--socket")){target=&out->socket;bit=64;}
  else if(!strcmp(argv[i],"--export-dir")){target=&out->export_dir;bit=512;}
  else if(!strcmp(argv[i],"--broker-contract")){if(strcmp(value,"supervised-v1"))return -1;out->supervised=1;bit=1024;}
#ifdef NAS_HOST_TEST
  else if(!strcmp(argv[i],"--test-proc-root")){target=&out->proc_root;bit=128;}
  else if(!strcmp(argv[i],"--test-notify-fd")){uint64_t fd;if(decimal(value,&fd)||fd<3||fd>INT_MAX)return -1;out->notify_fd=(int)fd;bit=256;}
#endif
  else return -1;
  if(seen&bit)return -1;
  seen|=bit;if(target){if(value[0]!='/'||strlen(value)>=PATH_MAX)return -1;*target=value;}
 }
 return(seen&127U)==127U&&(!out->supervised||out->export_dir)?0:-1;
}
struct supervisor{
 struct options options;struct nac_circuit circuit;struct component mico,sdk,broker,worker,client;
 unsigned char expected_mico[32],expected_sdk[32],notification[NAS_NOTIFY_BYTES];size_t notification_used;
 struct process child;int owns_child,notification_valid,notification_socket;uint64_t factory,notification_deadline;int have_epoch;
 struct nvr_record published_record;int published_valid;
 struct nbs_supervision_state capability;uint64_t last_capability_generation;int capability_valid,status_fd,capture_busy;
 struct nac_epoch observed_epoch;int observation_cached,observed_status;uint64_t next_full_audit;
 unsigned full_scans,light_checks;int identity_pin_lost;
};
/* An active capability pins an already fully verified identity. Temporary
 * fork children inherit /proc/exe and SDK maps until exec; they remain extra
 * candidates, never accepted by ancestry alone. Only a fresh unique audit may
 * resolve that ambiguity, within a maximum 50ms retry window. */
#define NAS_ENUM_RECHECK_MS 50U
#define NAS_SCAN_TRANSIENT (-2)
struct nas_identity_pin { struct nac_epoch epoch;struct component mico,sdk; };
static int pinned_identity_same(struct supervisor*s,const struct nas_identity_pin*pin){
 struct component mico=pin->mico,sdk=pin->sdk;
 int mico_fd=component_open(&mico,pin->epoch.exe_sha256),sdk_fd=component_open(&sdk,pin->epoch.sdk_sha256);
 int good=mico_fd>=0&&sdk_fd>=0&&equal_stat(&mico.stat,&pin->mico.stat)&&equal_stat(&sdk.stat,&pin->sdk.stat);
 if(mico_fd>=0)close(mico_fd);
 if(sdk_fd>=0)close(sdk_fd);
 if(!good)return 0;
 struct process first,again;
 return !process_read(s->options.proc_root,pin->epoch.pid,&first)&&first.ticks==pin->epoch.birth_ticks&&
  exe_matches(s->options.proc_root,pin->epoch.pid,&pin->mico)&&sdk_mapped(s->options.proc_root,pin->epoch.pid,&pin->sdk)&&
  !process_read(s->options.proc_root,pin->epoch.pid,&again)&&again.ticks==first.ticks&&
  exe_matches(s->options.proc_root,pin->epoch.pid,&pin->mico);
}
static int observe_full_once(struct supervisor*s,struct nac_epoch*out,const struct nas_identity_pin*pin){
 int mico=component_open(&s->mico,s->expected_mico),sdk=component_open(&s->sdk,s->expected_sdk);
 if(mico<0||sdk<0){if(mico>=0)close(mico);if(sdk>=0)close(sdk);return -1;}close(mico);close(sdk);
 DIR*directory=opendir(s->options.proc_root);if(!directory)return -1;
 int found=0,transient=0,result=0;struct dirent*entry;
 for(;;){
  errno=0;entry=readdir(directory);if(!entry){if(errno)result=-1;break;}
  uint64_t number;if(decimal(entry->d_name,&number)||number<=1||number>INT_MAX)continue;
  unsigned pid=(unsigned)number;if(!exe_matches(s->options.proc_root,pid,&s->mico))continue;
  struct process first,again;
  if(process_read(s->options.proc_root,pid,&first)){
   if(!pin||pid==pin->epoch.pid){result=-1;break;}transient=1;continue;
  }
  int mapped=sdk_mapped(s->options.proc_root,pid,&s->sdk);
  if(process_read(s->options.proc_root,pid,&again)||first.ticks!=again.ticks||
     !exe_matches(s->options.proc_root,pid,&s->mico)){
   if(!pin||pid==pin->epoch.pid){result=-1;break;}transient=1;continue;
  }
  if(pin&&pid!=pin->epoch.pid){
   /* An independent matching executable is always ambiguous. A direct child
    * is eligible only for re-audit; persistent children still fail closed. */
   if(first.parent!=pin->epoch.pid||again.parent!=pin->epoch.pid||first.ticks<pin->epoch.birth_ticks){result=-1;break;}
   transient=1;continue;
  }
  if(!mapped||(pin&&first.ticks!=pin->epoch.birth_ticks)||found){result=-1;break;}
  found=1;memset(out,0,sizeof(*out));out->pid=pid;out->birth_ticks=first.ticks;
  memcpy(out->exe_sha256,s->mico.sha,32);memcpy(out->sdk_sha256,s->sdk.sha,32);
 }
 closedir(directory);if(result<0)return -1;
 if(pin&&(transient||!found))return NAS_SCAN_TRANSIENT;
 return found;
}
static int observe_full(struct supervisor*s,struct nac_epoch*out){
 struct nas_identity_pin pin={0};
 s->identity_pin_lost=0;
 int pinned=s->observation_cached&&s->observed_status==1&&s->observed_epoch.pid>1&&
  (!s->have_epoch||(s->observed_epoch.pid==s->circuit.epoch.pid&&s->observed_epoch.birth_ticks==s->circuit.epoch.birth_ticks));
 if(pinned){pin.epoch=s->observed_epoch;pin.mico=s->mico;pin.sdk=s->sdk;
  if(!pinned_identity_same(s,&pin)){s->identity_pin_lost=1;return -1;}}
 int result=observe_full_once(s,out,pinned?&pin:NULL);
 if(pinned&&!pinned_identity_same(s,&pin)){s->identity_pin_lost=1;return -1;}
 if(result!=NAS_SCAN_TRANSIENT)return result;
 if(!pinned)return -1;
 uint64_t start=millis();if(!start||start>UINT64_MAX-NAS_ENUM_RECHECK_MS)return -1;
 uint64_t deadline=start+NAS_ENUM_RECHECK_MS;
 while(!stopping){
  uint64_t now=millis();if(!now||now>=deadline)return -1;
  uint64_t remaining=deadline-now;int pause=remaining<5U?(int)remaining:5;
  (void)poll(NULL,0,pause);
  if(!pinned_identity_same(s,&pin)){s->identity_pin_lost=1;return -1;}
  if(millis()>=deadline)return -1;
  memset(out,0,sizeof(*out));result=observe_full_once(s,out,&pin);
  /* No success after the window, and no cached success while ambiguous. */
  if(!pinned_identity_same(s,&pin)){s->identity_pin_lost=1;return -1;}
  if(millis()>deadline)return -1;
  if(result!=NAS_SCAN_TRANSIENT)return result;
 }
 return -1;
}
/* Full enumeration/hash metadata/maps checks are intentionally not a 20 Hz
 * operation. Between full audits only the already-known PID/birth/exe is read.
 * Identity failures are immediate; only the separate bounded full-audit path
 * may re-observe a direct fork child or disappearing enumeration candidate. */
static int observe(struct supervisor*s,struct nac_epoch*out,int force){
 uint64_t now=millis();
 if(!force&&s->observation_cached&&s->observed_status==1&&now<s->next_full_audit){
  struct process current;if(s->light_checks<UINT_MAX)s->light_checks++;
  if(process_read(s->options.proc_root,s->observed_epoch.pid,&current)||current.ticks!=s->observed_epoch.birth_ticks||
     !exe_matches(s->options.proc_root,s->observed_epoch.pid,&s->mico))force=1;
 }
 if(force||!s->observation_cached||now>=s->next_full_audit){
  /* Keep the previous verified pin intact until the fresh audit concludes. */
  struct nac_epoch fresh={0};int status=observe_full(s,&fresh);
  s->observed_epoch=fresh;s->observed_status=status;s->observation_cached=1;
  /* Fail this old epoch closed now, but recognize a genuinely new process on
   * the next main-loop audit. Persistent ambiguity keeps the normal budget. */
  s->next_full_audit=millis()+(s->identity_pin_lost?0U:NAS_FULL_AUDIT_MS);if(s->full_scans<UINT_MAX)s->full_scans++;
#ifdef NAS_HOST_TEST
  diagnostic(NAS_FULL_SCAN,s->full_scans,s->light_checks);
#endif
 }
 *out=s->observed_epoch;return s->observed_status;
}
static int child_exact(struct supervisor*s){struct process current;return s->owns_child&&s->child.pid>1&&s->child.ticks&&
 !process_read("/proc",s->child.pid,&current)&&current.parent==(uint32_t)getpid()&&current.ticks==s->child.ticks;}
static int reap(struct supervisor*s){if(!s->owns_child)return 0;int status;pid_t p=waitpid((pid_t)s->child.pid,&status,WNOHANG);
 if(p==(pid_t)s->child.pid||(p<0&&errno==ECHILD)){s->owns_child=0;memset(&s->child,0,sizeof(s->child));return 1;}return 0;}
static void stop_output(void*context,unsigned reason){
 struct supervisor*s=context;
 /* A capture candidate/exec/mock never sets published_valid. Withdraw the
  * exact capability record before stopping the owned broker or doing I/O. */
 if(s->published_valid){int removed=nvr_withdraw(s->options.directory,&s->published_record);if(removed>=0)s->published_valid=0;}
 s->capability_valid=0;
 if(s->status_fd>=0){close(s->status_fd);s->status_fd=-1;}
 if(!s->owns_child)return;
 unsigned pid=s->child.pid;if(!reap(s)&&child_exact(s))(void)kill((pid_t)pid,SIGTERM);
 uint64_t deadline=millis()+750U;
 while(s->owns_child&&millis()<deadline){if(reap(s))break;(void)poll(NULL,0,10);}
 if(s->owns_child&&child_exact(s))(void)kill((pid_t)pid,SIGKILL);
 deadline=millis()+250U;while(s->owns_child&&millis()<deadline){if(reap(s))break;(void)poll(NULL,0,10);}
 diagnostic(NAS_STOPPED,reason,pid);
}
static void child_close_extra(int keep,int status){DIR*d=opendir("/proc/self/fd");if(!d)_exit(126);int own=dirfd(d);struct dirent*entry;
 while((entry=readdir(d))){uint64_t fd;if(decimal(entry->d_name,&fd)||fd<3||fd>INT_MAX||(int)fd==own||(int)fd==keep||(int)fd==status)continue;close((int)fd);}closedir(d);}
static int launch(struct supervisor*s){
 /* lx06_session_read returns a BUSY boolean, not a C success code. Capture
  * waits for idle, without consuming the epoch's single persistent attempt. */
 if(lx06_session_busy()){if(!s->capture_busy)diagnostic(NAS_CAPTURE_BUSY,1,s->circuit.epoch.pid);s->capture_busy=1;return 1;}
 s->capture_busy=0;
 struct nac_epoch again;if(observe(s,&again,1)!=1||again.pid!=s->circuit.epoch.pid||again.birth_ticks!=s->circuit.epoch.birth_ticks)return -1;
 int binary=component_open(&s->broker,NULL),worker=component_open(&s->worker,NULL),client=component_open(&s->client,NULL);
 if(binary<0||worker<0||client<0){if(binary>=0)close(binary);if(worker>=0)close(worker);if(client>=0)close(client);return -1;}
 close(worker);close(client);
 if(lx06_session_busy()){close(binary);s->capture_busy=1;diagnostic(NAS_CAPTURE_BUSY,1,s->circuit.epoch.pid);return 1;}
 int channel[2]={-1,-1};
 if(s->options.supervised){
  if(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0,channel)){close(binary);return -1;}
  int enabled=1;if(setsockopt(channel[0],SOL_SOCKET,SO_PASSCRED,&enabled,sizeof(enabled))){close(channel[0]);close(channel[1]);close(binary);return -1;}
 }
 if(!nac_claim_attempt(&s->circuit)){if(channel[0]>=0)close(channel[0]);if(channel[1]>=0)close(channel[1]);close(binary);return -1;}
 pid_t parent=getpid(),child=fork();
 if(child<0){if(channel[0]>=0)close(channel[0]);if(channel[1]>=0)close(channel[1]);close(binary);return -1;}
 if(!child){
  if(channel[0]>=0)close(channel[0]);
  signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);
  if(setpgid(0,0)||prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()!=parent)_exit(126);
  int sink=open("/dev/null",O_RDWR|O_CLOEXEC);if(sink<0)_exit(126);
  for(int fd=0;fd<3;fd++)if(dup2(sink,fd)<0)_exit(126);
  if(sink>2)close(sink);
  char pid[24];int n=snprintf(pid,sizeof(pid),"%u",s->circuit.epoch.pid);if(n<=0||(size_t)n>=sizeof(pid))_exit(126);
  char descriptor[24],birth[24],factory[24];
  char*args[21]={(char*)s->options.broker,"--serve","--socket",(char*)s->options.socket,"--worker",(char*)s->options.worker,
    "--snapshot-client",(char*)s->options.client,"--sdk",(char*)s->options.sdk,"--mico-pid",pid,NULL};
  if(s->options.supervised){
   if(fcntl(channel[1],F_SETFD,0))_exit(126);
   n=snprintf(descriptor,sizeof(descriptor),"%d",channel[1]);if(n<=0||(size_t)n>=sizeof(descriptor))_exit(126);
   n=snprintf(birth,sizeof(birth),"%llu",(unsigned long long)s->circuit.epoch.birth_ticks);if(n<=0||(size_t)n>=sizeof(birth))_exit(126);
   n=snprintf(factory,sizeof(factory),"%llu",(unsigned long long)s->factory);if(n<=0||(size_t)n>=sizeof(factory))_exit(126);
   args[12]="--supervisor-status-fd";args[13]=descriptor;args[14]="--mico-birth";args[15]=birth;
   args[16]="--factory-generation";args[17]=factory;args[18]="--snapshot-export-dir";args[19]=(char*)s->options.export_dir;args[20]=NULL;
  }
  char*environment[]={"PATH=/usr/bin:/bin","LANG=C",NULL};child_close_extra(binary,channel[1]);fexecve(binary,args,environment);_exit(127);
 }
 if(channel[1]>=0)close(channel[1]);
 s->status_fd=channel[0];
 close(binary);(void)setpgid(child,child);s->owns_child=1;s->child.pid=(uint32_t)child;
 uint64_t deadline=millis()+1000U;int ready=0;
 while(millis()<deadline&&!stopping){struct process p;
  if(reap(s))break;
  if(!process_read("/proc",(unsigned)child,&p)&&p.parent==(uint32_t)getpid()){
   s->child=p;if(exe_matches("/proc",(unsigned)child,&s->broker)){ready=1;break;}}
  (void)poll(NULL,0,5);
 }
 if(!ready)return -1;
 diagnostic(NAS_LAUNCHED,0,(unsigned)child);
 /* This host-only readiness is a lifecycle fixture, NOT a real broker/SDK
  * handshake. A production notification/capability adapter is still absent. */
#ifdef NAS_HOST_TEST
 if(!s->options.supervised&&s->notification_valid&&nac_mark_ready(&s->circuit))diagnostic(NAS_HOST_READY,0,(unsigned)child);
#endif
 return 0;
}
static int notification_frame(struct supervisor*s,const unsigned char*p){
 struct nas_lifecycle_state frame;
 if(nas_lc_decode(p,NAS_NOTIFY_BYTES,&frame)||frame.mico_pid!=s->circuit.epoch.pid||frame.birth_ticks!=s->circuit.epoch.birth_ticks)return -1;
 unsigned kind=frame.kind;uint64_t generation=frame.factory_generation;
 if(kind!=1)return kind==2?-NAC_CONFIG_CHANGED:kind==3?-NAC_FACTORY_CHANGED:-NAC_METADATA_LOST;
 if(s->factory&&generation!=s->factory)return -NAC_FACTORY_CHANGED;
 s->factory=generation;s->notification_valid=1;return 0;
}
#ifdef NAS_HOST_TEST
static int notification_pipe(struct supervisor*s){
 if(s->options.notify_fd<3)return -1;
 for(unsigned limit=0;limit<8;limit++){
  ssize_t n=read(s->options.notify_fd,s->notification+s->notification_used,NAS_NOTIFY_BYTES-s->notification_used);
  if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))return 0;
  if(n<0&&errno==EINTR)continue;
  if(n<=0)return -1;
  s->notification_used+=(size_t)n;if(s->notification_used<NAS_NOTIFY_BYTES)continue;
  s->notification_used=0;int status=notification_frame(s,s->notification);if(status)return status;
 }
 return 0;
}
#endif
static int export_directory(const char*path){
 if(!path)return -1;
 if(mkdir(path,0700)&&errno!=EEXIST)return -1;
 int fd=open(path,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);if(fd<0)return -1;nas_stat s;
 int good=!NAS_FSTAT(fd,&s)&&S_ISDIR(s.st_mode)&&s.st_uid==0&&(s.st_mode&07777)==0700;close(fd);return good?0:-1;
}
static int connect_notification(struct supervisor*s){
 if(!s->options.export_dir)return -1;
 char path[sizeof(((struct sockaddr_un*)0)->sun_path)];
 int count=snprintf(path,sizeof(path),"%s/export.%u.%llu.sock",s->options.export_dir,s->circuit.epoch.pid,(unsigned long long)s->circuit.epoch.birth_ticks);
 if(count<=0||(size_t)count>=sizeof(path)||export_directory(s->options.export_dir))return -1;
 nas_stat before,after;
 if(NAS_LSTAT(path,&before))return errno==ENOENT?0:-1;
 if(!S_ISSOCK(before.st_mode)||before.st_uid!=0||(before.st_mode&07777)!=0600)return -1;
 int fd=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC|SOCK_NONBLOCK,0);if(fd<0)return -1;
 struct sockaddr_un address={0};address.sun_family=AF_UNIX;memcpy(address.sun_path,path,(size_t)count+1U);
 if(connect(fd,(struct sockaddr*)&address,sizeof(address))){int saved=errno;close(fd);return saved==ENOENT||saved==ECONNREFUSED||saved==EAGAIN?0:-1;}
 struct ucred peer; socklen_t bytes=sizeof(peer);struct process process;
 int good=!getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&peer,&bytes)&&bytes==sizeof(peer)&&peer.uid==0&&peer.pid>1&&
  (unsigned)peer.pid==s->circuit.epoch.pid&&!process_read("/proc",(unsigned)peer.pid,&process)&&process.ticks==s->circuit.epoch.birth_ticks&&
  exe_matches("/proc",(unsigned)peer.pid,&s->mico)&&!NAS_LSTAT(path,&after)&&before.st_dev==after.st_dev&&before.st_ino==after.st_ino;
 if(!good||send(fd,"V",1,MSG_NOSIGNAL|MSG_DONTWAIT)!=1){close(fd);return -1;}
 s->notification_socket=fd;s->notification_deadline=millis()+1000U;return 1;
}
static int notification(struct supervisor*s){
#ifdef NAS_HOST_TEST
 if(s->options.notify_fd>=3)return notification_pipe(s);
#endif
 if(s->notification_socket<0){int status=connect_notification(s);if(status<=0)return status;}
 for(unsigned limit=0;limit<8;limit++){
  unsigned char packet[NAS_NOTIFY_BYTES];struct iovec part={packet,sizeof(packet)};struct msghdr message={0};message.msg_iov=&part;message.msg_iovlen=1;
  ssize_t n=recvmsg(s->notification_socket,&message,MSG_DONTWAIT|MSG_TRUNC);
  if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))return 0;
  if(n<0&&errno==EINTR)continue;
  if(n!=(ssize_t)NAS_NOTIFY_BYTES||(message.msg_flags&MSG_TRUNC))return -1;
  int status=notification_frame(s,packet);if(status)return status;
 }
 return 0;
}
static void notification_reset(struct supervisor*s){
 if(s->notification_socket>=0)close(s->notification_socket);
 s->notification_socket=-1;
 s->notification_valid=0;s->factory=0;s->notification_used=0;
}
static int capability_same(const struct nbs_supervision_state*a,const struct nbs_supervision_state*b){
 return a->mico_pid==b->mico_pid&&a->mico_birth==b->mico_birth&&a->factory_generation==b->factory_generation&&
  a->broker_pid==b->broker_pid&&a->broker_birth==b->broker_birth&&a->capability_generation==b->capability_generation&&
  a->worker_pid==b->worker_pid&&a->worker_birth==b->worker_birth;
}
static int broker_capability(struct supervisor*s){
 if(s->status_fd<0)return -NAC_BROKER_EXIT;
 for(unsigned limit=0;limit<8;limit++){
  unsigned char wire[NBS_SUPERVISION_BYTES];
  union{struct cmsghdr align;unsigned char bytes[CMSG_SPACE(sizeof(struct ucred))+CMSG_SPACE(sizeof(int)*4U)];}control;
  struct iovec part={wire,sizeof(wire)};struct msghdr message={0};
  memset(&control,0,sizeof(control));message.msg_iov=&part;message.msg_iovlen=1;message.msg_control=control.bytes;message.msg_controllen=sizeof(control.bytes);
  ssize_t n=recvmsg(s->status_fd,&message,MSG_DONTWAIT|MSG_TRUNC|MSG_CMSG_CLOEXEC);
  if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))return 0;
  if(n<0&&errno==EINTR)continue;
  struct ucred credential={0};unsigned credentials=0;int unexpected=0;
  for(struct cmsghdr*c=CMSG_FIRSTHDR(&message);c;c=CMSG_NXTHDR(&message,c)){
   if(c->cmsg_level==SOL_SOCKET&&c->cmsg_type==SCM_CREDENTIALS&&c->cmsg_len==CMSG_LEN(sizeof(credential))){
    memcpy(&credential,CMSG_DATA(c),sizeof(credential));credentials++;
   }else{
    /* Never leak FDs from an unexpected rights message, even on rejection. */
    if(c->cmsg_level==SOL_SOCKET&&c->cmsg_type==SCM_RIGHTS&&c->cmsg_len>=CMSG_LEN(0)){
     size_t bytes=c->cmsg_len-CMSG_LEN(0);int*files=(int*)CMSG_DATA(c);
     for(size_t i=0;i<bytes/sizeof(int);i++)close(files[i]);
    }
    unexpected=1;
   }
  }
  if(n!=(ssize_t)sizeof(wire)||(message.msg_flags&(MSG_TRUNC|MSG_CTRUNC))||unexpected||credentials!=1||
     credential.uid!=0||credential.pid<=1||(uint32_t)credential.pid!=s->child.pid||!child_exact(s)||
     !exe_matches("/proc",s->child.pid,&s->broker))return -NAC_BROKER_EXIT;
  struct nbs_supervision_state frame;
  if(nbs_decode(wire,sizeof(wire),&frame)||frame.mico_pid!=s->circuit.epoch.pid||frame.mico_birth!=s->circuit.epoch.birth_ticks||
     frame.factory_generation!=s->factory||frame.broker_pid!=s->child.pid||frame.broker_birth!=s->child.ticks)return -NAC_METADATA_LOST;
  if(frame.kind==NBS_FAILURE){
   if(!s->capability_valid||!capability_same(&frame,&s->capability))return -NAC_METADATA_LOST;
   return -NAC_BROKER_EXIT;
  }
  if(frame.kind==NBS_WITHDRAW){
   if(!s->last_capability_generation||!capability_same(&frame,&s->capability))return -NAC_METADATA_LOST;
   s->circuit.ready=0;s->capability_valid=0;
   if(s->published_valid){if(nvr_withdraw(s->options.directory,&s->published_record)<0)return -NAC_STORAGE_FAILED;s->published_valid=0;}
   diagnostic(NAS_CAP_WITHDRAWN,0,s->child.pid);continue;
  }
  /* Local seqpacket has no retransmission semantics. Even an identical READY
   * while active is unexpected and must not quietly retain stale readiness. */
  if(s->capability_valid)return -NAC_METADATA_LOST;
  if(frame.capability_generation<=s->last_capability_generation||frame.worker_pid>INT_MAX||
     !nvr_process(frame.worker_pid,frame.worker_birth,s->child.pid)||
     !exe_matches("/proc",frame.worker_pid,&s->worker)||!nvr_process(frame.worker_pid,frame.worker_birth,s->child.pid))return -NAC_METADATA_LOST;
  struct nac_epoch current;
  if(observe(s,&current,1)!=1||current.pid!=s->circuit.epoch.pid||current.birth_ticks!=s->circuit.epoch.birth_ticks)return -NAC_IDENTITY_CHANGED;
  /* Consume queued V invalidation before publishing. A candidate or stale
   * socket is never enough; this packet is the real authorized-WARM/SDK proof. */
  int status=notification(s);if(status<0)return status;
  if(!s->notification_valid||s->factory!=frame.factory_generation)return -NAC_METADATA_LOST;
  struct process self;if(process_read("/proc",(unsigned)getpid(),&self))return -NAC_IDENTITY_CHANGED;
  struct nvr_record record={{NVR_VERSION,NVR_CAPABILITY,frame.capability_generation,frame.mico_pid,frame.mico_birth,
    frame.factory_generation,frame.broker_pid,frame.broker_birth,(uint64_t)getpid(),self.ticks}};
  if(nvr_publish(s->options.directory,&record))return -NAC_STORAGE_FAILED;
  s->published_record=record;s->published_valid=1;s->capability=frame;s->capability_valid=1;s->last_capability_generation=frame.capability_generation;
  if(!nac_mark_ready(&s->circuit))return -NAC_METADATA_LOST;
  diagnostic(NAS_CAP_READY,0,s->child.pid);
 }
 return 0;
}
static void wait_activity(struct supervisor*s){
 int fd=s->notification_socket;
#ifdef NAS_HOST_TEST
 if(s->options.notify_fd>=3)fd=s->options.notify_fd;
#endif
 /* Ready data wakes promptly; missing export and exact PID checks are still
  * serviced at most every50ms. A disabled epoch does not spin on a stale fd. */
 if(!s->have_epoch||s->observed_status!=1||s->circuit.disabled)fd=-1;
 int status=s->have_epoch&&!s->circuit.disabled?s->status_fd:-1;
 struct pollfd items[2]={{fd,POLLIN,0},{status,POLLIN,0}};(void)poll(items,2,NAS_LIGHT_POLL_MS);
}
int main(int argc,char**argv){
 if(ensure_stdio())return 2;
 struct supervisor s;memset(&s,0,sizeof(s));s.notification_socket=s.status_fd=-1;struct rlimit core={0,0};
 if(geteuid()!=0||setrlimit(RLIMIT_CORE,&core)||options_read(argc,argv,&s.options)||decode_sha(NAS_MICO_SHA256,s.expected_mico)||decode_sha(NAS_SDK_SHA256,s.expected_sdk)){
  diagnostic(NAS_REFUSED,1,0);return 2;}
 struct sigaction action={0};action.sa_handler=stop_signal;sigemptyset(&action.sa_mask);sigaction(SIGTERM,&action,NULL);sigaction(SIGINT,&action,NULL);signal(SIGPIPE,SIG_IGN);
 s.mico.path=s.options.mico;s.sdk.path=s.options.sdk;s.broker.path=s.options.broker;s.worker.path=s.options.worker;s.client.path=s.options.client;
#ifdef NAS_HOST_TEST
 if(s.options.notify_fd>=3){int flags=fcntl(s.options.notify_fd,F_GETFL);if(flags<0||fcntl(s.options.notify_fd,F_SETFL,flags|O_NONBLOCK)){diagnostic(NAS_REFUSED,2,0);return 2;}}
#endif
 unsigned waiting=0;
 while(!stopping){
  if(s.owns_child&&reap(&s)&&s.have_epoch&&!s.circuit.disabled){(void)nac_trip(&s.circuit,NAC_BROKER_EXIT);diagnostic(NAS_DISABLED,NAC_BROKER_EXIT,s.circuit.epoch.pid);}
  struct nac_epoch e;int observed=observe(&s,&e,0);
  if(observed!=1){
   if(s.have_epoch&&!s.circuit.disabled){(void)nac_trip(&s.circuit,observed<0?NAC_IDENTITY_CHANGED:NAC_METADATA_LOST);diagnostic(NAS_DISABLED,s.circuit.reason,s.circuit.epoch.pid);notification_reset(&s);}
   if(!waiting){diagnostic(NAS_WAIT,observed<0?1U:0U,0);waiting=1;}wait_activity(&s);continue;
  }
  waiting=0;
  if(!s.have_epoch){if(nac_open(&s.circuit,s.options.directory,&e,stop_output,&s)){diagnostic(NAS_REFUSED,3,e.pid);return 3;}s.have_epoch=1;s.notification_deadline=millis()+1000U;diagnostic(NAS_OBSERVED,0,e.pid);}
  else if(e.pid!=s.circuit.epoch.pid||e.birth_ticks!=s.circuit.epoch.birth_ticks){
   if(nac_observe_epoch(&s.circuit,&e)<0){diagnostic(NAS_REFUSED,4,e.pid);break;}
   if(s.owns_child){(void)nac_trip(&s.circuit,NAC_METADATA_LOST);diagnostic(NAS_DISABLED,NAC_METADATA_LOST,e.pid);}
   notification_reset(&s);s.last_capability_generation=0;s.capability_valid=0;s.notification_deadline=millis()+1000U;diagnostic(NAS_OBSERVED,0,e.pid);
  }
  if(!s.circuit.disabled){
   int status=notification(&s);
   int awaiting_frame=s.notification_socket>=0;
#ifdef NAS_HOST_TEST
   if(s.options.notify_fd>=3)awaiting_frame=1;
#endif
   if(status<0){unsigned reason=status==-NAC_CONFIG_CHANGED?NAC_CONFIG_CHANGED:status==-NAC_FACTORY_CHANGED?NAC_FACTORY_CHANGED:NAC_METADATA_LOST;
    (void)nac_trip(&s.circuit,reason);diagnostic(NAS_DISABLED,reason,e.pid);}
   else if(!s.notification_valid&&awaiting_frame&&millis()>=s.notification_deadline){(void)nac_trip(&s.circuit,NAC_METADATA_LOST);diagnostic(NAS_DISABLED,NAC_METADATA_LOST,e.pid);}
   else if(s.notification_valid&&!s.circuit.attempted){int launched=launch(&s);if(launched<0){(void)nac_trip(&s.circuit,NAC_BROKER_EXIT);diagnostic(NAS_DISABLED,NAC_BROKER_EXIT,e.pid);}}
  }
  if(s.options.supervised&&s.owns_child&&!s.circuit.disabled){int status=broker_capability(&s);
   if(status<0){unsigned reason=(unsigned)(-status);if(reason>NAC_EPOCH_CHANGED)reason=NAC_METADATA_LOST;
    (void)nac_trip(&s.circuit,reason);diagnostic(NAS_DISABLED,reason,e.pid);}}
  if(s.owns_child&&reap(&s)&&!s.circuit.disabled){(void)nac_trip(&s.circuit,NAC_BROKER_EXIT);diagnostic(NAS_DISABLED,NAC_BROKER_EXIT,e.pid);}
  if(s.circuit.disabled)notification_reset(&s);
  wait_activity(&s);
 }
 if(s.have_epoch){(void)nac_trip(&s.circuit,NAC_METADATA_LOST);stop_output(&s,NAC_METADATA_LOST);nac_close(&s.circuit);}
 notification_reset(&s);
#ifdef NAS_HOST_TEST
 diagnostic(NAS_SCAN_TOTAL,s.full_scans,s.light_checks);
#endif
 diagnostic(NAS_EXIT,0,0);return 0;
}
