/* Single-process, read-only LX06 resource snapshot. No child process, shell,
 * argv/environment dump, arbitrary comm/path output, authentication or audio.
 * Stage-ref refusal is an observation, not an atomic filesystem-delete permit. */
#define _GNU_SOURCE
#define _LARGEFILE64_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define PROCESS_LIMIT 2048u
#define KNOWN_LIMIT 32u
#define GROUPS 6u
enum {MICO,PNS,NANO,CORE,ADAPTER,OTHER};
enum {OP_ROOT,OP_SCAN,OP_DIRECTORY,OP_STAT,OP_STATUS,OP_MAPS,OP_EXE,OP_IDENTITY,OP_MEMORY,OP_LIMIT,OPERATIONS};
enum {WHY_MISSING,WHY_VANISHED,WHY_DENIED,WHY_FORMAT,WHY_OVERFLOW,WHY_IO,WHY_ZERO_BIRTH,WHY_IDENTITY_CHANGED,WHY_OTHER,REASONS};
typedef struct {uint64_t pid,birth,threads,rss,maps,state;} process;
typedef struct {uint64_t count,threads,rss,maps;unsigned used;process known[KNOWN_LIMIT];} group;
static const char *const group_names[]={"mico","pns","nano","core","adapter","other"};
static const char *const memory_names[]={"MemTotal","MemAvailable","MemFree","Cached","Buffers","SReclaimable","Slab","KernelStack","PageTables","Shmem"};
static const char *const operation_names[]={"root","scan","directory","stat","status","maps","exe","identity","memory","limit"};
static const char *const reason_names[]={"missing","vanished","denied","format","overflow","io","zero_birth","identity_changed","other"};
static struct {group groups[GROUPS];uint64_t memory[10],seen,errors,races,examined,exec_refs,map_refs,map_regions,start,end,failures[OPERATIONS][REASONS];} report;
static char file_buffer[16384],map_line[1024],map_chunk[4096],exe_path[4096];

static uint64_t millis(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;return (uint64_t)t.tv_sec*1000u+(unsigned long)t.tv_nsec/1000000u;}
/* Decimal parser has no libc-version redirects and rejects overflow rather
 * than leaking source text in a parse diagnostic. */
