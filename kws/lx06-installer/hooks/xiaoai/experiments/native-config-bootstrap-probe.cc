/* Independent synchronous first-Factory bootstrap candidate, not production.
 * The exact-stock caller constructs/fills ClientInfo locally before the named
 * first Factory. Capture that boundary once, before SDK publication, rather
 * than retaining live objects for an asynchronous read. Factory always runs;
 * its success alone makes the immutable RAM blob available to one S request.
 * This is a bootstrap, not a claim to observe unknown future inline updates.
 * Config setters invalidate BEFORE the original SDK call.
 * Setter paths use lock-free atomics and nonblocking eventfd; only the server
 * thread owns/reclaims subscriber fds, avoiding fd-reuse races on mutators.
 */
#define _GNU_SOURCE 1
#ifdef __arm__
#define __libc_single_threaded lx06_lifecycle_single_threaded
#endif
#include <memory>
#ifdef __arm__
#undef __libc_single_threaded
extern "C" {__attribute__((visibility("hidden"))) char lx06_lifecycle_single_threaded=0;}
#endif
#include <atomic>
#include <cstdint>
#include <limits>
#include <vector>
#include <sys/eventfd.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include "native-config-lifecycle-wire.h"
#include "../../../runtime/model-adapter/experiments/native-config-snapshot.hpp"
#include "native-url-asr-baseline.inc"
#ifdef __arm__
extern "C" int __fxstat64(int,int,struct stat64*);
#endif
namespace aivs {namespace Common {enum class LocaleRegion:int;}}

#ifndef LX06_LIFECYCLE_DIRECTORY
#define LX06_LIFECYCLE_DIRECTORY "/tmp/run/lx06-native-audio"
#endif
#ifndef LX06_LIFECYCLE_SUPERVISOR_EXE
#define LX06_LIFECYCLE_SUPERVISOR_EXE "/usr/sbin/lx06-native-audio-supervisor"
#endif
#ifndef LX06_LIFECYCLE_CLIENT_EXE
#define LX06_LIFECYCLE_CLIENT_EXE "/usr/lib/lx06/native-config-lifecycle-client"
#endif
#ifdef LX06_LIFECYCLE_HOST_TEST
extern bool lx06_lifecycle_test_guard();
extern bool lx06_lifecycle_test_caller(const void*);
extern bool lx06_lifecycle_test_snapshot(std::string&);
#endif

