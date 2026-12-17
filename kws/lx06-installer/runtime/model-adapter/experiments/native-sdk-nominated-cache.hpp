/* Research-only explicit compatibility policy for official miio cache dirs.
 *
 * The original native-sdk-capabilities.hpp remains frozen and strict.
 * This facade defaults to disabled reads + Strict. The URL-only worker opts
 * in for one exact directory, /data/miio, and its two fixed cache basenames.
 * Only the nominated final parent's group/other-write check is waived.
 * Every component is opened NOFOLLOW; the final directory must still be root
 * owned, and cache files remain root-owned regular single-link non-writable
 * files with bounded contents and stable before/after file metadata.
 *
 * A writable directory can permit deletion/renaming. These checks cannot
 * authenticate a root-owned replacement or make two separately rotated
 * cache files an atomic pair. Never chmod official files, forward refresh,
 * copy real caches to disk, or export any credential value.
 */
#pragma once
#include "native-sdk-capabilities.hpp"
#include <atomic>

namespace lx06_native_sdk {

enum class CacheDirectoryPolicy { Strict, AllowRootOwnedNominatedMiioDirectory };

struct AuthDiagnostics {
    unsigned token_calls=0,token_success=0,force_refresh_calls=0,state_calls=0;
    int last_state=0;
    unsigned oauth_code_calls=0,expiry_calls=0,authorization_token_calls=0;
    bool cache_reads_enabled=false,nominated_policy_enabled=false;
    bool token_file_ok=false,session_file_ok=false;
    bool parent_exception_used=false,file_policy_rejected=false;
};

namespace nominated_cache_detail {
struct FileChecks {
    bool ok=false,parent_exception_used=false,policy_rejected=false;
};

inline int open_cache(const std::string& path,const std::string& directory,
                      CacheDirectoryPolicy policy,FileChecks& checks) {
    // The exemption is an explicit nominated directory and two fixed names;
    // it is never inferred merely from encountering a writable parent.
    if(path!=directory+"/miio_token"&&path!=directory+"/miio_sessionid") {
        checks.policy_rejected=true;return -1;
    }
    if(path.empty()||path.size()>4096||path[0]!='/'||path.back()=='/'||
       path.find('\0')!=std::string::npos||directory.empty()||directory.back()=='/') {
        checks.policy_rejected=true;return -1;
    }
    capability_detail::Fd parent(open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW));
    if(parent.get()<0)return -1;
    size_t start=1;
    for(;;) {
        const size_t end=path.find('/',start);
        const auto component=path.substr(start,end==std::string::npos?std::string::npos:end-start);
        if(component.empty()||component.size()>255||component=="."||component=="..") {
            checks.policy_rejected=true;return -1;
        }
        if(end==std::string::npos) {
            capability_detail::FileStat st{};
            if(capability_detail::file_stat(parent.get(),st)||!S_ISDIR(st.st_mode)||st.st_uid!=0) {
                checks.policy_rejected=true;return -1;
            }
            if(st.st_mode&0022) {
                if(policy!=CacheDirectoryPolicy::AllowRootOwnedNominatedMiioDirectory||
                   path.substr(0,start-1)!=directory) {
                    checks.policy_rejected=true;return -1;
                }
                checks.parent_exception_used=true;
            }
            const int leaf=openat(parent.get(),component.c_str(),O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
            if(leaf<0&&(errno==ELOOP||errno==ENOTDIR))checks.policy_rejected=true;
            return leaf;
        }
        const int next=openat(parent.get(),component.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
        if(next<0){if(errno==ELOOP||errno==ENOTDIR)checks.policy_rejected=true;return -1;}
        parent.replace(next);start=end+1;
    }
}

inline bool read_cache(const std::string& path,const std::string& directory,
                       CacheDirectoryPolicy policy,std::string& out,FileChecks& checks) {
    capability_detail::Fd fd(open_cache(path,directory,policy,checks));
    if(fd.get()<0)return false;
    capability_detail::FileStat before{},after{};
    if(capability_detail::file_stat(fd.get(),before)||!capability_detail::safe_file(before,0)) {
        checks.policy_rejected=true;return false;
    }
    capability_detail::Buffer buffer;size_t used=0;
    while(used<sizeof(buffer.data)) {
        const ssize_t n=read(fd.get(),buffer.data+used,sizeof(buffer.data)-used);
        if(n<0){if(errno==EINTR)continue;return false;}
        if(!n)break;
        used+=static_cast<size_t>(n);
    }
    if(used>256||capability_detail::file_stat(fd.get(),after)||!capability_detail::safe_file(after,0)||
       before.st_dev!=after.st_dev||before.st_ino!=after.st_ino||before.st_size!=after.st_size||
       after.st_size!=static_cast<off_t>(used)||before.st_mtim.tv_sec!=after.st_mtim.tv_sec||
       before.st_mtim.tv_nsec!=after.st_mtim.tv_nsec||before.st_ctim.tv_sec!=after.st_ctim.tv_sec||
       before.st_ctim.tv_nsec!=after.st_ctim.tv_nsec) {
        checks.policy_rejected=true;return false;
    }
    while(used&&(buffer.data[used-1]=='\n'||buffer.data[used-1]=='\r'))--used;
    if(!used){checks.policy_rejected=true;return false;}
    for(size_t i=0;i<used;++i) {
        const unsigned char c=static_cast<unsigned char>(buffer.data[i]);
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||
             c=='.'||c=='_'||c=='~'||c=='+'||c=='/'||c=='-'||c=='=')) {
            checks.policy_rejected=true;return false;
        }
    }
    capability_detail::Secret staged;staged.value.assign(buffer.data,used);
    out.swap(staged.value);checks.ok=true;return true;
}
} // namespace nominated_cache_detail

