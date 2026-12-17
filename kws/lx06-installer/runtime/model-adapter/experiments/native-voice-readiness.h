/* Experimental native-output capability contract; never implies capture=READY.
 * Only a root supervisor after actual broker/SDK capability acceptance may
 * publish it. It contains numeric process/generation metadata, never accounts,
 * text, URLs, credentials or pointers. No network operation exists here.
 */
#ifndef LX06_NATIVE_VOICE_READINESS_H
#define LX06_NATIVE_VOICE_READINESS_H
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define NVR_READY_NAME "native-ready"
#define NVR_VERSION 1U
#define NVR_CAPABILITY 1U
#define NVR_FIELDS 10U
#define NVR_BYTES_MAX 256U
#define NVR_CHECK_MS 25U
enum { NVR_VERSION_AT=0,NVR_CAPABILITY_AT=1,NVR_CAP_GENERATION_AT=2,
 NVR_MICO_PID_AT=3,NVR_MICO_TICKS_AT=4,NVR_FACTORY_GENERATION_AT=5,
 NVR_BROKER_PID_AT=6,NVR_BROKER_TICKS_AT=7,NVR_SUPERVISOR_PID_AT=8,NVR_SUPERVISOR_TICKS_AT=9 };
enum { NVR_OK=0,NVR_BAD_DIRECTORY=1,NVR_MISSING_READY=2,NVR_UNSAFE_READY=3,
 NVR_MALFORMED_READY=4,NVR_PROCESS_CHANGED=5,NVR_READY_CHANGED=6,NVR_DIRECTORY_CHANGED=7 };
struct nvr_record { uint64_t value[NVR_FIELDS]; };
#if defined(__arm__)
typedef struct stat64 nvr_stat;
extern int __fxstat64(int,int,struct stat64 *);
#define NVR_FSTAT(fd,s) __fxstat64(3,(fd),(s))
#else
typedef struct stat nvr_stat;
#define NVR_FSTAT(fd,s) fstat((fd),(s))
#endif
struct nvr_snapshot { struct nvr_record record;nvr_stat directory,marker; };
struct nvr_guard { char path[PATH_MAX];struct nvr_snapshot snapshot;uint64_t next_check;unsigned reason;int pinned,revoked; };

static inline int nvr_record_valid(const struct nvr_record*r) {
 if(!r||r->value[0]!=NVR_VERSION||r->value[1]!=NVR_CAPABILITY)return 0;
 for(unsigned i=2;i<NVR_FIELDS;i++)if(!r->value[i])return 0;
 const unsigned pid[]={NVR_MICO_PID_AT,NVR_BROKER_PID_AT,NVR_SUPERVISOR_PID_AT};
 for(unsigned i=0;i<3;i++)if(r->value[pid[i]]<=1||r->value[pid[i]]>INT_MAX)return 0;
 return r->value[NVR_BROKER_PID_AT]!=r->value[NVR_SUPERVISOR_PID_AT]&&
        r->value[NVR_MICO_PID_AT]!=r->value[NVR_BROKER_PID_AT]&&
        r->value[NVR_MICO_PID_AT]!=r->value[NVR_SUPERVISOR_PID_AT];
}
static inline int nvr_decimal(const char*p,size_t n,uint64_t*out) {
 if(!n||n>20||(n>1&&p[0]=='0'))return -1;
 uint64_t v=0;
 for(size_t i=0;i<n;i++){if(p[i]<'0'||p[i]>'9'||v>(UINT64_MAX-(unsigned)(p[i]-'0'))/10U)return -1;v=v*10U+(unsigned)(p[i]-'0');}
 *out=v;return 0;
}
static inline int nvr_parse(const char*text,size_t bytes,struct nvr_record*out) {
 if(!text||!out||!bytes||bytes>NVR_BYTES_MAX||text[bytes-1]!='\n')return -1;
 struct nvr_record record;size_t at=0;
 for(unsigned i=0;i<NVR_FIELDS;i++){
  size_t begin=at;while(at<bytes&&text[at]>='0'&&text[at]<='9')at++;
  if(nvr_decimal(text+begin,at-begin,&record.value[i])||at>=bytes||text[at++]!=(i+1==NVR_FIELDS?'\n':' '))return -1;
 }
 if(at!=bytes||!nvr_record_valid(&record))return -1;
 *out=record;return 0;
}
static inline int nvr_encode(const struct nvr_record*r,char*out,size_t capacity) {
 if(!nvr_record_valid(r)||!out)return -1;
 size_t used=0;
 for(unsigned i=0;i<NVR_FIELDS;i++){
  int n=snprintf(out+used,capacity>used?capacity-used:0,"%llu%c",(unsigned long long)r->value[i],i+1==NVR_FIELDS?'\n':' ');
  if(n<=0||(size_t)n>=capacity-used)return -1;
  used+=(size_t)n;
 }
 return used<=NVR_BYTES_MAX?(int)used:-1;
}
static inline int nvr_same_inode(const nvr_stat*a,const nvr_stat*b){return a->st_dev==b->st_dev&&a->st_ino==b->st_ino;}
static inline int nvr_same_file(const nvr_stat*a,const nvr_stat*b){return nvr_same_inode(a,b)&&a->st_size==b->st_size&&
 a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
 a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;}
