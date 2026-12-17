/* Independent, opt-in laboratory candidate. NEVER part of a release image.
 *
 * Observe a bounded URL-only Synthesize using the existing SDK Engine. Chain
 * every official/ASR instruction unchanged. No decoder, player, binary callback,
 * Engine creation of our own, auth request, config mutation or Engine Cancel.
 * This source is built offline only; cloud association and SDK bookkeeping
 * remain unverified. An unexpected cloud binary stream cannot be isolated by
 * this hook and is an explicit deployment blocker, not a supported fallback.
 */
#ifdef __arm__
#define __libc_single_threaded lx06_native_url_single_threaded
#endif
#include <memory>
#ifdef __arm__
#undef __libc_single_threaded
extern "C" { __attribute__((visibility("hidden"))) char lx06_native_url_single_threaded=0; }
#endif
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <dlfcn.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include "../../../runtime/model-adapter/experiments/native-url-tts-policy.hpp"
// One combined interposer, not two chained LD_PRELOAD libraries. This snapshot
// preserves the existing ASR bodies while the entry below retains the true SDK
// return address for its SDK-internal/native-callback distinction.
#include "native-url-asr-baseline.inc"

namespace {
using namespace lx06_native_tts_lab;
using Opaque=std::shared_ptr<void>;
using Builder=bool (*)(const std::string&,Opaque&);
using Poster=bool (*)(void*,Opaque&);
using Digest=unsigned char* (*)(const unsigned char*,size_t,unsigned char*);
constexpr char kCreate[]="_ZN4aivs6Engine6createERSt10shared_ptrINS_10AivsConfigEERS1_INS_8Settings10ClientInfoEEi";
constexpr char kEvent[]="_ZN4aivs5Event5buildERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt10shared_ptrIS0_E";
constexpr char kInstruction[]="_ZN4aivs11Instruction5buildERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt10shared_ptrIS0_E";
constexpr char kPost[]="_ZN4aivs6Engine9postEventERSt10shared_ptrINS_5EventEE";
constexpr char kBase[]="_ZTVN4aivs6EngineE";
constexpr char kSocket[]="/tmp/lx06-native-url-tts-lab.sock";
constexpr char kSdkSha[]="6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45";
constexpr char kMicoSha[]="e7d03a1ddc5cd95caabfe6b87b0114236d2f54de07fd66b4e1f738252132f606";
pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
std::weak_ptr<void> engine;
std::unique_ptr<UrlTtsPolicy> policy;
bool launched=false;
int client=-1,slot=-1;
unsigned char owner[96];
bool owner_bound=false;
void* sdk_base=nullptr;

bool enabled() {
 const char* v=getenv("LX06_NATIVE_URL_TTS_EXPERIMENT");
 return v && !strcmp(v,"1");
}
uint64_t milliseconds() {
 timespec ts={};if(clock_gettime(CLOCK_MONOTONIC,&ts))return 0;
 return uint64_t(ts.tv_sec)*1000+uint64_t(ts.tv_nsec)/1000000;
}
std::string quote(const std::string& text) {
 std::string out="\"";
 for(unsigned char c:text) {
  if(c=='\"'||c=='\\'){out+='\\';out+=char(c);}
  else if(c<0x20){char b[7];snprintf(b,sizeof(b),"\\u%04x",c);out+=b;}
  else out+=char(c);
 }
 return out+'\"';
}
bool exact_file(Digest digest,const char* path,const char* expected) {
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return false;
 std::vector<unsigned char> data;
 unsigned char buf[8192];bool good=true;
 for(;;){ssize_t n=read(fd,buf,sizeof(buf));if(n<0 && errno==EINTR)continue;
  if(n<0){good=false;break;}if(!n)break;
  if(data.size()+size_t(n)>4*1024*1024){good=false;break;}
  data.insert(data.end(),buf,buf+n);
 }
 close(fd);if(!good||data.empty())return false;
 unsigned char bytes[32];if(!digest(data.data(),data.size(),bytes))return false;
 char hex[65];for(unsigned i=0;i<32;i++)snprintf(hex+i*2,3,"%02x",bytes[i]);
 return !strcmp(hex,expected);
}
bool guard() {
 void* build=dlsym(RTLD_NEXT,kEvent);void* post=dlsym(RTLD_NEXT,kPost);
 void** base=(void**)dlsym(RTLD_NEXT,kBase);Dl_info info={};
 if(!build||!post||!base||!dladdr(build,&info)||!info.dli_fname)return false;
 // SHA and a named base method establish this exact binary before a vcall.
 void* crypto=dlopen("/usr/lib/libcrypto.so.1.0.0",RTLD_NOW|RTLD_LOCAL);
 if(!crypto)return false;
 auto sha=(Digest)dlsym(crypto,"SHA256");
 bool good=sha && exact_file(sha,info.dli_fname,kSdkSha) && exact_file(sha,"/proc/self/exe",kMicoSha);
 dlclose(crypto);if(!good)return false;
 for(int i=0;i<24;i++)if(base[i+2]==post)slot=i;
 if(slot!=1)return false;
 sdk_base=info.dli_fbase;return true;
}
bool owner_unchanged() {
 unsigned char current[sizeof(owner)];
 int fd=open("/tmp/lx06-session.owner",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
 if(fd<0)return !owner_bound;
 ssize_t n=read(fd,current,sizeof(current));close(fd);
 return owner_bound && n==ssize_t(sizeof(current)) && !memcmp(current,owner,sizeof(owner));
}
void reply_locked(const std::string& message) {
 if(client>=0)(void)send(client,message.data(),message.size(),MSG_DONTWAIT|MSG_NOSIGNAL);
}
bool post(const std::string& json) {
 Opaque current;pthread_mutex_lock(&mutex);current=engine.lock();pthread_mutex_unlock(&mutex);
 auto build=(Builder)dlsym(RTLD_NEXT,kEvent);
 if(!current||!build||slot!=1)return false;
 void** table=*(void***)current.get();Dl_info target={};
 if(!table||!dladdr(table[slot],&target)||target.dli_fbase!=sdk_base)return false;
 Opaque event;if(!build(json,event)||!event)return false;
 return ((Poster)table[slot])(current.get(),event);
}
void* serve(void*) {
 int listener=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);if(listener<0)return nullptr;
 sockaddr_un address={};address.sun_family=AF_UNIX;strcpy(address.sun_path,kSocket);
 // No automatic unlink: an existing socket/node means another experiment or
 // stale state needs explicit review. Never replace a possibly live listener.
 mode_t old=umask(0077);int bound=bind(listener,(sockaddr*)&address,sizeof(address));umask(old);
 if(bound||listen(listener,1)){close(listener);return nullptr;}
 for(;;) {
  int fd=accept4(listener,nullptr,nullptr,SOCK_CLOEXEC);if(fd<0)continue;
  ucred cred={};socklen_t size=sizeof(cred);
  if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&cred,&size)||cred.uid!=0){close(fd);continue;}
  int record=open("/tmp/lx06-session.owner",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
  owner_bound=record>=0 && read(record,owner,sizeof(owner))==ssize_t(sizeof(owner));
  if(record>=0)close(record);
  pthread_mutex_lock(&mutex);client=fd;reply_locked("{\"type\":\"hello\",\"url_only\":true,\"max_requests\":8}");pthread_mutex_unlock(&mutex);
  bool running=true;
  while(running && owner_unchanged()) {
   pthread_mutex_lock(&mutex);
   if(policy->expire(milliseconds()))reply_locked("{\"type\":\"timeout\"}");
   pthread_mutex_unlock(&mutex);
   pollfd item={fd,POLLIN,0};int ready=poll(&item,1,100);
   if(ready<0 && errno==EINTR)continue;
   if(ready<0 || (item.revents&(POLLERR|POLLHUP|POLLNVAL)))break;
   if(!ready)continue;
   char frame[514];ssize_t n=recv(fd,frame,sizeof(frame),MSG_TRUNC);
   if(n<=0||n>513)break;
   if(n==1 && frame[0]=='P') {
    pthread_mutex_lock(&mutex);reply_locked("{\"type\":\"pong\"}");pthread_mutex_unlock(&mutex);
   } else if(n==1 && frame[0]=='C') {
    pthread_mutex_lock(&mutex);policy->cancel(milliseconds());reply_locked("{\"type\":\"cancelled\"}");pthread_mutex_unlock(&mutex);
   } else if(frame[0]=='T' && n>1) {
    pthread_mutex_lock(&mutex);auto request=policy->begin(std::string(frame+1,size_t(n-1)),milliseconds());pthread_mutex_unlock(&mutex);
    if(!request.ok){pthread_mutex_lock(&mutex);reply_locked("{\"type\":\"error\",\"reason\":\"request\"}");pthread_mutex_unlock(&mutex);continue;}
    bool posted=owner_unchanged() && post(request.json);
    pthread_mutex_lock(&mutex);
    if(!posted){policy->cancel(milliseconds());reply_locked("{\"type\":\"error\",\"reason\":\"post\"}");running=false;}
    else reply_locked("{\"type\":\"posted\",\"id\":"+quote(request.id)+"}");
    pthread_mutex_unlock(&mutex);
   } else break;
  }
  pthread_mutex_lock(&mutex);policy->cancel(milliseconds());client=-1;pthread_mutex_unlock(&mutex);close(fd);
 }
 return nullptr;
}
void maybe_launch(const Opaque& current) {
 if(!enabled()||!current)return;
 pthread_mutex_lock(&mutex);bool start=!launched;if(start){engine=current;launched=true;}pthread_mutex_unlock(&mutex);
 if(!start||!guard())return;
 unsigned char random[16];int fd=open("/dev/urandom",O_RDONLY|O_CLOEXEC);
 ssize_t n=fd<0?-1:read(fd,random,sizeof(random));if(fd>=0)close(fd);
 if(n!=ssize_t(sizeof(random)))return;
 char nonce[33];for(unsigned i=0;i<sizeof(random);i++)snprintf(nonce+i*2,3,"%02x",random[i]);
 auto ready=std::unique_ptr<UrlTtsPolicy>(new UrlTtsPolicy(nonce));if(!ready->valid())return;
 pthread_mutex_lock(&mutex);policy=std::move(ready);pthread_mutex_unlock(&mutex);
 pthread_t thread;if(!pthread_create(&thread,nullptr,serve,nullptr))pthread_detach(thread);
}
struct HeaderObservation { std::string ns,name,id,dialog,request; };
HeaderObservation observe_header(const std::string& text) {
 HeaderObservation out;if(text.size()>UrlTtsPolicy::kMaxJson)return out;
 auto document=std::unique_ptr<xz_json_doc>(new xz_json_doc);
 if(xz_json_parse(document.get(),text.data(),text.size()))return out;
 int header=xz_json_object_get(document.get(),document->root,"header");
 const char* keys[]={"namespace","name","id","dialog_id","request_id"};
 std::string* values[]={&out.ns,&out.name,&out.id,&out.dialog,&out.request};
 for(unsigned i=0;i<5;i++){char value[129]={};if(!xz_json_get_string(document.get(),header,keys[i],value,sizeof(value)))*values[i]=value;}
 return out;
}
} // namespace