namespace lifecycle_lab {
using Opaque=std::shared_ptr<void>;
using Digest=unsigned char*(*)(const unsigned char*,size_t,unsigned char*);
using ToJson=bool(*)(const void*,Json::Value&);
static_assert(ATOMIC_LLONG_LOCK_FREE==2,"mutator notification needs lock-free generation");
static_assert(ATOMIC_POINTER_LOCK_FREE==2,"mutator notification needs lock-free identity");
constexpr char kClientToJson[]="_ZNK4aivs8Settings10ClientInfo6toJsonERN4Json5ValueE";
constexpr char kMicoSha[]="e7d03a1ddc5cd95caabfe6b87b0114236d2f54de07fd66b4e1f738252132f606";
constexpr char kSdkSha[]="6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45";
constexpr size_t kMaxSnapshot=96U*1024U;
std::atomic<uint64_t> generation{0};
std::atomic<unsigned> current_kind{NAS_LC_EXPLICIT_INVALID};
std::atomic<bool> invalid{false},snapshot_used{false},server_started{false},server_stopping{false};
std::atomic<void*> watched_config{nullptr};
std::atomic<int> wake_fd{-1};
pthread_mutex_t snapshot_mutex=PTHREAD_MUTEX_INITIALIZER;
std::string bootstrap_blob;
uint64_t birth_ticks=0;uint32_t mico_pid=0;
pthread_t server_thread{};
bool enabled(){const char*v=getenv("LX06_NATIVE_CONFIG_LIFECYCLE");return v&&!strcmp(v,"1");}
void wake(){int fd=wake_fd.load(std::memory_order_acquire);if(fd>=0){uint64_t one=1;(void)write(fd,&one,sizeof(one));}}
void invalidate(unsigned kind){
 bool first=!invalid.exchange(true,std::memory_order_acq_rel);
 if(first){current_kind.store(kind,std::memory_order_release);wake();}
}
void before_mutation(void*object){
 if(object&&object==watched_config.load(std::memory_order_acquire))invalidate(NAS_LC_CONFIG_INVALID);
}
uint64_t before_factory(const Opaque&config){
 uint64_t old=generation.load(std::memory_order_acquire);
 for(;;){
  if(old==UINT64_MAX){invalid.store(true,std::memory_order_release);current_kind.store(NAS_LC_EXPLICIT_INVALID,std::memory_order_release);wake();return old;}
  if(generation.compare_exchange_weak(old,old+1,std::memory_order_acq_rel))break;
 }
 if(old)invalid.store(true,std::memory_order_release);
 watched_config.store(config.get(),std::memory_order_release);
 current_kind.store(NAS_LC_FACTORY_INVALID,std::memory_order_release);wake();return old+1;
}
bool decimal(const char*p,uint64_t&out,const char**end=nullptr){
 uint64_t n=0;unsigned count=0;if(!p)return false;
 while(*p>='0'&&*p<='9'){
  unsigned digit=unsigned(*p-'0');if(++count>20||n>(UINT64_MAX-digit)/10)return false;
  n=n*10+digit;p++;
 }
 if(!count)return false;
 out=n;if(end)*end=p;else if(*p)return false;return true;
}
bool own_birth(uint64_t&out){
 char wire[1024];int fd=open("/proc/self/stat",O_RDONLY|O_CLOEXEC);if(fd<0)return false;
 ssize_t n=read(fd,wire,sizeof(wire)-1);close(fd);if(n<=0)return false;wire[n]=0;
 char*p=strrchr(wire,')');if(!p||p[1]!=' ')return false;p+=2;
 for(unsigned field=3;field<22;field++){p=strchr(p,' ');if(!p)return false;while(*p==' ')p++;}
 const char*end=nullptr;return decimal(p,out,&end)&&out&&(*end==' '||*end=='\n'||!*end);
}
bool exact_file(Digest digest,const char*path,const char*expected){
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return false;
 std::vector<unsigned char> bytes;unsigned char block[8192];bool ok=true;
 for(;;){ssize_t n=read(fd,block,sizeof(block));if(n<0&&errno==EINTR)continue;
  if(n<0){ok=false;break;}if(!n)break;if(bytes.size()+size_t(n)>4U*1024U*1024U){ok=false;break;}
  bytes.insert(bytes.end(),block,block+n);
 }
 close(fd);if(!ok||bytes.empty())return false;
 unsigned char result[32];if(!digest(bytes.data(),bytes.size(),result))return false;
 char hex[65];for(unsigned i=0;i<32;i++)snprintf(hex+i*2,3,"%02x",result[i]);return !strcmp(hex,expected);
}
bool guard(){
#ifdef LX06_LIFECYCLE_HOST_TEST
 return lx06_lifecycle_test_guard();
#else
 void*build=dlsym(RTLD_NEXT,BUILD_EVENT);Dl_info sdk{};
 if(!build||!dladdr(build,&sdk)||!sdk.dli_fname)return false;
 void*crypto=dlopen("/usr/lib/libcrypto.so.1.0.0",RTLD_NOW|RTLD_LOCAL);if(!crypto)return false;
 auto digest=(Digest)dlsym(crypto,"SHA256");
 bool good=digest&&exact_file(digest,sdk.dli_fname,kSdkSha)&&exact_file(digest,"/proc/self/exe",kMicoSha);
 dlclose(crypto);return good&&dlsym(RTLD_NEXT,kClientToJson);
#endif
}
bool caller_is_mico(const void*caller){
#ifdef LX06_LIFECYCLE_HOST_TEST
 return lx06_lifecycle_test_caller(caller);
#else
 Dl_info origin{};
 if(!caller||!dladdr(caller,&origin)||!origin.dli_fname||!origin.dli_fbase)return false;
 int mapped=open(origin.dli_fname,O_RDONLY|O_CLOEXEC),self=open("/proc/self/exe",O_RDONLY|O_CLOEXEC);
 struct stat64 a{},b{};bool good=false;
#ifdef __arm__
 if(mapped>=0&&self>=0)good=!__fxstat64(3,mapped,&a)&&!__fxstat64(3,self,&b);
#else
 if(mapped>=0&&self>=0)good=!fstat64(mapped,&a)&&!fstat64(self,&b);
#endif
 if(mapped>=0)close(mapped);
 if(self>=0)close(self);
 return good&&S_ISREG(a.st_mode)&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_size==b.st_size;
#endif
}
/* Wipe serialized ownership buffers before freeing; no snapshot is written to
 * a file/log. SDK/Json temporary allocations remain normal scoped objects. */
void wipe(std::string&value) noexcept {
 if(!value.empty()){volatile char*p=&value[0];for(size_t i=0;i<value.size();i++)p[i]=0;}
 value.clear();std::string empty;empty.swap(value);
}
struct WipeOnExit {std::string&value;~WipeOnExit(){wipe(value);}};
void purge_blob(){pthread_mutex_lock(&snapshot_mutex);wipe(bootstrap_blob);pthread_mutex_unlock(&snapshot_mutex);}
struct ServeCleanup {~ServeCleanup(){invalidate(NAS_LC_EXPLICIT_INVALID);purge_blob();}};
class QuietSdk {
 int out_=-1,err_=-1,sink_=-1;bool ready_=false;
public:
 QuietSdk(){fflush(stdout);fflush(stderr);out_=dup(1);err_=dup(2);sink_=open("/dev/null",O_WRONLY|O_CLOEXEC);
  ready_=out_>=0&&err_>=0&&sink_>=0&&dup2(sink_,1)>=0&&dup2(sink_,2)>=0;}
 ~QuietSdk(){fflush(stdout);fflush(stderr);if(out_>=0){dup2(out_,1);close(out_);}if(err_>=0){dup2(err_,2);close(err_);}if(sink_>=0)close(sink_);}
 bool ready()const{return ready_;}
};
bool capture_bootstrap(const Opaque&config,const Opaque&info,std::string&output){
 bool good=false;
#ifdef LX06_LIFECYCLE_HOST_TEST
 (void)config;(void)info;
 good=lx06_lifecycle_test_snapshot(output);
#else
 if(!config||!info)return false;
 lx06_native_config::ConfigSnapshot copier(RTLD_DEFAULT);auto to_json=(ToJson)dlsym(RTLD_NEXT,kClientToJson);
 if(!copier.ready()||!to_json)return false;
 Json::Value body(Json::objectValue),settings,client;
 {QuietSdk quiet;if(!quiet.ready()||!copier.capture(config.get(),settings)||!to_json(info.get(),client)||!client.isObject())return false;}
 body["schema"]=1;body["sdk_sha256"]=kSdkSha;body["factory_type"]=2;body["config"]=settings;body["client"]=client;
 Json::FastWriter writer;output=writer.write(body);good=true;
#endif
 return good&&!output.empty()&&output.size()<=kMaxSnapshot&&output.find('\0')==std::string::npos;
}
bool prepare_bootstrap(const Opaque&config,const Opaque&info,int type,uint64_t epoch,const void*caller){
 if(epoch!=1||type!=2||!config||!info||invalid.load(std::memory_order_acquire)||
    generation.load(std::memory_order_acquire)!=epoch)return false;
 /* No process-thread-count gate: stock has an unrelated pre-main timer. The
  * safety boundary is the audited named caller with exact mico/SDK identity. */
 if(!caller_is_mico(caller)||!guard()||!own_birth(birth_ticks)||getpid()<=1)return false;
 struct rlimit core{0,0};if(setrlimit(RLIMIT_CORE,&core))return false;
 mico_pid=uint32_t(getpid());std::string output;WipeOnExit cleanup{output};
 if(!capture_bootstrap(config,info,output)||invalid.load(std::memory_order_acquire)||
    generation.load(std::memory_order_acquire)!=epoch)return false;
 pthread_mutex_lock(&snapshot_mutex);bootstrap_blob.swap(output);pthread_mutex_unlock(&snapshot_mutex);
 return !invalid.load(std::memory_order_acquire)&&generation.load(std::memory_order_acquire)==epoch;
}
bool snapshot(std::string&output){
 if(snapshot_used.exchange(true,std::memory_order_acq_rel))return false;
 pthread_mutex_lock(&snapshot_mutex);
 bool good=generation.load(std::memory_order_acquire)==1&&!invalid.load(std::memory_order_acquire)&&
  current_kind.load(std::memory_order_acquire)==NAS_LC_CANDIDATE&&!bootstrap_blob.empty();
 if(good)output.swap(bootstrap_blob);else wipe(bootstrap_blob);
 pthread_mutex_unlock(&snapshot_mutex);
 if(!good||invalid.load(std::memory_order_acquire)||generation.load(std::memory_order_acquire)!=1){wipe(output);return false;}
 return true;
}
nas_lifecycle_state state(){
 nas_lifecycle_state s{};s.mico_pid=mico_pid;s.birth_ticks=birth_ticks;
 s.factory_generation=generation.load(std::memory_order_acquire);s.kind=current_kind.load(std::memory_order_acquire);
 if(s.kind==NAS_LC_CANDIDATE&&(invalid.load(std::memory_order_acquire)||s.factory_generation!=1))s.kind=NAS_LC_EXPLICIT_INVALID;
 return s;
}
bool notify(int peer){
 unsigned char wire[NAS_LIFECYCLE_BYTES];auto s=state();
 return !nas_lc_encode(wire,sizeof(wire),&s)&&send(peer,wire,sizeof(wire),MSG_DONTWAIT|MSG_NOSIGNAL)==ssize_t(sizeof(wire));
}
bool trusted_peer(pid_t pid,const char*expected){
 if(!expected||expected[0]!='/')return false;
 int file=open(expected,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);if(file<0)return false;
 struct stat64 st{},actual{};
#ifdef __arm__
 bool good=__fxstat64(3,file,&st)==0;
#else
 bool good=fstat64(file,&st)==0;
#endif
 if(!good||!S_ISREG(st.st_mode)||st.st_uid||st.st_nlink!=1||(st.st_mode&022)){close(file);return false;}
 char path[80],target[4096];snprintf(path,sizeof(path),"/proc/%ld/exe",long(pid));
 ssize_t n=readlink(path,target,sizeof(target)-1);
 if(n<=0||size_t(n)>=sizeof(target)-1){close(file);return false;}target[n]=0;
 if(strcmp(target,expected)){close(file);return false;}
 int proc=open(path,O_RDONLY|O_CLOEXEC);if(proc<0){close(file);return false;}
#ifdef __arm__
 good=__fxstat64(3,proc,&actual)==0;
#else
 good=fstat64(proc,&actual)==0;
#endif
 close(proc);close(file);return good&&st.st_dev==actual.st_dev&&st.st_ino==actual.st_ino&&st.st_size==actual.st_size;
}
struct Pending {int fd=-1;unsigned role=0;uint64_t deadline=0;};
uint64_t millis(){struct {long sec,nsec;}t;if(syscall(SYS_clock_gettime,1,&t)||t.sec<0)return 0;return uint64_t(t.sec)*1000+uint64_t(t.nsec)/1000000;}
void* serve(void*){
 ServeCleanup cleanup;
 struct rlimit core{0,0};if(setrlimit(RLIMIT_CORE,&core))return nullptr;
 int directory=open(LX06_LIFECYCLE_DIRECTORY,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
 struct stat64 meta{};
#ifdef __arm__
 bool safe=directory>=0&&__fxstat64(3,directory,&meta)==0;
#else
 bool safe=directory>=0&&fstat64(directory,&meta)==0;
#endif
 if(!safe||!S_ISDIR(meta.st_mode)||meta.st_uid||(meta.st_mode&0777)!=0700){if(directory>=0)close(directory);return nullptr;}
 char leaf[80],path[108];snprintf(leaf,sizeof(leaf),"export.%u.%llu.sock",mico_pid,(unsigned long long)birth_ticks);
 int length=snprintf(path,sizeof(path),"%s/%s",LX06_LIFECYCLE_DIRECTORY,leaf);
 if(length<0||size_t(length)>=sizeof(path)){close(directory);return nullptr;}
 int listener=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_NONBLOCK|SOCK_CLOEXEC,0);
 if(listener<0){close(directory);return nullptr;}
 sockaddr_un address{};address.sun_family=AF_UNIX;strcpy(address.sun_path,path);
 mode_t old=umask(0077);int bound=bind(listener,(sockaddr*)&address,sizeof(address));umask(old);
 if(bound||chmod(path,0600)||listen(listener,4)){close(listener);close(directory);return nullptr;}
 int event=eventfd(0,EFD_NONBLOCK|EFD_CLOEXEC);
 if(event<0){close(listener);unlinkat(directory,leaf,0);close(directory);return nullptr;}
 wake_fd.store(event,std::memory_order_release);
 Pending pending[4];int subscriber=-1;
 for(;!server_stopping.load(std::memory_order_acquire);){
  if(invalid.load(std::memory_order_acquire))purge_blob();
  pollfd fds[7]={{listener,POLLIN,0},{event,POLLIN,0},{subscriber,POLLIN,0}};
  for(unsigned i=0;i<4;i++)fds[i+3]={pending[i].fd,POLLIN,0};
  int ready=poll(fds,7,100);if(ready<0&&errno==EINTR)continue;if(ready<0)break;
  if(subscriber>=0&&fds[2].revents){close(subscriber);subscriber=-1;}
  if(fds[1].revents){uint64_t count;while(read(event,&count,sizeof(count))>0){}
   if(invalid.load(std::memory_order_acquire))purge_blob();
   if(subscriber>=0&&!notify(subscriber)){close(subscriber);subscriber=-1;}}
  if(fds[0].revents&POLLIN){
   int peer=accept4(listener,nullptr,nullptr,SOCK_NONBLOCK|SOCK_CLOEXEC);
   if(peer>=0){ucred credential{};socklen_t bytes=sizeof(credential);unsigned role=0;
    if(!getsockopt(peer,SOL_SOCKET,SO_PEERCRED,&credential,&bytes)&&bytes==sizeof(credential)&&credential.uid==0){
     if(trusted_peer(credential.pid,LX06_LIFECYCLE_SUPERVISOR_EXE))role|=1;
     if(trusted_peer(credential.pid,LX06_LIFECYCLE_CLIENT_EXE))role|=2;
    }
    unsigned slot=0;while(slot<4&&pending[slot].fd>=0)slot++;
    if(!role||slot==4)close(peer);else pending[slot]={peer,role,millis()+1000};
   }
  }
  for(unsigned i=0;i<4;i++)if(pending[i].fd>=0){
   if(!fds[i+3].revents&&millis()<pending[i].deadline)continue;
   int peer=pending[i].fd;unsigned role=pending[i].role;pending[i]=Pending{};
   char command[2];ssize_t n=recv(peer,command,sizeof(command),MSG_TRUNC|MSG_DONTWAIT);
   if(n==1&&command[0]=='V'&&(role&1)&&subscriber<0&&notify(peer)){subscriber=peer;continue;}
   if(n==1&&command[0]=='S'&&(role&2)){
    try{std::string output;WipeOnExit wipe_output{output};if(snapshot(output))(void)send(peer,output.data(),output.size(),MSG_DONTWAIT|MSG_NOSIGNAL);
     else {const char error[]="{\"error\":\"snapshot_unavailable\"}";(void)send(peer,error,sizeof(error)-1,MSG_DONTWAIT|MSG_NOSIGNAL);}}
    catch(...){invalidate(NAS_LC_EXPLICIT_INVALID);const char error[]="{\"error\":\"snapshot_failed\"}";(void)send(peer,error,sizeof(error)-1,MSG_DONTWAIT|MSG_NOSIGNAL);}
   }
   close(peer);
  }
 }
 for(auto&p:pending)if(p.fd>=0)close(p.fd);
 if(subscriber>=0)close(subscriber);
 /* wake_fd's event stays open for process lifetime: mutators can never write
  * into a recycled fd. Only this thread owns subscriber fds. */
 close(listener);unlinkat(directory,leaf,0);close(directory);return nullptr;
}
void after_factory(int type,const Opaque&engine,uint64_t own_generation,bool captured){
 if(own_generation!=1||generation.load(std::memory_order_acquire)!=1||!engine||type!=2||!captured||invalid.load(std::memory_order_acquire)){
  invalidate(NAS_LC_EXPLICIT_INVALID);purge_blob();return;
 }
 current_kind.store(NAS_LC_CANDIDATE,std::memory_order_release);
 bool expected=false;if(server_started.compare_exchange_strong(expected,true)){
  if(pthread_create(&server_thread,nullptr,serve,nullptr)){invalidate(NAS_LC_EXPLICIT_INVALID);purge_blob();}
#ifndef LX06_LIFECYCLE_HOST_TEST
  else pthread_detach(server_thread);
#endif
 }
}
} // namespace lifecycle_lab

