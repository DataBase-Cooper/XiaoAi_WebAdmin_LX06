/* Research ABI facades, NOT recovered official SDK declarations.
 *
 * The audited SDK uses this eight-slot Capability prefix for Auth/Storage.
 * These are ordinary C++ objects with their own RTTI and shared_ptr control
 * blocks: never copy an official vptr/object, synthesize RTTI, or reinterpret
 * its private storage. Caller supplies the SDK-resolved NAME string.
 *
 * No SDK, Engine, network, logger, ubus, original Auth callback or official
 * Storage is referenced here. Empty credential paths disable Auth file IO.
 * Nonempty paths mean explicitly nominated local cache files, read only;
 * force-refresh requests deliberately do not refresh anything. Token contents
 * must remain inside the root-owned worker and must never be logged/exported.
 */
#pragma once
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <fcntl.h>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>
#include <utility>

namespace lx06_native_sdk {

// Declaration order is intentional: name, complete/deleting destructors.
class Capability {
public:
    virtual const std::string& getName() const noexcept=0;
    virtual ~Capability()=default;
};

namespace capability_detail {
#if defined(__arm__) && defined(__GLIBC__)
using FileStat=struct stat64;
extern "C" int __fxstat64(int,int,struct stat64*);
inline int file_stat(int fd,FileStat& value)noexcept{return __fxstat64(3,fd,&value);}
#else
using FileStat=struct stat;
inline int file_stat(int fd,FileStat& value)noexcept{return fstat(fd,&value);}
#endif
inline void wipe(std::string& value) noexcept {
    if(!value.empty()) {
        volatile char* p=&value[0];
        for(size_t i=0;i<value.size();++i)p[i]=0;
    }
    value.clear();
}
struct Secret {
    std::string value;
    ~Secret(){wipe(value);}
};
struct Buffer {
    char data[257]{};
    ~Buffer(){volatile char* p=data;for(size_t i=0;i<sizeof(data);++i)p[i]=0;}
};
class Fd {
    int value_;
public:
    explicit Fd(int value=-1) noexcept:value_(value){}
    ~Fd(){if(value_>=0)close(value_);}
    Fd(const Fd&)=delete;
    Fd& operator=(const Fd&)=delete;
    int get()const noexcept{return value_;}
    void replace(int value)noexcept{if(value_>=0)close(value_);value_=value;}
};
inline bool safe_parent(int fd,uid_t owner) noexcept {
    FileStat st{};
    return !file_stat(fd,st)&&S_ISDIR(st.st_mode)&&st.st_uid==owner&&!(st.st_mode&0022);
}
inline int open_nominated_file(const std::string& path,uid_t owner) {
    if(path.empty()||path.size()>4096||path[0]!='/'||path.back()=='/'||path.find('\0')!=std::string::npos)return -1;
    Fd directory(open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC));
    if(directory.get()<0)return -1;
    size_t start=1;
    for(;;) {
        size_t end=path.find('/',start);
        auto part=path.substr(start,end==std::string::npos?std::string::npos:end-start);
        if(part.empty()||part.size()>255||part=="."||part=="..")return -1;
        if(end==std::string::npos) {
            if(!safe_parent(directory.get(),owner))return -1;
            return openat(directory.get(),part.c_str(),O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
        }
        int next=openat(directory.get(),part.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
        if(next<0)return -1;
        directory.replace(next);start=end+1;
    }
}
inline bool safe_file(const FileStat& st,uid_t owner) noexcept {
    // Existing official caches may be 0644. Do not chmod or require changing
    // them; require a regular singly-linked owner-controlled non-writable file.
    return S_ISREG(st.st_mode)&&st.st_uid==owner&&st.st_nlink==1&&!(st.st_mode&0022)&&st.st_size>0&&st.st_size<=256;
}
inline bool read_component(const std::string& path,uid_t owner,std::string& out) {
    Fd fd(open_nominated_file(path,owner));
    if(fd.get()<0)return false;
    FileStat before{},after{};
    if(file_stat(fd.get(),before)||!safe_file(before,owner))return false;
    Buffer buffer;size_t used=0;
    while(used<sizeof(buffer.data)) {
        ssize_t n=read(fd.get(),buffer.data+used,sizeof(buffer.data)-used);
        if(n<0){if(errno==EINTR)continue;return false;}
        if(!n)break;
        used+=static_cast<size_t>(n);
    }
    if(used>256||file_stat(fd.get(),after)||!safe_file(after,owner)||before.st_dev!=after.st_dev||
       before.st_ino!=after.st_ino||before.st_size!=after.st_size||after.st_size!=static_cast<off_t>(used)||
       before.st_mtim.tv_sec!=after.st_mtim.tv_sec||before.st_mtim.tv_nsec!=after.st_mtim.tv_nsec||
       before.st_ctim.tv_sec!=after.st_ctim.tv_sec||before.st_ctim.tv_nsec!=after.st_ctim.tv_nsec)return false;
    while(used&&(buffer.data[used-1]=='\n'||buffer.data[used-1]=='\r'))--used;
    if(!used)return false;
    for(size_t i=0;i<used;++i) {
        unsigned char c=static_cast<unsigned char>(buffer.data[i]);
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||
             c=='.'||c=='_'||c=='~'||c=='+'||c=='/'||c=='-'||c=='='))return false;
    }
    Secret staged;staged.value.assign(buffer.data,used);out.swap(staged.value);return true;
}
} // namespace capability_detail