static int decimal(const char *text,size_t size,uint64_t *out){
 if(!size)return -1;
 uint64_t value=0;
 for(size_t i=0;i<size;i++){unsigned char c=(unsigned char)text[i];if(c<'0'||c>'9'||value>(UINT64_MAX-(c-'0'))/10u)return -1;value=value*10u+(c-'0');}
 *out=value;return 0;
}
static int numeric(const char *at,uint64_t *value){
 while(*at==' '||*at=='\t')at++;
 const char *end=at;while(*end>='0'&&*end<='9')end++;
 if(decimal(at,(size_t)(end-at),value))return -1;
 while(*end==' '||*end=='\t')end++;
 return !*end||!strcmp(end,"kB")?0:-1;
}
static int read_file(int directory,const char *name){
 int fd=openat(directory,name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(fd<0)return -1;
 size_t used=0;int result=0;
 for(;;){ssize_t got=read(fd,file_buffer+used,sizeof(file_buffer)-1-used);if(got<0&&errno==EINTR)continue;if(got<0){result=-1;break;}if(!got)break;used+=(size_t)got;if(used==sizeof(file_buffer)-1){errno=EOVERFLOW;result=-1;break;}}
 int saved=errno;close(fd);errno=saved;if(!result)file_buffer[used]=0;return result;
}
static int state_code(char state){switch(state){case 'S':return 1;case 'Z':return 2;case 'T':case 't':return 3;case 'R':return 4;case 'D':return 5;default:return 0;}}
static int stat_identity(int directory,uint64_t expected,process *out){
 if(read_file(directory,"stat"))return -1;
 char *open=strchr(file_buffer,'('),*close=strrchr(file_buffer,')');uint64_t pid;
 if(!open||open==file_buffer||!close||close<=open||open[-1]!=' '||decimal(file_buffer,(size_t)(open-file_buffer-1),&pid)||pid!=expected||close[1]!=' '){errno=EPROTO;return -1;}
 char *at=close+2;out->state=(uint64_t)state_code(*at);
 for(unsigned field=3;field<=22;field++){
  char *end=strchr(at,' ');if(field<22&&!end){errno=EPROTO;return -1;}
  /* /proc stat starttime is an unsigned tick count and may legally be zero,
   * including an early kernel thread. This read-only snapshot still completes
   * all resource/reference reads and compares the second exact birth value.
   * It does not provide a kill/lease identity contract. */
  if(field==22){size_t n=end?(size_t)(end-at):strcspn(at,"\r\n");if(decimal(at,n,&out->birth)){errno=EPROTO;return -1;}break;}
  at=end+1;
 }
 out->pid=pid;return 0;
}
static unsigned classify(const char *name){
 if(!strcmp(name,"mico_aivs_lab"))return MICO;
 if(!strcmp(name,"mipns-xiaomi"))return PNS;
 if(!strcmp(name,"nano")||!strcmp(name,"nano_httpd"))return NANO;
 if(!strcmp(name,"lx06-dialogued"))return CORE;
 /* Linux TASK_COMM_LEN is16 including NUL; a normal adapter name truncates. */
 if(!strcmp(name,"lx06-transport-"))return ADAPTER;
 return OTHER;
}
static int status_metrics(int directory,process *out,unsigned *category){
 if(read_file(directory,"status"))return -1;
 unsigned seen=0;*category=OTHER;
 for(char *at=file_buffer;at&&*at;){char *next=strchr(at,'\n');if(next)*next++=0;
  if(!strncmp(at,"Name:",5)){char *name=at+5;while(*name=='\t'||*name==' ')name++;*category=classify(name);seen|=1;}
  else if(!strncmp(at,"Threads:",8)){if(numeric(at+8,&out->threads)||out->threads>65535){errno=EPROTO;return -1;}seen|=2;}
  else if(!strncmp(at,"VmRSS:",6)){if(numeric(at+6,&out->rss)){errno=EPROTO;return -1;}}
  at=next;
 }
 if(seen!=3){errno=EPROTO;return -1;}return 0;
}
static int stage_valid(const char *stage){
 static const char prefix[]="/tmp/lx06-native-";
 return stage&&strlen(stage)==sizeof(prefix)-1+10&&!strncmp(stage,prefix,sizeof(prefix)-1)&&strspn(stage+sizeof(prefix)-1,"0123456789abcdef")==10;
}
static int within_stage(const char *path,const char *stage){size_t n=stage?strlen(stage):0;return n&&!strncmp(path,stage,n)&&path[n]=='/';}
static int executable_ref(int directory,const char *stage){
 if(!stage)return 0;
 ssize_t n=readlinkat(directory,"exe",exe_path,sizeof(exe_path)-1);
 if(n<0){if(errno==ENOENT)return 0;return -1;}if(n==(ssize_t)sizeof(exe_path)-1){errno=EOVERFLOW;return -1;}exe_path[n]=0;
 return within_stage(exe_path,stage);
}
static int map_region(const char *stage){
 char *at=map_line;
 /* address, perms, offset, dev and inode precede the optional path. */
 for(unsigned field=0;field<5;field++){while(*at==' '||*at=='\t')at++;if(!*at)return -1;while(*at&&*at!=' '&&*at!='\t')at++;}
 while(*at==' '||*at=='\t')at++;
 return within_stage(at,stage);
}
static int maps_metrics(int directory,const char *stage,process *out,uint64_t *references){
 int fd=openat(directory,"maps",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(fd<0)return -1;
 size_t used=0;int result=0;*references=0;uint64_t regions=0;
 for(;;){ssize_t n=read(fd,map_chunk,sizeof(map_chunk));if(n<0&&errno==EINTR)continue;if(n<0){result=-1;break;}if(!n)break;
  for(ssize_t i=0;i<n;i++){
   if(map_chunk[i]=='\n'){
    map_line[used]=0;int matched=map_region(stage);if(matched<0){errno=EPROTO;result=-1;break;}regions++;*references+=(unsigned)matched;used=0;
   }else if(used<sizeof(map_line)-1)map_line[used++]=map_chunk[i];
   /* A long pathname is truncated internally after its useful prefix. The
    * complete prefix still identifies the exact fixed-length stage. */
  }
  if(result)break;
 }
 int saved=errno;close(fd);errno=saved;
 if(!result&&used){errno=EPROTO;return -1;}out->maps=regions;return result;
}
/* Fixed operation/reason counters locate incomplete snapshots without exposing
 * an unknown PID, comm, path, source text or raw errno. The retained zero_birth
 * reason key keeps the diagnostic schema stable; valid zero ticks are accepted
 * by stat_identity and never produce that failure counter. */
static unsigned reason(int error){
 switch(error){case ENOENT:return WHY_MISSING;case ESRCH:return WHY_VANISHED;case EACCES:case EPERM:return WHY_DENIED;case EPROTO:return WHY_FORMAT;case EOVERFLOW:return WHY_OVERFLOW;case EIO:return WHY_IO;default:return WHY_OTHER;}
}
static void failure(unsigned operation,int process_race,int detail){
 int error=errno;unsigned why=detail>=0?(unsigned)detail:reason(error);
 report.failures[operation][why]++;
 if(process_race&&(error==ENOENT||error==ESRCH))report.races++;else report.errors++;
}
static void collect_process(int root,const char *name,uint64_t pid,const char *stage){
 int directory=openat(root,name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(directory<0){failure(OP_DIRECTORY,1,-1);return;}
 process p={0},again={0};unsigned category;uint64_t matches=0;
 int identity=stat_identity(directory,pid,&p);
 if(identity){failure(OP_STAT,1,-1);close(directory);return;}
 if(status_metrics(directory,&p,&category)){failure(OP_STATUS,1,-1);close(directory);return;}
 if(maps_metrics(directory,stage,&p,&matches)){failure(OP_MAPS,1,-1);close(directory);return;}
 int exec=executable_ref(directory,stage);if(exec<0){failure(OP_EXE,1,-1);close(directory);return;}
 identity=stat_identity(directory,pid,&again);
 if(identity){failure(OP_IDENTITY,1,-1);close(directory);return;}
 if(again.birth!=p.birth){report.failures[OP_IDENTITY][WHY_IDENTITY_CHANGED]++;report.races++;close(directory);return;}
 close(directory);report.exec_refs+=(unsigned)exec;report.map_regions+=matches;report.map_refs+=matches>0;
 group *g=&report.groups[category];g->count++;g->threads+=p.threads;g->rss+=p.rss;g->maps+=p.maps;
 if(category!=OTHER){if(g->used==KNOWN_LIMIT){errno=EOVERFLOW;failure(OP_LIMIT,0,-1);return;}g->known[g->used++]=p;}
}
static void memory(int root){
 if(read_file(root,"meminfo")){failure(OP_MEMORY,0,-1);return;}
 for(char *at=file_buffer;at&&*at;){char *next=strchr(at,'\n');if(next)*next++=0;
  char *colon=strchr(at,':');if(colon){*colon=0;for(unsigned i=0;i<10;i++)if(!strcmp(at,memory_names[i])){
    if(report.seen&(UINT64_C(1)<<i)||numeric(colon+1,&report.memory[i])){errno=EPROTO;failure(OP_MEMORY,0,-1);}
    report.seen|=UINT64_C(1)<<i;break;
  }}at=next;
 }
 if((report.seen&7u)!=7u){errno=EPROTO;failure(OP_MEMORY,0,-1);}
}
static void emit(int stage){
 int complete=!report.errors&&!report.races,refs=report.exec_refs||report.map_refs;
 printf("{\"schema\":1,\"complete\":%s,\"errors\":%llu,\"races\":%llu,\"examined\":%llu,\"start_ms\":%llu,\"end_ms\":%llu,\"memory_kb\":{",complete?"true":"false",(unsigned long long)report.errors,(unsigned long long)report.races,(unsigned long long)report.examined,(unsigned long long)report.start,(unsigned long long)report.end);
 for(unsigned i=0;i<10;i++)printf("%s\"%s\":%llu",i?",":"",memory_names[i],(unsigned long long)report.memory[i]);
 printf("},\"failures\":{");
 for(unsigned i=0;i<OPERATIONS;i++){
  printf("%s\"%s\":{",i?",":"",operation_names[i]);
  for(unsigned j=0;j<REASONS;j++)printf("%s\"%s\":%llu",j?",":"",reason_names[j],(unsigned long long)report.failures[i][j]);
  putchar('}');
 }
 printf("},\"groups\":{");
 for(unsigned i=0;i<GROUPS;i++){
  group *g=report.groups+i;
  printf("%s\"%s\":{\"count\":%llu,\"rss_kb\":%llu,\"threads\":%llu,\"map_regions\":%llu",i?",":"",group_names[i],(unsigned long long)g->count,(unsigned long long)g->rss,(unsigned long long)g->threads,(unsigned long long)g->maps);
  if(i!=OTHER){printf(",\"processes\":[");for(unsigned j=0;j<g->used;j++){process *p=g->known+j;printf("%s{\"pid\":%llu,\"birth\":%llu,\"rss_kb\":%llu,\"threads\":%llu,\"map_regions\":%llu,\"state\":%llu}",j?",":"",(unsigned long long)p->pid,(unsigned long long)p->birth,(unsigned long long)p->rss,(unsigned long long)p->threads,(unsigned long long)p->maps,(unsigned long long)p->state);}putchar(']');}putchar('}');
 }
 printf("},\"stage\":{\"requested\":%s,\"exec_processes\":%llu,\"map_processes\":%llu,\"map_regions\":%llu,\"safe_to_cleanup\":%s}}\n",stage?"true":"false",(unsigned long long)report.exec_refs,(unsigned long long)report.map_refs,(unsigned long long)report.map_regions,stage&&complete&&!refs?"true":"false");
}
int main(int argc,char **argv){
 const char *stage=NULL,*proc="/proc";
 for(int i=1;i<argc;i++){
  if(!strcmp(argv[i],"--stage")&&i+1<argc&&!stage){stage=argv[++i];if(!stage_valid(stage))return 64;}
#ifdef LX06_RESOURCE_FIXTURE
  else if(!strcmp(argv[i],"--proc-root")&&i+1<argc){proc=argv[++i];if(proc[0]!='/')return 64;}
#endif
  else return 64;
 }
 report.start=millis();int root=open(proc,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
 if(root<0){failure(OP_ROOT,0,-1);report.end=millis();emit(stage!=NULL);return 2;}
 memory(root);int scan=dup(root);DIR *directory=scan>=0?fdopendir(scan):NULL;
 if(!directory){int error=errno;if(scan>=0)close(scan);errno=error;failure(OP_SCAN,0,-1);}
 else {
  struct dirent64 *entry;errno=0;
  while((entry=readdir64(directory))){
   uint64_t pid;if(decimal(entry->d_name,strlen(entry->d_name),&pid)||pid<1||pid>INT_MAX)continue;
   if(report.examined++==PROCESS_LIMIT){errno=EOVERFLOW;failure(OP_LIMIT,0,-1);errno=0;break;}
   collect_process(root,entry->d_name,pid,stage);errno=0;
  }
  if(errno)failure(OP_SCAN,0,-1);
  closedir(directory);
 }
 close(root);report.end=millis();emit(stage!=NULL);
 if(stage&&(report.exec_refs||report.map_refs))return 3;
 return report.errors||report.races?2:0;
}