class NominatedCacheMiioAuth final:public Capability {
    const std::string name_,directory_;
    const bool reads_enabled_;
    const CacheDirectoryPolicy policy_;
    std::atomic<unsigned> token_calls_{0},token_success_{0},force_calls_{0},state_calls_{0};
    std::atomic<int> last_state_{0};
    std::atomic<unsigned> oauth_calls_{0},expiry_calls_{0},authorization_calls_{0};
    mutable std::mutex checks_mutex_;
    nominated_cache_detail::FileChecks token_checks_,session_checks_;
    void record(const nominated_cache_detail::FileChecks& token,
                const nominated_cache_detail::FileChecks& session) {
        std::lock_guard<std::mutex> lock(checks_mutex_);token_checks_=token;session_checks_=session;
    }
public:
    // directory is caller-nominated, not a path supplied by an untrusted
    // snapshot/CLI. The production-shaped probe supplies exactly /data/miio;
    // synthetic fixtures nominate their isolated temporary directory.
    explicit NominatedCacheMiioAuth(std::string sdk_name,bool enable_reads=false,
        CacheDirectoryPolicy policy=CacheDirectoryPolicy::Strict,std::string directory="/data/miio")
        :name_(std::move(sdk_name)),directory_(std::move(directory)),reads_enabled_(enable_reads),policy_(policy){}
    const std::string& getName()const noexcept override{return name_;}
    virtual void onAuthStateChanged(int state) noexcept{++state_calls_;last_state_=state;}
    virtual std::string onGetOAuthCode(){++oauth_calls_;return {};}
    virtual bool onGetToken(int,bool force_refresh,std::string& out) noexcept {
        ++token_calls_;if(force_refresh)++force_calls_;
        if(!reads_enabled_)return false;
        nominated_cache_detail::FileChecks token_checks,session_checks;
        try {
            capability_detail::Secret token,session,assembled;
            const bool token_ok=nominated_cache_detail::read_cache(directory_+"/miio_token",directory_,policy_,token.value,token_checks);
            const bool session_ok=token_ok&&nominated_cache_detail::read_cache(directory_+"/miio_sessionid",directory_,policy_,session.value,session_checks);
            record(token_checks,session_checks);
            if(!token_ok||!session_ok)return false;
            assembled.value="session_id:";assembled.value+=session.value;
            assembled.value+=",token:";assembled.value+=token.value;
            out.swap(assembled.value);++token_success_;return true;
        } catch(...) {
            token_checks.policy_rejected=true;
            try{record(token_checks,session_checks);}catch(...){}
            return false;
        }
    }
    virtual std::int64_t onGetExpireAt()noexcept{++expiry_calls_;return 0;}
    virtual std::shared_ptr<void> onGetAuthorizationTokens(){++authorization_calls_;return {};}
    AuthDiagnostics diagnostics()const {
        AuthDiagnostics out;
        out.token_calls=token_calls_.load();out.token_success=token_success_.load();
        out.force_refresh_calls=force_calls_.load();out.state_calls=state_calls_.load();
        out.last_state=last_state_.load();out.oauth_code_calls=oauth_calls_.load();
        out.expiry_calls=expiry_calls_.load();out.authorization_token_calls=authorization_calls_.load();
        out.cache_reads_enabled=reads_enabled_;
        out.nominated_policy_enabled=policy_==CacheDirectoryPolicy::AllowRootOwnedNominatedMiioDirectory;
        std::lock_guard<std::mutex> lock(checks_mutex_);
        out.token_file_ok=token_checks_.ok;out.session_file_ok=session_checks_.ok;
        out.parent_exception_used=token_checks_.parent_exception_used||session_checks_.parent_exception_used;
        out.file_policy_rejected=token_checks_.policy_rejected||session_checks_.policy_rejected;
        return out;
    }
};
} // namespace lx06_native_sdk