class ReadOnlyMiioAuth final:public Capability {
    const std::string name_,token_path_,session_path_;
    const uid_t owner_;
public:
    explicit ReadOnlyMiioAuth(std::string sdk_name,std::string token_path={},std::string session_path={},uid_t expected_owner=0)
        :name_(std::move(sdk_name)),token_path_(std::move(token_path)),session_path_(std::move(session_path)),owner_(expected_owner){}
    const std::string& getName()const noexcept override{return name_;}
    // Slots 3..7. No state callback is forwarded to official global objects.
    virtual void onAuthStateChanged(int) noexcept{}
    virtual std::string onGetOAuthCode(){return {};}
    virtual bool onGetToken(int,bool,std::string& out) noexcept {
        if(token_path_.empty()||session_path_.empty())return false;
        try {
            capability_detail::Secret token,session,assembled;
            if(!capability_detail::read_component(token_path_,owner_,token.value)||
               !capability_detail::read_component(session_path_,owner_,session.value))return false;
            assembled.value="session_id:";assembled.value+=session.value;
            assembled.value+=",token:";assembled.value+=token.value;
            out.swap(assembled.value);return true;
        } catch(...) {return false;}
    }
    virtual std::int64_t onGetExpireAt()noexcept{return 0;}
    virtual std::shared_ptr<void> onGetAuthorizationTokens(){return {};}
};

class MemoryStorage final:public Capability {
    const std::string name_;
    std::map<std::string,std::string> values_;
    std::mutex mutex_;
    size_t payload_=0;
    static bool valid_key(const std::string& key)noexcept {
        return !key.empty()&&key.size()<=kMaximumKeyBytes&&key.find('\0')==std::string::npos;
    }
    void clear_locked()noexcept {
        for(auto& item:values_)capability_detail::wipe(item.second);
        values_.clear();payload_=0;
    }
public:
    static constexpr size_t kPayloadBytes=128*1024,kMaximumEntries=128,kMaximumKeyBytes=256;
    explicit MemoryStorage(std::string sdk_name):name_(std::move(sdk_name)){}
    ~MemoryStorage()override{clear_locked();} // Caller releases only after callbacks have stopped.
    const std::string& getName()const noexcept override{return name_;}
    // Slots 3..7. No read-through, disk persistence or global storage fallback.
    virtual bool writeKeyValue(std::string& key,std::string& value) noexcept {
        if(!valid_key(key)||value.size()>kPayloadBytes)return false;
        try {
            std::lock_guard<std::mutex> lock(mutex_);
            auto it=values_.find(key);
            size_t previous=it==values_.end()?0:it->first.size()+it->second.size();
            size_t next=key.size()+value.size();
            if(next>kPayloadBytes-(payload_-previous)||(it==values_.end()&&values_.size()>=kMaximumEntries))return false;
            capability_detail::Secret staged;staged.value=value;
            if(it==values_.end())values_.emplace(key,std::move(staged.value));
            else it->second.swap(staged.value);
            payload_=payload_-previous+next;return true;
        } catch(...) {return false;}
    }
    virtual bool readKeyValue(std::string& key,std::string& out) noexcept {
        if(!valid_key(key))return false;
        try {
            std::lock_guard<std::mutex> lock(mutex_);
            auto it=values_.find(key);if(it==values_.end())return false;
            capability_detail::Secret staged;staged.value=it->second;out.swap(staged.value);return true;
        } catch(...) {return false;}
    }
    virtual bool removeKeyValue(std::string& key) noexcept {
        if(!valid_key(key))return false;
        try {
            std::lock_guard<std::mutex> lock(mutex_);
            auto it=values_.find(key);if(it==values_.end())return false;
            payload_-=it->first.size()+it->second.size();capability_detail::wipe(it->second);values_.erase(it);return true;
        } catch(...) {return false;}
    }
    virtual bool clearKeyValues() noexcept {
        try {std::lock_guard<std::mutex> lock(mutex_);clear_locked();return true;}catch(...){return false;}
    }
    virtual std::int64_t getAvailableSpace() noexcept {
        try {std::lock_guard<std::mutex> lock(mutex_);return static_cast<std::int64_t>(kPayloadBytes-payload_);}catch(...){return 0;}
    }
    MemoryStorage(const MemoryStorage&)=delete;
    MemoryStorage& operator=(const MemoryStorage&)=delete;
};
} // namespace lx06_native_sdk
