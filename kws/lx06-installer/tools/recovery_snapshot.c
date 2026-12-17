/* Experimental read-only recovery metadata sampler. It does not perform a
 * recovery action, query a service, open a socket or read log contents. The
 * existing recovery state machine and session-run busy guard remain separate.
 * One bounded proc scan replaces no production command until device acceptance.
 */
#define _GNU_SOURCE
#define _LARGEFILE64_SOURCE
#include "../runtime/dialogue-core/io/compat.h"
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/statfs.h>
#include <time.h>
#include <unistd.h>

#define PROC_MAGIC 0x9fa0
#define PROCESS_LIMIT 4096u
#define FD_LIMIT 4096u
enum status { RS_OK, RS_MISSING, RS_DENIED, RS_IO, RS_FORMAT, RS_LIMIT,
 RS_RACE, RS_MULTIPLE, RS_NOT_CHECKED };
enum slot { PNS, MICO, MEDIA, VOIP, SLOT_COUNT };
struct identity { uint64_t pid, birth; unsigned slot, zombie; };
struct process { uint64_t count, pid, birth, pcm_count; unsigned status, pcm_status; };
struct log_metadata { int64_t sec; uint64_t nsec; unsigned status, present; };
static const char *const names[SLOT_COUNT]={"mipns-xiaomi","mico_aivs_lab","mediaplayer","voip_service"};
static const char *const labels[SLOT_COUNT]={"pns","mico","mediaplayer","voip"};
static struct { uint64_t start,end,realtime,uptime,examined; unsigned errors,races,proc_status,uptime_status;
 struct process processes[SLOT_COUNT]; struct log_metadata logs[2]; } result;
static char bytes[4096];

static unsigned error_status(int error){return error==ENOENT||error==ESRCH?RS_MISSING:
 error==EACCES||error==EPERM?RS_DENIED:RS_IO;}
static void note(unsigned status){if(status==RS_RACE)result.races++;
 else if(status!=RS_OK&&status!=RS_MISSING&&status!=RS_MULTIPLE&&status!=RS_NOT_CHECKED)result.errors++;}
static int number(const char *at,size_t size,uint64_t *out){
 uint64_t n=0;if(!size)return -1;
 for(size_t i=0;i<size;i++){unsigned c=(unsigned char)at[i];if(c<'0'||c>'9'||n>(UINT64_MAX-(c-'0'))/10u)return -1;n=n*10u+c-'0';}
 *out=n;return 0;
}
static uint64_t milliseconds(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec<0){result.errors++;return 0;}
 return (uint64_t)t.tv_sec*1000u+(uint64_t)t.tv_nsec/1000000u;}
