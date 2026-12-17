/* PRIVATE read-only metadata/reference audit. Never unlinks, executes, kills,
 * unmounts or opens a retired-stage file for content. Input is a pinned plan's
 * exact stage + watchdog identity, supplied through stdin (not process argv).
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>
#ifndef RT_PROC
#define RT_PROC "/proc"
#endif
#if defined(__arm__) && __SIZEOF_POINTER__==4
#if defined(__USE_TIME_BITS64)
#error stock ABI requires time32
#endif
#define RT_STAT struct stat64
extern int __lxstat64(int,const char *,struct stat64 *);
extern int __fxstat64(int,int,struct stat64 *);
extern int __fxstatat64(int,int,const char *,struct stat64 *,int);
#define RT_LSTAT(p,s) __lxstat64(3,p,s)
#define RT_FSTAT(f,s) __fxstat64(3,f,s)
#define RT_STATAT(f,p,s) __fxstatat64(3,f,p,s,AT_SYMLINK_NOFOLLOW)
#else
#define RT_STAT struct stat
#define RT_LSTAT(p,s) lstat(p,s)
#define RT_FSTAT(f,s) fstat(f,s)
#define RT_STATAT(f,p,s) fstatat(f,p,s,AT_SYMLINK_NOFOLLOW)
#endif
#define STAGES 12
#define NODES 48
static const char *names[]={".","root","private","grok_account.sh","chatgpt_account.sh",
 "session.log","detach","rollback.sh","watchdog.sh","watchdog-log","watchdog-error","watchdog-result",
 "source-cleanup.sh","data-cleanup.sh","original-inodes","production-touched","official-restored",
 "source-restored","data-dir-inode","data-source-ready","data-scratch-removed","map-identities",
 "directories.squashfs","loop-owned"};
static const char *revoked[]={"active","source-active","restart-required","service-started","rollback.lock",
 "mount.pending","mount-id","mount-init","mount-lib","mount-sbin","mount-init.pending","mount-lib.pending",
 "mount-sbin.pending","map-identities.pending","loop.pending","loop-attached","directories.squashfs"};
struct node {unsigned name;RT_STAT st;};
struct stage {char path[40];uint64_t pid,birth,group;unsigned reason,count;struct node nodes[NODES];};
static struct stage stages[STAGES];static unsigned count;
static int numeric(const char *s,uint64_t *out){
 uint64_t n=0;unsigned digits=0;
 for(;*s;s++){if(*s<'0'||*s>'9'||++digits>20||n>(UINT64_MAX-(unsigned)(*s-'0'))/10)return -1;n=n*10+(unsigned)(*s-'0');}
 if(!digits)return -1;
 *out=n;return 0;
}
static int stage_path(const char *s){
 const char *prefix="/tmp/lx06-native-";size_t n=strlen(prefix);
 if(strlen(s)!=n+10||strncmp(s,prefix,n))return 0;
 for(unsigned i=0;i<10;i++)if(!((s[n+i]>='0'&&s[n+i]<='9')||(s[n+i]>='a'&&s[n+i]<='f')))return 0;
 return 1;
}
static void references(const char *data,size_t bytes){
 /* NUL is a separator in argv; normalize in a bounded local buffer upstream.
  * Matching conservatively accepts extra suffixes as a reason to skip. */
 (void)bytes;for(unsigned i=0;i<count;i++)if(strstr(data,stages[i].path))stages[i].reason=20;
}
static int scan_file(const char *path,size_t limit,int optional){
 int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
 if(fd<0)return optional&&(errno==ENOENT||errno==ESRCH)?0:-1;
 char b[4160];size_t used=0,total=0;ssize_t n;
 while((n=read(fd,b+used,4096))>0){
  total+=(size_t)n;if(total>limit){close(fd);return -1;}
  for(size_t i=used;i<used+(size_t)n;i++)if(!b[i])b[i]='\n';
  size_t available=used+(size_t)n;b[available]=0;references(b,available);
  used=available<39?available:39;memmove(b,b+available-used,used);
 }
 int error=errno;close(fd);return n<0&&!(optional&&(error==ENOENT||error==ESRCH))?-1:0;
}
static int scan_link(const char *path){
 char b[4097];ssize_t n=readlink(path,b,sizeof(b)-1);
 if(n<0)return errno==ENOENT||errno==ESRCH?0:-1;
 if((size_t)n>=sizeof(b)-1)return -1;
 b[n]=0;references(b,(size_t)n);return 0;
}
static int birth_for(uint64_t pid,uint64_t *birth){
 char path[256],b[1024];snprintf(path,sizeof(path),RT_PROC "/%llu/stat",(unsigned long long)pid);
 int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(fd<0)return errno==ENOENT?1:-1;
 ssize_t n=read(fd,b,sizeof(b)-1);close(fd);if(n<=0)return -1;b[n]=0;
 char *p=strrchr(b,')');if(!p||p[1]!=' ')return -1;p+=2;
 for(unsigned f=3;f<22;f++){p=strchr(p,' ');if(!p)return -1;while(*p==' ')p++;}
 char *end=strchr(p,' ');if(!end)end=strchr(p,'\n');if(end)*end=0;
 return numeric(p,birth)||!*birth?-1:0;
}
static int process_scan(void){
 if(scan_file(RT_PROC "/self/mountinfo",1048576,0))return -1;
 DIR *dir=opendir(RT_PROC);if(!dir)return -1;struct dirent *entry;unsigned processes=0;
 while((entry=readdir(dir))){
  uint64_t pid;if(numeric(entry->d_name,&pid)||!pid)continue;
  if(++processes>512){closedir(dir);return -1;}
  char p[512];
  for(unsigned i=0;i<2;i++){
   snprintf(p,sizeof(p),RT_PROC "/%s/%s",entry->d_name,i?"cwd":"exe");if(scan_link(p)){closedir(dir);return -1;}
  }
  snprintf(p,sizeof(p),RT_PROC "/%s/cmdline",entry->d_name);if(scan_file(p,4096,1)){closedir(dir);return -1;}
  snprintf(p,sizeof(p),RT_PROC "/%s/maps",entry->d_name);if(scan_file(p,1048576,1)){closedir(dir);return -1;}
  snprintf(p,sizeof(p),RT_PROC "/%s/fd",entry->d_name);DIR *fds=opendir(p);
  if(!fds){if(errno==ENOENT||errno==ESRCH)continue;closedir(dir);return -1;}
  struct dirent *fd;unsigned descriptors=0;
  while((fd=readdir(fds))){
   uint64_t number;if(numeric(fd->d_name,&number))continue;
   if(++descriptors>512){closedir(fds);closedir(dir);return -1;}
   char link[800];int used=snprintf(link,sizeof(link),"%s/%s",p,fd->d_name);
   if(used<0||(size_t)used>=sizeof(link)||scan_link(link)){closedir(fds);closedir(dir);return -1;}
  }
  closedir(fds);
 }
 closedir(dir);return 0;
}
static int named(const char *name){
 for(unsigned i=0;i<sizeof(names)/sizeof(names[0]);i++)if(!strcmp(name,names[i]))return(int)i;
 return -1;
}
static int is_revoked(const char *name){
 for(unsigned i=0;i<sizeof(revoked)/sizeof(revoked[0]);i++)if(!strcmp(name,revoked[i]))return 1;
 return 0;
}
static int directory_empty(int fd){
 DIR *d=fdopendir(fd);if(!d){close(fd);return 0;}struct dirent *e;int empty=1;
 while((e=readdir(d)))if(strcmp(e->d_name,".")&&strcmp(e->d_name,"..")){empty=0;break;}
 closedir(d);return empty;
}
static int metadata_ok(const RT_STAT *s,int directory){
 unsigned mode=(unsigned)(s->st_mode&07777);
 return s->st_uid==0&&s->st_gid==0&&!(s->st_mode&0022)&&
  (directory?(S_ISDIR(s->st_mode)&&(mode==0700||mode==0755)):
   (S_ISREG(s->st_mode)&&(mode==0600||mode==0644||mode==0700||mode==0755)&&
    s->st_nlink==1&&s->st_size>=0&&s->st_size<=524288));
}
static void inventory(struct stage *s){
 uint64_t birth=0;int status=birth_for(s->pid,&birth);
 if(status<0){s->reason=21;return;}if(!status&&birth==s->birth){s->reason=22;return;}
 if(s->reason)return;
 RT_STAT root;
 if(RT_LSTAT(s->path,&root)||!metadata_ok(&root,1)||(root.st_mode&07777)!=0700){s->reason=23;return;}
 int fd=open(s->path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(fd<0){s->reason=23;return;}
 RT_STAT actual;if(RT_FSTAT(fd,&actual)||actual.st_dev!=root.st_dev||actual.st_ino!=root.st_ino){close(fd);s->reason=23;return;}
 s->nodes[0]=(struct node){0,root};s->count=1;uint64_t bytes=0;
 DIR *dir=fdopendir(dup(fd));if(!dir){close(fd);s->reason=23;return;}struct dirent *entry;
 while((entry=readdir(dir))){
  if(!strcmp(entry->d_name,".")||!strcmp(entry->d_name,".."))continue;
  if(is_revoked(entry->d_name)){s->reason=24;break;}
  int name=named(entry->d_name);if(name<0||s->count>=NODES){s->reason=25;break;}
  RT_STAT st;int isdir=name==1||name==2;
  if(RT_STATAT(fd,entry->d_name,&st)||!metadata_ok(&st,isdir)||st.st_dev!=root.st_dev){s->reason=26;break;}
  if(isdir){
   int child=openat(fd,entry->d_name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
   if(child<0||!directory_empty(child)){s->reason=27;break;}
  }else{bytes+=(uint64_t)st.st_size;if(bytes>2097152){s->reason=28;break;}}
  s->nodes[s->count++]=(struct node){(unsigned)name,st};
 }
 closedir(dir);close(fd);
}
int main(int argc,char **argv){
 if(argc!=2||strcmp(argv[1],"--inspect")||getuid()!=0)return 2;
 RT_STAT temporary;
 if(RT_LSTAT("/tmp",&temporary)||!S_ISDIR(temporary.st_mode)||temporary.st_uid||temporary.st_gid)return 4;
 char line[256];
 while(fgets(line,sizeof(line),stdin)){
  if(count>=STAGES||!strchr(line,'\n'))return 3;
  char *path=strtok(line," \n"),*pid=strtok(NULL," \n"),*birth=strtok(NULL," \n"),*group=strtok(NULL," \n");
  if(!path||!pid||!birth||!group||strtok(NULL," \n")||!stage_path(path))return 3;
  struct stage *s=&stages[count];strcpy(s->path,path);
  if(numeric(pid,&s->pid)||numeric(birth,&s->birth)||numeric(group,&s->group)||s->pid<=1||s->birth<=1||s->group<=1)return 3;
  for(unsigned i=0;i<count;i++)if(!strcmp(s->path,stages[i].path))return 3;
  count++;
 }
 if(!count||ferror(stdin))return 3;
 if(process_scan()){puts("error 29");return 4;}
 for(unsigned i=0;i<count;i++)inventory(&stages[i]);
 puts("retired-metadata-v1");
 for(unsigned i=0;i<count;i++){
  struct stage *s=&stages[i];printf("stage %u %s %u\n",i,s->path,s->reason);
  if(s->reason)continue;
  /* Sort by the fixed allowlist index, independent of readdir order. */
  for(unsigned name=0;name<sizeof(names)/sizeof(names[0]);name++)for(unsigned j=0;j<s->count;j++)if(s->nodes[j].name==name){
   RT_STAT *st=&s->nodes[j].st;
   printf("node %u %s %c %llu %llu %o %llu %u %u %llu\n",i,names[name],name<=2?'d':'f',
    (unsigned long long)st->st_dev,(unsigned long long)st->st_ino,(unsigned)(st->st_mode&07777),
    (unsigned long long)st->st_nlink,(unsigned)st->st_uid,(unsigned)st->st_gid,(unsigned long long)st->st_size);
  }
 }
 return ferror(stdout)?5:0;
}