extern "C" Opaque native_url_create(Opaque&,Opaque&,int) asm("_ZN4aivs6Engine6createERSt10shared_ptrINS_10AivsConfigEERS1_INS_8Settings10ClientInfoEEi");
extern "C" Opaque native_url_create(Opaque& config,Opaque& info,int type) {
 Opaque result=url_lab_asr_create(config,info,type);maybe_launch(result);return result;
}
extern "C" bool native_url_instruction(const std::string&,Opaque&) asm("_ZN4aivs11Instruction5buildERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt10shared_ptrIS0_E");
extern "C" bool native_url_instruction(const std::string& text,Opaque& instruction) {
 auto original=(Builder)dlsym(RTLD_NEXT,kInstruction);if(!original)return false;
 Dl_info origin={},sdk={};
 bool sdk_internal=dladdr(__builtin_return_address(0),&origin) && dladdr((void*)original,&sdk) &&
                   origin.dli_fbase==sdk.dli_fbase && sdk.dli_fname && strstr(sdk.dli_fname,"libaivs_sdk");
 pthread_mutex_lock(&mutex);
 // Do not parse, reject, resize or reinterpret unrelated official traffic.
 if(!policy || text.find(policy->prefix())==std::string::npos){pthread_mutex_unlock(&mutex);return dispatch_instruction(text,instruction,sdk_internal);}
 uint64_t now=milliseconds();auto result=policy->dispatch(text,now);
 if(result.disposition==Disposition::pass_official){pthread_mutex_unlock(&mutex);return dispatch_instruction(text,instruction,sdk_internal);}
 auto header=observe_header(text);
 bool finish=sdk_internal && result.disposition==Disposition::drop_owned && header.ns=="Dialog" && header.name=="Finish";
 // Bounded metadata only: enough to prove the service's actual correlation
 // field, without exporting the full instruction or payload into test logs.
 reply_locked("{\"type\":\"trace\",\"mono_ms\":"+std::to_string(now)+",\"code\":"+std::to_string(int(result.code))+
  ",\"request\":"+quote(result.id)+",\"namespace\":"+quote(header.ns)+",\"name\":"+quote(header.name)+
  ",\"header_id\":"+quote(header.id)+",\"dialog_id\":"+quote(header.dialog)+",\"request_id\":"+quote(header.request)+"}");
 if(result.disposition==Disposition::deliver_url)reply_locked("{\"type\":\"url\",\"id\":"+quote(result.id)+",\"url\":"+quote(result.url)+"}");
 else if(result.disposition==Disposition::protocol_fault)reply_locked("{\"type\":\"error\",\"reason\":\"protocol\"}");
 pthread_mutex_unlock(&mutex);
 // Preserve the existing ASR bridge's SDK-internal terminal bookkeeping.
 // Native callback-side builds never receive an owned Dialog.Finish here.
 if(finish)return dispatch_instruction(text,instruction,sdk_internal);
 // Never invoke the original instruction path for our own response, including
 // late responses, except the SDK-internal Finish above. Not live-verified.
 instruction.reset();return false;
}