static unsigned read_small(int dir,const char *name){
 int fd=openat(dir,name,O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return error_status(errno);
 size_t used=0;unsigned status=RS_OK;
 for(;;){ssize_t n=read(fd,bytes+used,sizeof bytes-1-used);if(n<0&&errno==EINTR)continue;
  if(n<0){status=error_status(errno);break;}if(!n)break;used+=(size_t)n;
  if(used==sizeof bytes-1){status=RS_LIMIT;break;}}
 close(fd);bytes[used]=0;return status;
}
/* stat field 22 is parsed without strto*l / newer libc integer redirects. */
static unsigned identity_read(int dir,uint64_t pid,struct identity *out){
 unsigned status=read_small(dir,"stat");if(status)return status;
 char *first=strchr(bytes,'('),*last=strrchr(bytes,')');uint64_t found;
 if(!first||first==bytes||first[-1]!=' '||!last||last<=first||last[1]!=' '||
    number(bytes,(size_t)(first-bytes-1),&found)||found!=pid)return RS_FORMAT;
 out->slot=SLOT_COUNT;
 for(unsigned i=0;i<SLOT_COUNT;i++)if(strlen(names[i])==(size_t)(last-first-1)&&!memcmp(first+1,names[i],(size_t)(last-first-1)))out->slot=i;
 char *at=last+2;if(!at[0]||at[1]!=' ')return RS_FORMAT;
 out->zombie=at[0]=='Z'||at[0]=='X';
 for(unsigned field=3;field<=22;field++){
  char *end=strchr(at,' ');if(field<22&&!end)return RS_FORMAT;
  if(field==22){if(number(at,end?(size_t)(end-at):strcspn(at,"\r\n"),&out->birth)||(!out->birth&&out->slot<SLOT_COUNT))return RS_FORMAT;break;}at=end+1;
 }
 out->pid=pid;return RS_OK;
}
static int pcm_name(const char *target){
 const char prefix[]="/dev/snd/pcmC";if(strncmp(target,prefix,sizeof prefix-1))return 0;
 const char *at=target+sizeof prefix-1,*start=at;while(*at>='0'&&*at<='9')at++;
 if(at==start||*at++!='D')return 0;
 start=at;while(*at>='0'&&*at<='9')at++;
 return at!=start&&at[0]=='p'&&!at[1];
}
static unsigned pcm_read(int dir,uint64_t *matches){
 int fd=openat(dir,"fd",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return errno==ENOENT||errno==ESRCH?RS_RACE:error_status(errno);
 DIR *stream=fdopendir(fd);if(!stream){unsigned s=error_status(errno);close(fd);return s;}
 unsigned scanned=0,status=RS_OK;struct dirent64 *entry;char target[256];*matches=0;
 for(;;){errno=0;entry=readdir64(stream);if(!entry){if(errno)status=error_status(errno);break;}
  uint64_t n;if(number(entry->d_name,strlen(entry->d_name),&n)||n>INT_MAX)continue;
  if(++scanned>FD_LIMIT){status=RS_LIMIT;break;}
  ssize_t size=readlinkat(fd,entry->d_name,target,sizeof target-1);
  if(size<0){status=errno==ENOENT||errno==ESRCH?RS_RACE:error_status(errno);break;}
  if((size_t)size==sizeof target-1){status=RS_LIMIT;break;}target[size]=0;
  if(pcm_name(target))(*matches)++;
 }
 closedir(stream);return status;
}
static unsigned process_scan(int proc){
 int scan=openat(proc,".",O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(scan<0)return error_status(errno);
 DIR *stream=fdopendir(scan);if(!stream){unsigned s=error_status(errno);close(scan);return s;}
 unsigned status=RS_OK;struct dirent64 *entry;
 for(;;){errno=0;entry=readdir64(stream);if(!entry){if(errno)status=error_status(errno);break;}
  uint64_t pid;if(number(entry->d_name,strlen(entry->d_name),&pid)||pid<2||pid>INT_MAX)continue;
  if(++result.examined>PROCESS_LIMIT){status=RS_LIMIT;break;}
  int dir=openat(proc,entry->d_name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
  if(dir<0){status=errno==ENOENT?RS_RACE:error_status(errno);break;}
  struct identity first={0},again={0};unsigned current=identity_read(dir,pid,&first);
  if(current){close(dir);status=current==RS_MISSING?RS_RACE:current;break;}
  if(first.slot<SLOT_COUNT){
   struct process *p=&result.processes[first.slot];uint64_t pcm=0;unsigned pcm_status=RS_NOT_CHECKED;
   if(first.slot==PNS||first.slot==MEDIA)pcm_status=pcm_read(dir,&pcm);
   current=identity_read(dir,pid,&again);
   if(current||again.birth!=first.birth||again.slot!=first.slot||again.zombie!=first.zombie){close(dir);status=RS_RACE;break;}
   p->count++;
   if(p->count==1){p->pid=pid;p->birth=first.birth;p->status=first.zombie?RS_RACE:RS_OK;p->pcm_status=pcm_status;p->pcm_count=pcm;note(p->status);note(pcm_status);}
   else {p->pid=0;p->birth=0;p->pcm_count=0;p->status=RS_MULTIPLE;p->pcm_status=RS_NOT_CHECKED;}
  }
  close(dir);
 }
 closedir(stream);return status;
}
static unsigned uptime_read(int proc){
 unsigned status=read_small(proc,"uptime");if(status)return status;
 const char *at=bytes,*dot=strchr(at,'.');uint64_t seconds,ms=0;if(!dot||number(at,(size_t)(dot-at),&seconds)||seconds>UINT64_MAX/1000u)return RS_FORMAT;
 at=dot+1;unsigned decimals=0;while(*at>='0'&&*at<='9'){if(decimals<3)ms=ms*10u+(unsigned)(*at-'0');decimals++;at++;}
 if(!decimals||(*at!=' '&&*at!='\t'))return RS_FORMAT;
 while(decimals<3){ms*=10u;decimals++;}
 if(seconds==UINT64_MAX/1000u&&ms>UINT64_MAX%1000u)return RS_FORMAT;
 result.uptime=seconds*1000u+ms;return RS_OK;
}
static void logs_read(const char *path){
 int dir=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
 if(dir<0){unsigned status=error_status(errno);for(unsigned i=0;i<2;i++){result.logs[i].status=status;note(status);}return;}
 dc_io_stat directory,again_directory;
 if(dc_io_fstat(dir,&directory)){for(unsigned i=0;i<2;i++){result.logs[i].status=RS_IO;note(RS_IO);}close(dir);return;}
 const char *const files[]={"instruction.log","event.log"};
 for(unsigned i=0;i<2;i++){
  struct log_metadata *log=&result.logs[i];dc_io_stat st,again;
  /* Metadata only: never open/read the log body, and never follow a symlink. */
  if(dc_io_fstatat(dir,files[i],&st,AT_SYMLINK_NOFOLLOW)){log->status=error_status(errno);note(log->status);continue;}
  if(!S_ISREG(st.st_mode)||st.st_mtim.tv_nsec<0||st.st_mtim.tv_nsec>=1000000000L){log->status=RS_FORMAT;note(log->status);continue;}
  if(dc_io_fstatat(dir,files[i],&again,AT_SYMLINK_NOFOLLOW)||st.st_dev!=again.st_dev||st.st_ino!=again.st_ino||
     st.st_mode!=again.st_mode||st.st_mtim.tv_sec!=again.st_mtim.tv_sec||st.st_mtim.tv_nsec!=again.st_mtim.tv_nsec){log->status=RS_RACE;note(log->status);continue;}
  log->status=RS_OK;log->present=1;log->sec=(int64_t)st.st_mtim.tv_sec;log->nsec=(uint64_t)st.st_mtim.tv_nsec;
 }
 if(dc_io_fstatat(AT_FDCWD,path,&again_directory,AT_SYMLINK_NOFOLLOW)||
    directory.st_dev!=again_directory.st_dev||directory.st_ino!=again_directory.st_ino||directory.st_mode!=again_directory.st_mode){
  for(unsigned i=0;i<2;i++){result.logs[i].status=RS_RACE;result.logs[i].present=0;result.logs[i].sec=0;result.logs[i].nsec=0;note(RS_RACE);}
 }
 close(dir);
}
static void emit(void){
 result.end=milliseconds();printf("{\"schema\":1,\"complete\":%s,\"start_monotonic_ms\":%llu,\"end_monotonic_ms\":%llu,\"realtime_sec\":%llu,\"uptime_ms\":%llu,\"proc_status\":%u,\"uptime_status\":%u,\"errors\":%u,\"races\":%u,\"examined\":%llu,\"processes\":{",
 (!result.errors&&!result.races)?"true":"false",(unsigned long long)result.start,(unsigned long long)result.end,(unsigned long long)result.realtime,(unsigned long long)result.uptime,result.proc_status,result.uptime_status,result.errors,result.races,(unsigned long long)result.examined);
 for(unsigned i=0;i<SLOT_COUNT;i++){struct process *p=&result.processes[i];printf("%s\"%s\":{\"status\":%u,\"count\":%llu,\"pid\":%llu,\"birth\":%llu,\"pcm_status\":%u,\"pcm_count\":%llu}",i?",":"",labels[i],p->status,(unsigned long long)p->count,(unsigned long long)p->pid,(unsigned long long)p->birth,p->pcm_status,(unsigned long long)p->pcm_count);}
 printf("},\"logs\":{");for(unsigned i=0;i<2;i++){struct log_metadata *l=&result.logs[i];printf("%s\"%s\":{\"status\":%u,\"present\":%s,\"mtime_sec\":%lld,\"mtime_nsec\":%llu}",i?",":"",i?"event":"instruction",l->status,l->present?"true":"false",(long long)l->sec,(unsigned long long)l->nsec);}puts("}}");
}
int main(int argc,char **argv){
 const char *proc_path="/proc",*log_path="/tmp/mico_aivs_lab";
#ifdef LX06_RECOVERY_SNAPSHOT_FIXTURE
 if(argc!=5||strcmp(argv[1],"--proc-root")||strcmp(argv[3],"--log-root")||argv[2][0]!='/'||argv[4][0]!='/')return 64;
 proc_path=argv[2];log_path=argv[4];
#else
 (void)argv;if(argc!=1)return 64;
#endif
 result.start=milliseconds();struct timespec realtime;
 if(clock_gettime(CLOCK_REALTIME,&realtime)||realtime.tv_sec<0)result.errors++;else result.realtime=(uint64_t)realtime.tv_sec;
 for(unsigned i=0;i<SLOT_COUNT;i++){result.processes[i].status=RS_MISSING;result.processes[i].pcm_status=RS_NOT_CHECKED;}
 int proc=open(proc_path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);unsigned status=RS_OK;
 if(proc<0)status=error_status(errno);
#ifndef LX06_RECOVERY_SNAPSHOT_FIXTURE
 if(proc>=0){struct statfs fs;if(fstatfs(proc,&fs)||fs.f_type!=PROC_MAGIC)status=RS_FORMAT;}
#endif
 result.uptime_status=RS_NOT_CHECKED;
 if(!status){result.uptime_status=uptime_read(proc);if(result.uptime_status==RS_MISSING)result.errors++;else note(result.uptime_status);status=process_scan(proc);}
 result.proc_status=status;
 if(status){if(status==RS_MISSING)result.errors++;else note(status);for(unsigned i=0;i<SLOT_COUNT;i++)result.processes[i].status=status;}
 if(proc>=0)close(proc);
 logs_read(log_path);emit();return result.errors||result.races?2:0;
}