extern "C" opaque native_lifecycle_create(opaque&,opaque&,int) asm(CREATE);
extern "C" opaque native_lifecycle_create(opaque&config,opaque&info,int type){
 uint64_t generation=lifecycle_lab::enabled()?lifecycle_lab::before_factory(config):0;
 bool captured=false;
 if(generation){
  try{captured=lifecycle_lab::prepare_bootstrap(config,info,type,generation,__builtin_return_address(0));}
  catch(...){captured=false;}
  if(!captured){lifecycle_lab::invalidate(NAS_LC_EXPLICIT_INVALID);lifecycle_lab::purge_blob();}
 }
 opaque engine;
 try{engine=url_lab_asr_create(config,info,type);}
 catch(...){if(generation){lifecycle_lab::invalidate(NAS_LC_EXPLICIT_INVALID);lifecycle_lab::purge_blob();}throw;}
 if(generation)lifecycle_lab::after_factory(type,engine,generation,captured);
 return engine;
}
extern "C" bool native_lifecycle_instruction(const std::string&,opaque&) asm(BUILD_INSTR);
extern "C" bool native_lifecycle_instruction(const std::string&text,opaque&instruction){
 auto original=(builder)dlsym(RTLD_NEXT,BUILD_INSTR);if(!original)return false;
 Dl_info origin{},sdk{};
 bool sdk_internal=dladdr(__builtin_return_address(0),&origin)&&dladdr((void*)original,&sdk)&&
  origin.dli_fbase==sdk.dli_fbase&&sdk.dli_fname&&strstr(sdk.dli_fname,"libaivs_sdk");
 return dispatch_instruction(text,instruction,sdk_internal);
}

