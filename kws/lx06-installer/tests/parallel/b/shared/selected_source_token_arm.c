/* ARM/OEM consumer of ORIGINAL selected-source parser/capture and token.
 * No TLS or job/receipt claim: host TLS consumer evidence remains separate. */
#define _GNU_SOURCE
#define XZ_JSON_MAX_TOKENS 8192
#define XZ_JSON_ENABLE_EVENTS
#define LX06_EXTENSION_OBJECTS_PARSER
#define main source_token_unused_settings_main
#include "../../../../runtime/model-adapter/script-settings.c"
#undef main
#define LX06_CTL_JSON_ALREADY_INCLUDED
#include "ctl-store.c"
#include "ctl-helper.inc"
#include "ctl-owner.inc"
#include "extension-objects.c"
#include <assert.h>
#include <stddef.h>
#include <sys/wait.h>
#include <sched.h>
#include <stdarg.h>
static int namespace_unavailable;
extern int __real_open(const char *,int,...);
int __wrap_open(const char *path,int flags,...){
 if(namespace_unavailable&&!strcmp(path,"/proc/self/ns/pid")){errno=EACCES;return -1;}
 mode_t mode=0;if(flags&O_CREAT){va_list ap;va_start(ap,flags);mode=(mode_t)va_arg(ap,int);va_end(ap);}
 return __real_open(path,flags,mode);
}

