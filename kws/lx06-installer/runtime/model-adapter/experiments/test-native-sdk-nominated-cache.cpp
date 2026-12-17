/* Synthetic nominated-cache fixtures. No SDK, Engine, real miio or network. */
#ifdef __arm__
#define __libc_single_threaded lx06_nominated_fixture_single_threaded
#endif
#include "native-sdk-nominated-cache.hpp"
#ifdef __arm__
#undef __libc_single_threaded
extern "C" {__attribute__((visibility("hidden"))) char lx06_nominated_fixture_single_threaded=0;}
static_assert(sizeof(std::string)==24,"ARM string ABI");
static_assert(sizeof(std::shared_ptr<void>)==8,"ARM shared_ptr ABI");
#endif
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <thread>
#include <vector>

using namespace lx06_native_sdk;
namespace {
unsigned checks=0;
void require(bool passed,const char* name) {
    ++checks;if(!passed){fprintf(stderr,"nominated-fixture: %s\n",name);throw std::runtime_error(name);}
}
struct Fixture {
    std::string directory,token,session;
    Fixture() {
        char pattern[]="/tmp/lx06-nominated-fixture.XXXXXX";
        const char* made=mkdtemp(pattern);if(!made)throw std::runtime_error("mkdtemp");
        directory=made;token=directory+"/miio_token";session=directory+"/miio_sessionid";
        reset();
    }
    ~Fixture() {
        unlink((directory+"/alias").c_str());unlink((directory+"/linked").c_str());
        unlink(token.c_str());rmdir(token.c_str());unlink(session.c_str());rmdir(directory.c_str());
    }
    void write(const std::string& path,const std::string& data) {
        const int fd=open(path.c_str(),O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0644);
        require(fd>=0,"fixture create");size_t offset=0;
        while(offset<data.size()) {
            const ssize_t n=::write(fd,data.data()+offset,data.size()-offset);
            if(n<0&&errno==EINTR)continue;
            if(n<=0){close(fd);throw std::runtime_error("fixture write");}
            offset+=static_cast<size_t>(n);
        }
        require(!close(fd),"fixture close");
    }
    void reset(){write(token,"synthetic-token\n");write(session,"synthetic-session\r\n");}
};
constexpr auto allow=CacheDirectoryPolicy::AllowRootOwnedNominatedMiioDirectory;

void nominated_policy() {
    require(geteuid()==0,"synthetic fixtures require isolated root owner");
    Fixture fixture;
    NominatedCacheMiioAuth auth("fixture.auth",true,allow,fixture.directory);
    NominatedCacheMiioAuth strict("fixture.auth",true,CacheDirectoryPolicy::Strict,fixture.directory);
    NominatedCacheMiioAuth default_disabled("fixture.auth");
    std::string out="unchanged";
    require(!default_disabled.onGetToken(3,true,out)&&out=="unchanged","default disabled no IO");
    auto disabled=default_disabled.diagnostics();
    require(disabled.token_calls==1&&disabled.force_refresh_calls==1&&disabled.token_success==0&&
            !disabled.cache_reads_enabled&&!disabled.nominated_policy_enabled,"default policy strict diagnostics");
    require(!chmod(fixture.directory.c_str(),0777),"fixture official-compatible parent 0777");
    require(!strict.onGetToken(3,false,out)&&out=="unchanged","strict still rejects parent 0777");
    require(strict.diagnostics().file_policy_rejected&&!strict.diagnostics().parent_exception_used,"strict parent failure metadata");
    ReadOnlyMiioAuth frozen("fixture.auth",fixture.token,fixture.session,0);
    require(!frozen.onGetToken(3,false,out)&&out=="unchanged","frozen original strict remains unchanged");
    require(auth.onGetToken(3,false,out)&&out=="session_id:synthetic-session,token:synthetic-token","explicit nominated root parent succeeds");
    auto first=auth.diagnostics();
    require(first.token_calls==1&&first.token_success==1&&first.token_file_ok&&first.session_file_ok&&
            first.parent_exception_used&&!first.file_policy_rejected,"compatible parent metadata");
    require(auth.onGetToken(-1,true,out),"force request only reads existing cache");
    require(auth.diagnostics().force_refresh_calls==1&&auth.diagnostics().token_success==2,"force counts only");
    require(!chmod(fixture.directory.c_str(),0700),"fixture restore private parent");
    require(strict.onGetToken(3,false,out)&&!strict.diagnostics().parent_exception_used,"strict safe parent succeeds");
    require(auth.onGetToken(3,false,out)&&!auth.diagnostics().parent_exception_used,"allow policy does not claim unnecessary waiver");

    auto reject=[&](NominatedCacheMiioAuth& reader,const char* name) {
        out="unchanged";require(!reader.onGetToken(3,false,out)&&out=="unchanged",name);
    };
    require(!unlink(fixture.token.c_str()),"remove token");reject(auth,"missing token rejected");fixture.reset();
    require(!unlink(fixture.session.c_str()),"remove session");reject(auth,"missing session rejected");
    require(auth.diagnostics().token_file_ok&&!auth.diagnostics().session_file_ok,"per-file success diagnostics");fixture.reset();
    require(!unlink(fixture.token.c_str())&&!symlink(fixture.session.c_str(),fixture.token.c_str()),"leaf symlink fixture");
    reject(auth,"leaf NOFOLLOW");require(!unlink(fixture.token.c_str()),"remove symlink");fixture.reset();
    const auto alias=fixture.directory+"/alias";
    require(!symlink(fixture.directory.c_str(),alias.c_str()),"parent alias fixture");
    NominatedCacheMiioAuth aliased("fixture.auth",true,allow,alias);reject(aliased,"component NOFOLLOW");
    require(!unlink(alias.c_str()),"remove alias");
    const auto linked=fixture.directory+"/linked";
    require(!link(fixture.token.c_str(),linked.c_str()),"hardlink fixture");reject(auth,"single link enforced");
    require(!unlink(linked.c_str()),"remove hardlink");
    require(!chmod(fixture.token.c_str(),0666),"writable file fixture");reject(auth,"file write permission not waived");
    require(auth.diagnostics().file_policy_rejected,"unsafe file diagnostics");
    require(!chmod(fixture.token.c_str(),0644),"restore file mode");
    require(!chown(fixture.token.c_str(),65534,65534),"different file owner fixture");reject(auth,"root file owner enforced");
    require(!chown(fixture.token.c_str(),0,0),"restore file owner");
    require(!chown(fixture.directory.c_str(),65534,65534),"different parent owner fixture");reject(auth,"root parent owner enforced");
    require(!chown(fixture.directory.c_str(),0,0),"restore parent owner");
    require(!unlink(fixture.token.c_str())&&!mkfifo(fixture.token.c_str(),0600),"fifo fixture");reject(auth,"fifo rejects without blocking");
    require(!unlink(fixture.token.c_str())&&!mkdir(fixture.token.c_str(),0700),"directory leaf fixture");reject(auth,"regular leaf enforced");
    require(!rmdir(fixture.token.c_str()),"remove directory leaf");fixture.reset();
    for(const auto& bad:std::vector<std::string>{"",std::string(257,'a'),"has space","line\ninside",std::string("binary\0value",12),"comma,value","colon:value"}) {
        fixture.write(fixture.token,bad);reject(auth,"invalid bytes preserve output");
    }
    fixture.reset();
    for(const auto& directory:std::vector<std::string>{"relative",fixture.directory+"/",fixture.directory+"/../x",
            fixture.directory+std::string("\0suffix",7),"/"+std::string(4096,'a')}) {
        NominatedCacheMiioAuth invalid("fixture.auth",true,allow,directory);reject(invalid,"invalid nominated path rejected");
    }
    nominated_cache_detail::FileChecks outside;
    out="unchanged";
    require(!nominated_cache_detail::read_cache(fixture.directory+"/other",fixture.directory,allow,out,outside)&&
            out=="unchanged"&&outside.policy_rejected,"only fixed nominated basenames allowed");

    void** table=*reinterpret_cast<void***>(&auth);
    require(table[0]&&table[1]&&table[2]&&table[1]!=table[2],"normal name/destructor prefix");
    require(reinterpret_cast<const std::string& (*)(const void*)>(table[0])(&auth)=="fixture.auth","slot0 name");
    reinterpret_cast<void (*)(void*,int)>(table[3])(&auth,7);
    require(reinterpret_cast<std::string (*)(void*)>(table[4])(&auth).empty(),"slot4 empty oauth");
    require(reinterpret_cast<bool (*)(void*,int,bool,std::string&)>(table[5])(&auth,3,false,out),"slot5 token ABI");
    require(reinterpret_cast<std::int64_t (*)(void*)>(table[6])(&auth)==0,"slot6 expiry ABI");
    require(!reinterpret_cast<std::shared_ptr<void> (*)(void*)>(table[7])(&auth),"slot7 empty tokens ABI");
    auto diag=auth.diagnostics();
    require(diag.state_calls==1&&diag.last_state==7&&diag.oauth_code_calls==1&&diag.expiry_calls==1&&
            diag.authorization_token_calls==1,"callback diagnostics ABI counters");

    std::atomic<bool> parallel_ok{true};std::vector<std::thread> threads;
    const auto initial=auth.diagnostics().token_calls;
    for(unsigned t=0;t<4;++t)threads.emplace_back([&]{for(unsigned n=0;n<16;++n) {
        std::string result;if(!auth.onGetToken(3,false,result)||result!="session_id:synthetic-session,token:synthetic-token")parallel_ok=false;
    }});
    for(auto& thread:threads)thread.join();
    require(parallel_ok&&auth.diagnostics().token_calls==initial+64,"concurrent read-only counters/cache");
}
} // namespace
int main() {
    try{nominated_policy();}catch(...){return 1;}
    printf("{\"checks\":%u,\"synthetic_files_only\":true,\"sdk_loaded\":false,\"engine_created\":false,"
           "\"network\":false,\"real_identity_read\":false,\"old_header_changed\":false}\n",checks);
    return 0;
}