/* The real return declarations are not established by mangling/restore.
 * Do NOT manufacture void wrappers. Transparent named tail thunks preserve
 * every incoming argument and let SDK scalar/ref/VFP returns reach the caller
 * directly, with the original LR/stack. No destructor runs after the SDK call.
 * The exact stock caller ABI establishes this in r0/rdi, not aggregate sret.
 */
const char*const lifecycle_put_symbols[]={
 "_ZN4aivs10AivsConfig9putStringERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_",
 "_ZN4aivs10AivsConfig9putStringERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERS6_",
 "_ZN4aivs10AivsConfig10putBooleanERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEb",
 "_ZN4aivs10AivsConfig10putIntegerERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEi",
 "_ZN4aivs10AivsConfig7putLongERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEx",
 "_ZN4aivs10AivsConfig9putDoubleERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEd",
 "_ZN4aivs10AivsConfig8putFloatERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEf",
 "_ZN4aivs10AivsConfig7putByteERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEh",
 "_ZN4aivs10AivsConfig13putByteVectorERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt6vectorIhSaIhEE",
 "_ZN4aivs10AivsConfig15putStringVectorERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt6vectorIS6_SaIS6_EE",
 "_ZN4aivs10AivsConfig7putEnumERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEENS_6Common12LocaleRegionE"
#ifdef LX06_LIFECYCLE_HOST_TEST
 ,"lx06_lifecycle_test_wide"
#endif
};
extern "C" __attribute__((visibility("hidden"))) void*lx06_lifecycle_prepare(void*object,unsigned index) noexcept {
 int saved=errno;lifecycle_lab::before_mutation(object);
 void*original=index<sizeof(lifecycle_put_symbols)/sizeof(*lifecycle_put_symbols)?dlsym(RTLD_NEXT,lifecycle_put_symbols[index]):nullptr;
 if(!original)lifecycle_lab::invalidate(NAS_LC_EXPLICIT_INVALID);
 errno=saved;return original;
}
#define LX06_STR2(N) #N
#define LX06_STR(N) LX06_STR2(N)
#ifdef __arm__
#define LX06_PUT_THUNK(ID,SYMBOL) __asm__( \
 ".text\n.thumb\n.p2align 2\n.global " SYMBOL "\n.type " SYMBOL ",%function\n.thumb_func\n" SYMBOL ":\n" \
 "push {r0-r4,lr}\nvpush {d0-d7}\nmov r1,#" LX06_STR(ID) "\nbl lx06_lifecycle_prepare\nmov r12,r0\n" \
 "vpop {d0-d7}\npop {r0-r4,lr}\nbx r12\n.size " SYMBOL ",.-" SYMBOL "\n");