static int digest(const void *bytes,size_t n,char out[65]){
 struct eo_schedule_hash h;unsigned char raw[32];if(!eo_schedule_hash_init(&h)||!eo_schedule_hash_update(&h,bytes,n)||!eo_schedule_hash_done(&h,raw))return 0;
 for(unsigned i=0;i<32;i++)snprintf(out+i*2,3,"%02x",raw[i]);eo_zero(&h,sizeof h);eo_zero(raw,sizeof raw);return 1;
}
static int nfc(void *context,const char *s){(void)context;return !strcmp(s,"sample");}
static int namespace_check(struct selected_source_token *token,struct selected_script_profile *profile,int64_t creator,const void *consumer){
 assert(getpid()==1);pid_t helper=fork();assert(helper>=0);
 if(!helper){
  if(unshare(CLONE_NEWPID))_exit(71);pid_t child=fork();if(child<0)_exit(72);
  if(!child){struct selected_source_state copy;int alias=getpid()==creator;
   int inspected=selected_source_token_inspect(token,consumer,&copy);
   int current=profile?selected_script_current(profile):-9;
   int dropped=selected_source_token_free(token,consumer);
   char identity[64];ssize_t n=readlink("/proc/self/ns/pid",identity,sizeof(identity)-1);if(n>=0)identity[n]=0;else strcpy(identity,"unavailable");
   dprintf(2,"namespace child: retired=%d PID_alias=%d inspect=%d current=%d free=%d actual_ns=%s\n",profile==NULL,alias,inspected,current,dropped,identity);
   _exit(alias&&inspected==-1&&dropped==-1&&(!profile||current==0)?0:42);
  }
  int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status))_exit(73);_exit(WEXITSTATUS(status));
 }
 int status;assert(waitpid(helper,&status,0)==helper&&WIFEXITED(status));return WEXITSTATUS(status)==0;
}
int main(int argc,char **argv){
 assert(argc==2||argc==3);int namespace_mode=argc==3&&!strcmp(argv[2],"--namespace"),settings_mode=argc==3&&!strcmp(argv[2],"--settings");assert(argc==2||namespace_mode||settings_mode);struct eo_saved_source source={0};struct eo_owner *objects=eo_new();assert(objects);
 int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC),d[3]={-1,-1,-1};assert(parent>=0);
 const char *entries[]={"scripts","settings","flows"},*names[]={"fixture.sh","fixture.sh.json","bridge_flows.json"};
 for(unsigned i=0;i<3;i++){d[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);assert(d[i]>=0);}
 int parents[]={parent,parent,parent};assert(!eo_saved_load(&source,objects,d,parents,entries,names,1,digest,nfc,NULL));
 for(unsigned i=0;i<3;i++)close(d[i]);close(parent);
 assert(selected_script_match(&source,"local_wake","synthetic selection","doubao",1,7)==1);
 struct selected_script_profile *profile=selected_script_capture(&source,"fixture.sh","local_wake","synthetic selection","doubao",1,7);assert(profile);
 int transport=0,consumer=0;struct selected_source_token *token=selected_script_token_open(profile,&transport,1,7,&consumer);assert(token);
 struct selected_source_state state;assert(selected_source_token_inspect(token,&consumer,&state)==1&&state.dispatch_current==1&&state.original_hold==1);
 struct selected_source_state unchanged;memcpy(&unchanged,&state,sizeof state);namespace_unavailable=1;
 assert(selected_source_token_inspect(token,&consumer,&state)==-1&&!memcmp(&state,&unchanged,sizeof state));
 assert(selected_script_current(profile)==0&&selected_source_token_free(token,&consumer)==-1);
 assert(objects->in_flight==1&&source.token_count==1&&fcntl(source.lock,F_GETFD)>=0&&fcntl(profile->ca,F_GETFD)>=0);
 for(unsigned n=0;n<3;n++)assert(fcntl(source.file[n],F_GETFD)>=0&&fcntl(source.directory[n],F_GETFD)>=0&&fcntl(source.parent[n],F_GETFD)>=0);
 namespace_unavailable=0;assert(selected_source_token_inspect(token,&consumer,&state)==1&&state.dispatch_current==1&&state.original_hold==1);
 puts("OBSERVED namespace read refusal: exact old source/CA/lock/hold retained, metadata unchanged");
 pid_t child=fork();assert(child>=0);if(!child){struct selected_source_state copy;_exit(selected_source_token_inspect(token,&consumer,&copy)==-1&&selected_script_current(profile)==0&&selected_source_token_free(token,&consumer)==-1?0:1);}
 int status;assert(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 int namespace_failed=0;
 if(namespace_mode)namespace_failed=!namespace_check(token,profile,source.token_process,&consumer);
 assert(selected_source_token_inspect(token,&consumer,&state)==1&&state.dispatch_current==1);
 if(settings_mode){
  char path[4096];assert(snprintf(path,sizeof path,"%s/scripts/fixture.sh",argv[1])>0);
  struct ext_settings_view *record=calloc(1,sizeof(*record)),*lock=calloc(1,sizeof(*lock));assert(record&&lock);
  assert(!ext_settings_open_impl(record,path,source.lock)&&!ext_settings_open_impl(lock,path,source.lock));
  assert(ext_settings_current(record)==1&&ext_settings_current(lock)==1);
  int fd=openat(source.directory[1],".record.next",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(fd>=0);
  size_t bytes=strlen(record->raw);assert(write(fd,record->raw,bytes)==(ssize_t)bytes&&close(fd)==0);
  assert(renameat(source.directory[1],".record.next",source.directory[1],source.name[1])==0);
  assert(ext_settings_current(record)==0&&record->invalid);
  fd=openat(source.directory[1],".lock.next",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(fd>=0&&close(fd)==0);
  assert(renameat(source.directory[1],".lock.next",source.directory[1],".lock")==0);
  assert(ext_settings_current(lock)==0&&lock->invalid);
  ext_settings_close(record);ext_settings_close(lock);free(record);free(lock);
  assert(selected_source_token_inspect(token,&consumer,&state)==1&&!state.dispatch_current&&state.original_hold==1&&state.source_descriptors==SELECTED_SOURCE_OPEN&&state.ca_descriptor==SELECTED_SOURCE_OPEN);
  assert(eo_saved_close(&source)==-1&&objects->in_flight==1);
  puts("OBSERVED original settings: bound-view positive, identical-byte record replacement and named-lock replacement refused; old source hold retained");
 }
 selected_script_tokens_retire(profile,&transport,1,7);selected_script_release(profile);assert(!eo_saved_close(&source));
 assert(selected_source_token_inspect(token,&consumer,&state)==1&&!state.dispatch_current&&state.retired&&!state.original_hold&&state.ca_descriptor==SELECTED_SOURCE_CLOSED&&state.source_descriptors==SELECTED_SOURCE_CLOSED);
 printf("OBSERVED original selected source token: state_bytes=%u align=%u source_offset=%u PID=%ld incarnation=%llu; real child wait and original source/CA close\n",(unsigned)sizeof(state),(unsigned)_Alignof(struct selected_source_state),(unsigned)offsetof(struct selected_source_state,source_incarnation),(long)getpid(),(unsigned long long)state.source_incarnation);
 if(namespace_mode&&!namespace_check(token,NULL,state.issuer_pid,&consumer))namespace_failed=1;
 assert(!selected_source_token_free(token,&consumer));eo_free(objects);return namespace_failed?42:0;
}