/* Resolve every component with NOFOLLOW; pinning just the final component
 * would still follow a replaced/symlinked ancestor under /tmp. */
static inline int nvr_directory(const char*path,nvr_stat*out) {
 if(geteuid()!=0||!path||path[0]!='/'||!path[1]||strlen(path)>=PATH_MAX)return -1;
 int dir=open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);if(dir<0)return -1;
 const char*p=path+1;
 while(*p){const char*end=strchr(p,'/');size_t n=end?(size_t)(end-p):strlen(p);char component[NAME_MAX+1];
  if(!n||n>NAME_MAX||(n==1&&p[0]=='.')||(n==2&&p[0]=='.'&&p[1]=='.')){close(dir);return -1;}
  memcpy(component,p,n);component[n]=0;int next=openat(dir,component,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
  close(dir);if(next<0)return -1;dir=next;if(!end)break;p=end+1;if(!*p){close(dir);return -1;}
 }
 nvr_stat st;if(NVR_FSTAT(dir,&st)||!S_ISDIR(st.st_mode)||st.st_uid!=0||(st.st_mode&07777)!=0700){close(dir);return -1;}
 if(out)*out=st;
 return dir;
}
static inline int nvr_regular(const nvr_stat*s){return S_ISREG(s->st_mode)&&s->st_uid==0&&
 (s->st_mode&07777)==0600&&s->st_nlink==1&&s->st_size>0&&s->st_size<=(off_t)NVR_BYTES_MAX;}
static inline int nvr_read_at(int dir,struct nvr_snapshot*out) {
 int fd=openat(dir,NVR_READY_NAME,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
 if(fd<0)return errno==ENOENT?NVR_MISSING_READY:NVR_UNSAFE_READY;
 nvr_stat before,after;if(NVR_FSTAT(fd,&before)||!nvr_regular(&before)){close(fd);return NVR_UNSAFE_READY;}
 char data[NVR_BYTES_MAX+1];size_t used=0;int good=0;
 while(used<sizeof(data)){ssize_t n=read(fd,data+used,sizeof(data)-used);if(n<0&&errno==EINTR)continue;
  if(n<0)break;
  if(!n){good=used==(size_t)before.st_size;break;}used+=(size_t)n;}
 if(NVR_FSTAT(fd,&after)||!nvr_same_file(&before,&after)||!nvr_regular(&after))good=0;
 close(fd);
 if(!good||nvr_parse(data,used,&out->record))return NVR_MALFORMED_READY;
 out->marker=after;return NVR_OK;
}
static inline int nvr_process(uint64_t pid,uint64_t ticks,uint64_t parent) {
 if(pid<=1||pid>INT_MAX||!ticks)return 0;
 char path[64],data[4096];
 int length=snprintf(path,sizeof(path),"/proc/%llu/stat",(unsigned long long)pid);if(length<=0||(size_t)length>=sizeof(path))return 0;
 int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);if(fd<0)return 0;nvr_stat st;
 if(NVR_FSTAT(fd,&st)||!S_ISREG(st.st_mode)||st.st_uid!=0){close(fd);return 0;}
 size_t used=0;int good=0;while(used<sizeof(data)-1){ssize_t n=read(fd,data+used,sizeof(data)-1-used);
  if(n<0&&errno==EINTR)continue;
  if(n<0)break;
  if(!n){good=1;break;}used+=(size_t)n;}close(fd);if(!good)return 0;data[used]=0;
 char*first=strchr(data,' '),*end=strrchr(data,')');uint64_t observed=0;
 if(!first||!end||first>=end||nvr_decimal(data,(size_t)(first-data),&observed)||observed!=pid||end[1]!=' '||
    !end[2]||end[2]=='Z'||end[2]=='X'||end[2]=='x')return 0;
 char*p=end+2;uint64_t ppid=0,birth=0;
 for(unsigned field=3;field<=22;field++){char*space=strchr(p,' ');if(!space)return 0;
  if(field==4&&nvr_decimal(p,(size_t)(space-p),&ppid))return 0;
  if(field==22&&nvr_decimal(p,(size_t)(space-p),&birth))return 0;
  p=space+1;}
 return birth==ticks&&(!parent||ppid==parent);
}
static inline int nvr_processes(const struct nvr_record*r) {
 return nvr_process(r->value[3],r->value[4],0)&&nvr_process(r->value[8],r->value[9],0)&&
        nvr_process(r->value[6],r->value[7],r->value[8]);
}
static inline unsigned nvr_snapshot_read(const char*path,struct nvr_snapshot*out) {
 memset(out,0,sizeof(*out));int dir=nvr_directory(path,&out->directory);if(dir<0)return NVR_BAD_DIRECTORY;
 unsigned result=(unsigned)nvr_read_at(dir,out);close(dir);if(result)return result;
 return nvr_processes(&out->record)?NVR_OK:NVR_PROCESS_CHANGED;
}
static inline void nvr_guard_init(struct nvr_guard*g,const char*path) {
 memset(g,0,sizeof(*g));if(path&&strlen(path)<sizeof(g->path))strcpy(g->path,path);
}
static inline int nvr_guard_begin(struct nvr_guard*g,uint64_t now) {
 if(g->revoked||!g->path[0])return 0;
 g->reason=nvr_snapshot_read(g->path,&g->snapshot);if(g->reason)return 0;
 g->pinned=1;g->next_check=now+NVR_CHECK_MS;return 1;
}
static inline int nvr_guard_check(struct nvr_guard*g,uint64_t now,int force) {
 if(g->revoked||!g->pinned)return 0;
 if(!force&&now<g->next_check)return 1;
 g->next_check=now+NVR_CHECK_MS;
 struct nvr_snapshot fresh;unsigned reason=nvr_snapshot_read(g->path,&fresh);
 if(!reason&&!nvr_same_inode(&fresh.directory,&g->snapshot.directory))reason=NVR_DIRECTORY_CHANGED;
 if(!reason&&(!nvr_same_file(&fresh.marker,&g->snapshot.marker)||memcmp(&fresh.record,&g->snapshot.record,sizeof(fresh.record))))reason=NVR_READY_CHANGED;
 if(reason){g->reason=reason;g->revoked=1;g->pinned=0;return 0;}return 1;
}
/* Publisher/withdrawal share the same strict format. Publication belongs only
 * to this supervisor PID/start tick after independent REAL capability proof.
 * The supervisor holds its state lock; no caller may turn mock exec/capture
 * or file presence into a native SDK capability acceptance. */