#elif defined(__x86_64__)
#define LX06_PUT_THUNK(ID,SYMBOL) __asm__( \
 ".text\n.p2align 4\n.global " SYMBOL "\n.type " SYMBOL ",@function\n" SYMBOL ":\n" \
 "push %rax\npush %rdi\npush %rsi\npush %rdx\npush %rcx\npush %r8\npush %r9\nsub $128,%rsp\n" \
 "movdqu %xmm0,0(%rsp)\nmovdqu %xmm1,16(%rsp)\nmovdqu %xmm2,32(%rsp)\nmovdqu %xmm3,48(%rsp)\n" \
 "movdqu %xmm4,64(%rsp)\nmovdqu %xmm5,80(%rsp)\nmovdqu %xmm6,96(%rsp)\nmovdqu %xmm7,112(%rsp)\n" \
 "mov $" LX06_STR(ID) ",%esi\ncall lx06_lifecycle_prepare\nmov %rax,%r11\n" \
 "movdqu 0(%rsp),%xmm0\nmovdqu 16(%rsp),%xmm1\nmovdqu 32(%rsp),%xmm2\nmovdqu 48(%rsp),%xmm3\n" \
 "movdqu 64(%rsp),%xmm4\nmovdqu 80(%rsp),%xmm5\nmovdqu 96(%rsp),%xmm6\nmovdqu 112(%rsp),%xmm7\n" \
 "add $128,%rsp\npop %r9\npop %r8\npop %rcx\npop %rdx\npop %rsi\npop %rdi\npop %rax\njmp *%r11\n" \
 ".size " SYMBOL ",.-" SYMBOL "\n");
