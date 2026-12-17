/* Experimental combined ASR bridge + read-only config/client snapshot IPC.
 * Default off; never a release component. Snapshot contents go only to a
 * root-only local socket, never to diagnostics. Does not start another Engine,
 * read miio credentials, mutate config, invoke auth or play any sound.
 */
#ifdef __arm__
#define __libc_single_threaded lx06_config_export_single_threaded
#endif
#include <memory>
#ifdef __arm__
#undef __libc_single_threaded
extern "C" { __attribute__((visibility("hidden"))) char lx06_config_export_single_threaded=0; }
#endif
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <json/json.h>
#include "../../../runtime/model-adapter/experiments/native-config-snapshot.hpp"
#include "native-url-asr-baseline.inc"

namespace snapshot_lab {
using Opaque=std::shared_ptr<void>;
using ToJson=bool (*)(const void*,Json::Value&);
using Digest=unsigned char* (*)(const unsigned char*,size_t,unsigned char*);
constexpr char kSdkSha[]="6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45";
constexpr char kMicoSha[]="e7d03a1ddc5cd95caabfe6b87b0114236d2f54de07fd66b4e1f738252132f606";
constexpr char kSocket[]="/tmp/lx06-native-sdk-snapshot.sock";
constexpr char kClientToJson[]="_ZNK4aivs8Settings10ClientInfo6toJsonERN4Json5ValueE";
constexpr size_t kMaxSnapshot=96*1024;
pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
Opaque config,info;
int factory_type=0;
bool launched=false;
bool snapshot_used=false;

bool enabled() {
 const char* value=getenv("LX06_NATIVE_CONFIG_EXPORT");
 return value && !strcmp(value,"1");
}
bool exact_file(Digest digest,const char* path,const char* expected) {
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return false;
 std::vector<unsigned char> bytes;unsigned char block[8192];bool ok=true;
 for(;;){ssize_t n=read(fd,block,sizeof(block));if(n<0&&errno==EINTR)continue;
  if(n<0){ok=false;break;}if(!n)break;
  if(bytes.size()+size_t(n)>4*1024*1024){ok=false;break;}
  bytes.insert(bytes.end(),block,block+n);
 }
 close(fd);if(!ok||bytes.empty())return false;
 unsigned char result[32];if(!digest(bytes.data(),bytes.size(),result))return false;
 char hex[65];for(unsigned i=0;i<32;i++)snprintf(hex+i*2,3,"%02x",result[i]);
 return !strcmp(hex,expected);
}
bool guard() {
 void* build=dlsym(RTLD_NEXT,BUILD_EVENT);Dl_info sdk={};
 if(!build||!dladdr(build,&sdk)||!sdk.dli_fname)return false;
 void* crypto=dlopen("/usr/lib/libcrypto.so.1.0.0",RTLD_NOW|RTLD_LOCAL);if(!crypto)return false;
 auto digest=(Digest)dlsym(crypto,"SHA256");
 bool ok=digest && exact_file(digest,sdk.dli_fname,kSdkSha) && exact_file(digest,"/proc/self/exe",kMicoSha);
 dlclose(crypto);return ok && dlsym(RTLD_NEXT,kClientToJson);
}
class QuietSdk {
 int out_=-1,err_=-1,sink_=-1;bool ok_=false;
public:
 QuietSdk(){fflush(stdout);fflush(stderr);out_=dup(1);err_=dup(2);sink_=open("/dev/null",O_WRONLY|O_CLOEXEC);
  if(out_>=0&&err_>=0&&sink_>=0&&dup2(sink_,1)>=0&&dup2(sink_,2)>=0)ok_=true;}
 ~QuietSdk(){fflush(stdout);fflush(stderr);if(out_>=0){dup2(out_,1);close(out_);}if(err_>=0){dup2(err_,2);close(err_);}if(sink_>=0)close(sink_);}
 bool ready()const{return ok_;}
};
bool snapshot(std::string& output) {
 // One controlled idle snapshot per process. Strong references preserve
 // lifetime, not multi-key atomicity against arbitrary official mutations.
 if(snapshot_used)return false;
 snapshot_used=true;
 Opaque own_config,own_info;int type;
 pthread_mutex_lock(&mutex);own_config=config;own_info=info;type=factory_type;pthread_mutex_unlock(&mutex);
 if(!own_config||!own_info||type!=2)return false;
 // RTLD_DEFAULT preserves mico's R_ARM_COPY relocations for public key
 // std::string objects. No private config map members are inspected.
 lx06_native_config::ConfigSnapshot copier(RTLD_DEFAULT);
 auto to_json=(ToJson)dlsym(RTLD_NEXT,kClientToJson);
 if(!copier.ready()||!to_json)return false;
 Json::Value body(Json::objectValue),settings,client;
 {
  QuietSdk quiet;if(!quiet.ready())return false;
  if(!copier.capture(own_config.get(),settings)||!to_json(own_info.get(),client)||!client.isObject())return false;
 }
 body["schema"]=1;body["sdk_sha256"]=kSdkSha;body["factory_type"]=type;
 body["config"]=settings;body["client"]=client;
 Json::FastWriter writer;std::string wire=writer.write(body);
 if(wire.size()>kMaxSnapshot||wire.find('\0')!=std::string::npos)return false;
 output.swap(wire);return true;
}
void* serve(void*) {
 int listener=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(listener<0)return nullptr;
 sockaddr_un address={};address.sun_family=AF_UNIX;strcpy(address.sun_path,kSocket);
 // A stale path is an explicit controller preflight step, not silently
 // replaced by an interposer. Never unlink a possibly active listener.
 mode_t old=umask(0077);int bound=bind(listener,(sockaddr*)&address,sizeof(address));umask(old);
 if(bound||listen(listener,1)){close(listener);return nullptr;}
 for(;;){
  int peer=accept4(listener,nullptr,nullptr,SOCK_CLOEXEC);if(peer<0)continue;
  ucred credential={};socklen_t length=sizeof(credential);
  if(getsockopt(peer,SOL_SOCKET,SO_PEERCRED,&credential,&length)||credential.uid!=0){close(peer);continue;}
  pollfd ready={peer,POLLIN,0};char command[2];
  if(poll(&ready,1,3000)>0 && recv(peer,command,sizeof(command),MSG_TRUNC)==1 && command[0]=='S'){
   try{
    std::string wire;
    if(snapshot(wire))(void)send(peer,wire.data(),wire.size(),MSG_DONTWAIT|MSG_NOSIGNAL);
    else {constexpr char error[]="{\"error\":\"snapshot_unavailable\"}";(void)send(peer,error,sizeof(error)-1,MSG_DONTWAIT|MSG_NOSIGNAL);}
   }catch(...){constexpr char error[]="{\"error\":\"snapshot_failed\"}";(void)send(peer,error,sizeof(error)-1,MSG_DONTWAIT|MSG_NOSIGNAL);}
  }
  close(peer);
 }
 return nullptr;
}
void capture(const Opaque& shared_config,const Opaque& shared_info,int type,const Opaque& engine) {
 if(!enabled()||!engine||!shared_config||!shared_info)return;
 pthread_mutex_lock(&mutex);config=shared_config;info=shared_info;factory_type=type;bool start=!launched;launched=true;pthread_mutex_unlock(&mutex);
 if(start && guard()){pthread_t thread;if(!pthread_create(&thread,nullptr,serve,nullptr))pthread_detach(thread);}
}
} // namespace snapshot_lab

extern "C" opaque native_snapshot_create(opaque&,opaque&,int) asm(CREATE);
extern "C" opaque native_snapshot_create(opaque& config,opaque& info,int type) {
 opaque engine=url_lab_asr_create(config,info,type);snapshot_lab::capture(config,info,type,engine);return engine;
}
extern "C" bool native_snapshot_instruction(const std::string&,opaque&) asm(BUILD_INSTR);
extern "C" bool native_snapshot_instruction(const std::string& text,opaque& instruction) {
 auto original=(builder)dlsym(RTLD_NEXT,BUILD_INSTR);if(!original)return false;
 Dl_info origin={},sdk={};
 bool sdk_internal=dladdr(__builtin_return_address(0),&origin)&&dladdr((void*)original,&sdk)&&
                   origin.dli_fbase==sdk.dli_fbase&&sdk.dli_fname&&strstr(sdk.dli_fname,"libaivs_sdk");
 return dispatch_instruction(text,instruction,sdk_internal);
}
