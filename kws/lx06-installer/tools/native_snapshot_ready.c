/* Read-only, one-process snapshot-listener readiness attestation. No socket
 * connection, snapshot request/content, credential file, fork, shell or SDK.
 * This is an observed readiness window, not an atomic future guarantee. */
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
#include <sys/resource.h>
#include <sys/statfs.h>
#include <time.h>
#include <unistd.h>

#define FIXED_COMM "mico_aivs_lab"
#define FIXED_SOCKET "/tmp/lx06-native-sdk-snapshot.sock"
#define PROC_MAGIC 0x9fa0
#define SCAN_LIMIT 4096u
#define UNIX_LIMIT 8192u
enum reason { OK,MICO_MISSING,MICO_MULTIPLE,PROC_READ,IDENTITY_INVALID,EXPECTED_MISMATCH,
 SOCKET_MISSING,SOCKET_INVALID,UNIX_FORMAT,LISTENER_MISSING,LISTENER_MULTIPLE,
 LISTENER_INVALID,FD_READ,FD_NOT_HELD,IDENTITY_CHANGED,SOCKET_CHANGED,LISTENER_CHANGED,LIMIT,NOT_ROOT };
struct identity {uint64_t pid,birth;};
static struct {uint64_t pid,birth,inode,mico_count,fd_matches,start,end;unsigned ready,reason,errors,phase;} result;
static char buffer[4096],line[512],chunk[2048];
static uint64_t milliseconds(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;return (uint64_t)t.tv_sec*1000u+(unsigned long)t.tv_nsec/1000000u;}
static int parse(const char *s,size_t n,unsigned base,uint64_t *out){
 if(!n)return -1;
 uint64_t value=0;
 for(size_t i=0;i<n;i++){unsigned char c=(unsigned char)s[i];unsigned v=c>='0'&&c<='9'?(unsigned)(c-'0'):c>='a'&&c<='f'?(unsigned)(c-'a'+10):c>='A'&&c<='F'?(unsigned)(c-'A'+10):base;
  if(v>=base||value>(UINT64_MAX-v)/base)return -1;
  value=value*base+v;}
 *out=value;return 0;
}
static int fail(unsigned reason){result.reason=reason;result.errors++;return 2;}
static int read_file(int dir,const char *name){
 int fd=openat(dir,name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return -1;size_t used=0;int rc=0;
 for(;;){ssize_t n=read(fd,buffer+used,sizeof buffer-1-used);if(n<0&&errno==EINTR)continue;if(n<0){rc=-1;break;}if(!n)break;used+=(size_t)n;if(used==sizeof buffer-1){rc=-1;break;}}
 close(fd);if(!rc)buffer[used]=0;return rc;
}
static int comm(int dir){
 if(read_file(dir,"comm"))return -1;
 return !strcmp(buffer,FIXED_COMM "\n")?1:0;
}
static int identity(int dir,uint64_t pid,struct identity *out){
 if(read_file(dir,"stat"))return -1;
 char *first=strchr(buffer,'('),*last=strrchr(buffer,')');uint64_t found;
 if(!first||first==buffer||first[-1]!=' '||!last||last<=first||last[1]!=' '||
    parse(buffer,(size_t)(first-buffer-1),10,&found)||found!=pid||
    (size_t)(last-first-1)!=sizeof(FIXED_COMM)-1||memcmp(first+1,FIXED_COMM,sizeof(FIXED_COMM)-1))return -1;
 char *at=last+2;if(!*at||*at=='Z'||*at=='X'||at[1]!=' ')return -1;
 for(unsigned field=3;field<=22;field++){
  char *end=strchr(at,' ');if(field<22&&!end)return -1;
  if(field==22){if(parse(at,end?(size_t)(end-at):strcspn(at,"\r\n"),10,&out->birth))return -1;break;}at=end+1;
 }
 out->pid=pid;return 0;
}
static int root_identity(int dir){
 dc_io_stat owner;if(dc_io_fstat(dir,&owner)||owner.st_uid||read_file(dir,"status"))return -1;
 char *at=buffer;
 while(at&&*at){char *next=strchr(at,'\n');if(next)*next++=0;
  if(!strncmp(at,"Uid:",4)){
   at+=4;for(unsigned i=0;i<4;i++){while(*at==' '||*at=='\t')at++;char *end=at;while(*end>='0'&&*end<='9')end++;uint64_t uid;if(parse(at,(size_t)(end-at),10,&uid)||uid)return -1;at=end;}
   while(*at==' '||*at=='\t')at++;
   return *at?-1:0;
  }at=next;
 }return -1;
}
static int unique_mico(int proc,struct identity *found,uint64_t *count){
 int fd=openat(proc,".",O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(fd<0)return -1;DIR *stream=fdopendir(fd);if(!stream){close(fd);return -1;}
 struct dirent64 *entry;unsigned scanned=0;int rc=0;*count=0;
 for(;;){errno=0;entry=readdir64(stream);if(!entry){if(errno)rc=-1;break;}
  uint64_t pid;if(parse(entry->d_name,strlen(entry->d_name),10,&pid)||pid<=1||pid>INT_MAX)continue;
  if(++scanned>SCAN_LIMIT){rc=-2;break;}
  int dir=openat(proc,entry->d_name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(dir<0){rc=-1;break;}
  int match=comm(dir);if(match<0){close(dir);rc=-1;break;}
  if(match){(*count)++;if(identity(dir,pid,found)||root_identity(dir)){close(dir);rc=-1;break;}}
  close(dir);
 }
 closedir(stream);return rc;
}
/* Parse fields without sscanf/strto*l redirects; never print source text. */
static int unix_line(uint64_t *matches,uint64_t *inode,int *valid){
 const char *at=line;uint64_t values[7];
 for(unsigned field=0;field<7;field++){
  while(*at==' '||*at=='\t')at++;
  const char *end=at;while(*end&&*end!=' '&&*end!='\t')end++;
  size_t n=(size_t)(end-at);if(field==0){if(!n||at[n-1]!=':')return -1;n--;}
  if(parse(at,n,field==6?10:16,&values[field]))return -1;
  at=end;
 }
 while(*at==' '||*at=='\t')at++;
 if(!strcmp(at,FIXED_SOCKET)){
  (*matches)++;*inode=values[6];
  *valid=values[2]==0&&(values[3]&0x10000u)&&values[4]==5&&values[5]==1&&values[6]>0;
 }
 return 0;
}
static int listener(int proc,uint64_t *inode){
 int fd=openat(proc,"net/unix",O_RDONLY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return -1;
 size_t used=0;uint64_t matches=0;unsigned lines=0;int valid=0,rc=0;
 for(;;){ssize_t n=read(fd,chunk,sizeof chunk);if(n<0&&errno==EINTR)continue;if(n<0){rc=-1;break;}if(!n)break;
  for(ssize_t i=0;i<n;i++){
   if(chunk[i]=='\n'){
    line[used]=0;if(++lines>UNIX_LIMIT){rc=-4;break;}
    if(lines==1){if(strcmp(line,"Num       RefCount Protocol Flags    Type St Inode Path")){rc=-1;break;}}
    else if(unix_line(&matches,inode,&valid)){rc=-1;break;}
    used=0;
   }else {if(used==sizeof line-1){rc=-1;break;}line[used++]=chunk[i];}
  }if(rc)break;
 }
 close(fd);if(rc)return rc;if(used||!lines)return -1;if(!matches)return 1;if(matches>1)return -2;return valid?0:-3;
}
static int fd_held(int dir,uint64_t inode,uint64_t *matches){
 int fd=openat(dir,"fd",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return -1;DIR *stream=fdopendir(fd);if(!stream){close(fd);return -1;}
 struct dirent64 *entry;unsigned scanned=0;int rc=0;*matches=0;char target[128];
 for(;;){errno=0;entry=readdir64(stream);if(!entry){if(errno)rc=-1;break;}
  uint64_t number;if(parse(entry->d_name,strlen(entry->d_name),10,&number)||number>INT_MAX)continue;
  if(++scanned>SCAN_LIMIT){rc=-2;break;}
  ssize_t n=readlinkat(fd,entry->d_name,target,sizeof target-1);if(n<0||(size_t)n==sizeof target-1){rc=-1;break;}target[n]=0;
  if(n>9&&!strncmp(target,"socket:[",8)&&target[n-1]==']'){
   uint64_t held;if(parse(target+8,(size_t)n-9,10,&held)){rc=-1;break;}if(held==inode)(*matches)++;
  }
 }
 closedir(stream);return rc;
}
static int socket_same(const dc_io_stat *a,const dc_io_stat *b){return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_uid==b->st_uid&&a->st_mode==b->st_mode&&a->st_nlink==b->st_nlink&&a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;}
static void emit(void){
 result.end=milliseconds();printf("{\"schema\":1,\"ready\":%s,\"reason\":%u,\"errors\":%u,\"phase\":%u,\"mico_count\":%llu,\"pid\":%llu,\"birth\":%llu,\"listener_inode\":%llu,\"fd_matches\":%llu,\"duration_ms\":%llu}\n",
 result.ready?"true":"false",result.reason,result.errors,result.phase,(unsigned long long)result.mico_count,(unsigned long long)result.pid,(unsigned long long)result.birth,(unsigned long long)result.inode,(unsigned long long)result.fd_matches,(unsigned long long)(result.end>=result.start?result.end-result.start:0));
}
int main(int argc,char **argv){
 const char *proc_path="/proc",*socket_path=FIXED_SOCKET;uint64_t expected_pid=0,expected_birth=0;int have_pid=0,have_birth=0;
 for(int i=1;i<argc;i++){
  if(!strcmp(argv[i],"--expect-pid")&&i+1<argc&&!have_pid){const char *s=argv[++i];if(parse(s,strlen(s),10,&expected_pid)||expected_pid<=1||expected_pid>INT_MAX)return 64;have_pid=1;}
  else if(!strcmp(argv[i],"--expect-birth")&&i+1<argc&&!have_birth){const char *s=argv[++i];if(parse(s,strlen(s),10,&expected_birth))return 64;have_birth=1;}
#ifdef LX06_SNAPSHOT_READY_FIXTURE
  else if(!strcmp(argv[i],"--proc-root")&&i+1<argc){proc_path=argv[++i];if(*proc_path!='/')return 64;}
  else if(!strcmp(argv[i],"--socket-file")&&i+1<argc){socket_path=argv[++i];if(*socket_path!='/')return 64;}
#endif
  else return 64;
 }
 if(have_pid!=have_birth)return 64;
 result.start=milliseconds();struct rlimit zero={0,0};int rc=2,proc=-1,dir=-1;struct identity first={0},again={0};dc_io_stat before,after;
 if(geteuid()||setrlimit(RLIMIT_CORE,&zero)){rc=fail(NOT_ROOT);goto done;}
 proc=open(proc_path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(proc<0){rc=fail(PROC_READ);goto done;}
#ifndef LX06_SNAPSHOT_READY_FIXTURE
 struct statfs fs;if(fstatfs(proc,&fs)||fs.f_type!=PROC_MAGIC){rc=fail(PROC_READ);goto done;}
#endif
 result.phase=1;int scan=unique_mico(proc,&first,&result.mico_count);
 if(scan){rc=fail(scan==-2?LIMIT:PROC_READ);goto done;}if(!result.mico_count){result.reason=MICO_MISSING;rc=1;goto done;}if(result.mico_count!=1){rc=fail(MICO_MULTIPLE);goto done;}
 result.pid=first.pid;result.birth=first.birth;
 if(have_pid&&(expected_pid!=first.pid||expected_birth!=first.birth)){rc=fail(EXPECTED_MISMATCH);goto done;}
 char pid[24];snprintf(pid,sizeof pid,"%llu",(unsigned long long)first.pid);dir=openat(proc,pid,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
 if(dir<0||identity(dir,first.pid,&again)||again.birth!=first.birth||comm(dir)!=1||root_identity(dir)){rc=fail(IDENTITY_INVALID);goto done;}
 result.phase=2;if(dc_io_fstatat(AT_FDCWD,socket_path,&before,AT_SYMLINK_NOFOLLOW)){
  if(errno==ENOENT){result.reason=SOCKET_MISSING;rc=1;}else rc=fail(SOCKET_INVALID);goto done;
 }
 if(!S_ISSOCK(before.st_mode)||before.st_uid||before.st_nlink!=1||(before.st_mode&0077)){rc=fail(SOCKET_INVALID);goto done;}
 result.phase=3;int found=listener(proc,&result.inode);
 if(found){if(found==1){result.reason=LISTENER_MISSING;rc=1;}else rc=fail(found==-2?LISTENER_MULTIPLE:found==-3?LISTENER_INVALID:found==-4?LIMIT:UNIX_FORMAT);goto done;}
 result.phase=4;int held=fd_held(dir,result.inode,&result.fd_matches);
 if(held){rc=fail(held==-2?LIMIT:FD_READ);goto done;}if(!result.fd_matches){result.reason=FD_NOT_HELD;rc=1;goto done;}
 result.phase=5;
 if(identity(dir,first.pid,&again)||again.birth!=first.birth||comm(dir)!=1||root_identity(dir)){rc=fail(IDENTITY_CHANGED);goto done;}
 if(dc_io_fstatat(AT_FDCWD,socket_path,&after,AT_SYMLINK_NOFOLLOW)||!socket_same(&before,&after)){rc=fail(SOCKET_CHANGED);goto done;}
 uint64_t inode=0;if(listener(proc,&inode)||inode!=result.inode){rc=fail(LISTENER_CHANGED);goto done;}
 held=fd_held(dir,result.inode,&result.fd_matches);if(held||!result.fd_matches){rc=fail(held==-2?LIMIT:held?FD_READ:FD_NOT_HELD);goto done;}
 uint64_t count=0;if(unique_mico(proc,&again,&count)||count!=1||again.pid!=first.pid||again.birth!=first.birth){rc=fail(IDENTITY_CHANGED);goto done;}
 result.phase=6;result.ready=1;rc=0;
done:
 if(dir>=0)close(dir);
 if(proc>=0)close(proc);
 emit();return rc;
}