static inline int nvr_publish(const char*path,const struct nvr_record*r) {
 char data[NVR_BYTES_MAX+1];int length=nvr_encode(r,data,sizeof(data));
 if(length<0||r->value[8]!=(uint64_t)getpid()||!nvr_processes(r))return -1;
 int dir=nvr_directory(path,NULL);if(dir<0)return -1;
 struct nvr_snapshot existing;int prior=nvr_read_at(dir,&existing);
 if(prior!=NVR_OK&&prior!=NVR_MISSING_READY){close(dir);return -1;}
 char name[64];int fd=-1;for(unsigned i=0;i<16;i++){int n=snprintf(name,sizeof(name),".native-ready-%ld-%u",(long)getpid(),i);
  if(n<=0||(size_t)n>=sizeof(name))break;
  fd=openat(dir,name,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);if(fd>=0)break;if(errno!=EEXIST)break;}
 if(fd<0){close(dir);return -1;}size_t used=0;int good=1;
 while(used<(size_t)length){ssize_t n=write(fd,data+used,(size_t)length-used);if(n<0&&errno==EINTR)continue;if(n<=0){good=0;break;}used+=(size_t)n;}
 if(good&&fsync(fd))good=0;
 if(close(fd))good=0;
 if(good&&renameat(dir,name,dir,NVR_READY_NAME))good=0;
 if(!good)(void)unlinkat(dir,name,0);
 close(dir);return good?0:-1;
}
static inline int nvr_withdraw(const char*path,const struct nvr_record*expected) {
 if(!nvr_record_valid(expected))return -1;
 int dir=nvr_directory(path,NULL);if(dir<0)return -1;
 struct nvr_snapshot current;int result=nvr_read_at(dir,&current);
 if(result==NVR_MISSING_READY){close(dir);return 0;}
 if(result||memcmp(&current.record,expected,sizeof(*expected))){close(dir);return -1;}
 int fd=openat(dir,NVR_READY_NAME,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);nvr_stat again;
 int same=fd>=0&&!NVR_FSTAT(fd,&again)&&nvr_regular(&again)&&nvr_same_file(&again,&current.marker);if(fd>=0)close(fd);
 int removed=same&&!unlinkat(dir,NVR_READY_NAME,0);close(dir);return removed?1:-1;
}
#endif