#else
#error lifecycle tail ABI is implemented only for exact ARM hardfloat and host x86_64
#endif
LX06_PUT_THUNK(0,"_ZN4aivs10AivsConfig9putStringERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_")
LX06_PUT_THUNK(1,"_ZN4aivs10AivsConfig9putStringERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERS6_")
LX06_PUT_THUNK(2,"_ZN4aivs10AivsConfig10putBooleanERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEb")
LX06_PUT_THUNK(3,"_ZN4aivs10AivsConfig10putIntegerERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEi")
LX06_PUT_THUNK(4,"_ZN4aivs10AivsConfig7putLongERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEx")
LX06_PUT_THUNK(5,"_ZN4aivs10AivsConfig9putDoubleERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEd")
LX06_PUT_THUNK(6,"_ZN4aivs10AivsConfig8putFloatERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEf")
LX06_PUT_THUNK(7,"_ZN4aivs10AivsConfig7putByteERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEh")
LX06_PUT_THUNK(8,"_ZN4aivs10AivsConfig13putByteVectorERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt6vectorIhSaIhEE")
LX06_PUT_THUNK(9,"_ZN4aivs10AivsConfig15putStringVectorERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt6vectorIS6_SaIS6_EE")
LX06_PUT_THUNK(10,"_ZN4aivs10AivsConfig7putEnumERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEENS_6Common12LocaleRegionE")
#ifdef LX06_LIFECYCLE_HOST_TEST
LX06_PUT_THUNK(11,"lx06_lifecycle_test_wide")
#endif
#undef LX06_PUT_THUNK
#undef LX06_STR
#undef LX06_STR2
