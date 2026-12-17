/* Normal original source owner consumer. No bypass, alternate parser or IO hook. */
#define _GNU_SOURCE
#include "app-extension-objects.h"
#include "selected-script-profile.h"
#include "unicode-nfc.h"
#include <assert.h>
#include <fcntl.h>
#include <openssl/sha.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
static int digest(const void *data,size_t bytes,char out[65]){
 unsigned char sha[32];if(!SHA256(data,bytes,sha))return 0;
 for(unsigned i=0;i<32;i++)snprintf(out+2*i,3,"%02x",sha[i]);return 1;
}
static int original_view(void *ctx,const struct eo_view *v,const struct eo_origin *origin){
 int *calls=ctx;assert(v&&v->flows>=0&&origin->flow[0]);(*calls)++;return 1;
}
int main(int argc,char **argv){
 assert(argc==3);int mode=atoi(argv[2]);
 int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(parent>=0);
 const char *entries[]={"apps","script-settings","flows"};
 const char *names[]={"entry.sh","entry.sh.json","real.json"};int dirs[3],parents[]={parent,parent,parent};
 dirs[0]=openat(parent,entries[0],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
 dirs[1]=openat(parent,entries[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
 dirs[2]=mode==4?openat(parent,entries[2],O_RDONLY|O_DIRECTORY|O_CLOEXEC):-1;
 assert(dirs[0]>=0&&dirs[1]>=0);if(mode==4)assert(dirs[2]>=0);
 struct eo_saved_source source={0};struct eo_owner *owner=eo_new();assert(owner);
 int loaded=mode==4?eo_saved_load(&source,owner,dirs,parents,entries,names,1,digest,lx06_unicode_nfc_name,NULL):
  eo_saved_entry_load(&source,owner,dirs,parents,entries,names,1,digest);
 if(mode==2){assert(loaded==-1&&!source.active&&!owner->entry_source&&!owner->view);puts("unsafe original file refused");goto done;}
 assert(!loaded&&source.active&&eo_saved_current(&source,&owner->origin)==1);
 if(mode==3){
  int file=openat(dirs[0],names[0],O_WRONLY|O_APPEND|O_CLOEXEC);assert(file>=0);assert(write(file,"# mutated\n",10)==10);close(file);
  assert(eo_saved_current(&source,&owner->origin)==0);
  assert(selected_script_match(&source,"local_wake","normal selection","doubao",1,1)!=1);
  assert(!eo_saved_close(&source));puts("whole real source mutation refused");goto done;
 }
 if(mode!=4){
  assert(source.family==3&&!owner->view&&owner->entry_source==&source&&!owner->origin.flow[0]);
  assert(source.file[2]==-1&&source.directory[2]==-1&&source.parent[2]==-1&&!source.name[2][0]);
  assert(eo_hold(owner,&owner->origin)==-1);int calls=0;
  assert(eo_consume(owner,&owner->origin,original_view,&calls)==-1&&!calls);
  struct eo_clock clock={.trusted=1,.idle=1,.wall_ms=1704067200000LL,.mono_ms=1};
  assert(eo_schedule_consume(owner,&owner->origin,&clock,original_view,&calls)==-1&&!calls);
  assert(eo_inputs_prepare(&source,"none","{}",2)==-1);
  char text[128];memset(text,0x5a,sizeof text);assert(eo_inputs_describe(&source,text,sizeof text)==-1);
  assert(eo_load(owner,"{\"version\":1,\"flows\":[]}",24,1,&owner->origin,lx06_unicode_nfc_name,NULL)==-1);
 }else{int calls=0;assert(eo_consume(owner,&owner->origin,original_view,&calls)==1&&calls==1);}
 assert(selected_script_match(&source,"local_wake","normal selection","doubao",1,1)==1);
 struct selected_script_profile *profile=selected_script_capture(&source,"entry.sh","local_wake","normal selection","doubao",1,1);assert(profile);
 struct selected_script_connection connection;assert(!selected_script_connection(profile,&connection));
 assert(!strcmp(connection.host,"127.0.0.1")&&connection.port==18765&&connection.token[0]);
 assert(eo_saved_close(&source)==-1);assert(eo_revoke(owner)==-1);
 int transport_owner=0,consumer=0;
 struct selected_source_token *token=selected_script_token_open(profile,&transport_owner,1,1,&consumer);
 if(mode!=4)assert(!token);else{
  assert(token);struct selected_source_state state;assert(selected_source_token_inspect(token,&consumer,&state)==1&&state.dispatch_current&&state.carrier_sha256[0]);
  assert(!selected_source_token_free(token,&consumer));
 }
 int lock=openat(dirs[1],".lock",O_RDWR|O_CLOEXEC);assert(lock>=0&&flock(lock,LOCK_EX|LOCK_NB)<0);close(lock);
 selected_script_release(profile);assert(!owner->in_flight);
 assert(!eo_saved_close(&source));assert(!owner->entry_source);
 lock=openat(dirs[1],".lock",O_RDWR|O_CLOEXEC);assert(lock>=0&&!flock(lock,LOCK_EX|LOCK_NB));close(lock);
 puts(mode==4?"original three-file FLOW view/token lifecycle preserved":"two real files: exact native match/CA hold/release; old FLOW/schedule/input/observer refused");
 done:
 eo_free(owner);for(unsigned i=0;i<3;i++)if(dirs[i]>=0)close(dirs[i]);close(parent);return 0;
}
