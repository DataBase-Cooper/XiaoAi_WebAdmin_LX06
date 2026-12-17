/* Synthetic local fixtures only: no SDK, Engine, real identity or network.
 * Raw vtable calls check the declared research prefix shape on this build;
 * host success is NOT evidence that the real ARM SDK accepts the facade.
 */
#ifdef __arm__
#define __libc_single_threaded lx06_capability_single_threaded
#endif
#include "native-sdk-capabilities.hpp"
#ifdef __arm__
#undef __libc_single_threaded
extern "C" {__attribute__((visibility("hidden"))) char lx06_capability_single_threaded=0;}
static_assert(sizeof(std::string)==24,"Unexpected ARM C++11 string ABI");
static_assert(sizeof(std::shared_ptr<void>)==8,"Unexpected ARM shared_ptr ABI");
#endif
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <thread>
#include <vector>

using namespace lx06_native_sdk;
namespace {
unsigned checks=0;
void require(bool ok,const char* stage) {
    ++checks;
    if(!ok){fprintf(stderr,"capability-fixture: %s\n",stage);throw std::runtime_error(stage);}
}
struct Fixture {
    std::string directory,token,session;
    Fixture() {
        char pattern[]="/tmp/lx06-capability-fixture.XXXXXX";
        auto p=mkdtemp(pattern);if(!p)throw std::runtime_error("fixture directory");
        directory=p;token=directory+"/token";session=directory+"/session";
        reset();
    }
    ~Fixture(){
        unlink((directory+"/alias").c_str());unlink((directory+"/linked").c_str());
        unlink(token.c_str());rmdir(token.c_str());unlink(session.c_str());rmdir(directory.c_str());
    }
    void write(const std::string& path,const std::string& value) {
        int fd=open(path.c_str(),O_CREAT|O_TRUNC|O_WRONLY|O_CLOEXEC|O_NOFOLLOW,0600);
        require(fd>=0,"create synthetic file");
        size_t done=0;
        while(done<value.size()) {
            auto n=::write(fd,value.data()+done,value.size()-done);
            if(n<0&&errno==EINTR)continue;
            if(n<=0){close(fd);throw std::runtime_error("write fixture");}
            done+=static_cast<size_t>(n);
        }
        require(!close(fd),"close synthetic file");
    }
    void reset(){write(token,"fixture-token-ABC_123\n");write(session,"fixture-session-XYZ\r\n");}
};
void** slots(Capability* value){return *reinterpret_cast<void***>(value);}
void auth_shape_and_cache() {
    Fixture fixture;
    ReadOnlyMiioAuth auth("fixture.auth",fixture.token,fixture.session,geteuid());
    auto v=slots(&auth);
    require(v[0]&&v[1]&&v[2]&&v[1]!=v[2],"auth name/destructor prefix");
    using Name=const std::string& (*)(const void*);
    require(reinterpret_cast<Name>(v[0])(&auth)=="fixture.auth","auth slot 0 name");
    reinterpret_cast<void (*)(void*,int)>(v[3])(&auth,3);
    require(reinterpret_cast<std::string (*)(void*)>(v[4])(&auth).empty(),"auth slot 4 empty oauth code");
    using Token=bool (*)(void*,int,bool,std::string&);
    std::string out="unchanged";
    require(reinterpret_cast<Token>(v[5])(&auth,3,false,out),"auth slot 5 cached token");
    require(out=="session_id:fixture-session-XYZ,token:fixture-token-ABC_123","original auth format");
    const auto first=out;
    require(reinterpret_cast<Token>(v[5])(&auth,-1,true,out)&&out==first,"force flag remains read only");
    require(reinterpret_cast<std::int64_t (*)(void*)>(v[6])(&auth)==0,"auth slot 6 expiry");
    require(!reinterpret_cast<std::shared_ptr<void> (*)(void*)>(v[7])(&auth),"auth slot 7 opaque empty tokens");
    ReadOnlyMiioAuth disabled("fixture.auth");out="unchanged";
    require(!disabled.onGetToken(3,true,out)&&out=="unchanged","disabled auth no file IO");
    std::shared_ptr<Capability> normal=std::make_shared<ReadOnlyMiioAuth>("fixture.auth");
    require(normal->getName()=="fixture.auth"&&normal.use_count()==1,"ordinary auth shared_ptr owner");
    normal.reset();

    auto reject=[&](ReadOnlyMiioAuth& reader,const char* stage) {
        out="unchanged";require(!reader.onGetToken(3,false,out)&&out=="unchanged",stage);
    };
    require(!unlink(fixture.token.c_str()),"remove synthetic token");reject(auth,"missing token leaves output unchanged");fixture.reset();
    require(!unlink(fixture.session.c_str()),"remove synthetic session");reject(auth,"missing session leaves output unchanged");fixture.reset();
    require(!unlink(fixture.token.c_str())&&!symlink(fixture.session.c_str(),fixture.token.c_str()),"create synthetic leaf symlink");
    reject(auth,"leaf symlink rejected");require(!unlink(fixture.token.c_str()),"remove leaf symlink");fixture.reset();
    const auto alias=fixture.directory+"/alias";
    require(!symlink(fixture.directory.c_str(),alias.c_str()),"create synthetic parent symlink");
    ReadOnlyMiioAuth parent_alias("fixture.auth",alias+"/token",fixture.session,geteuid());reject(parent_alias,"parent symlink rejected");
    require(!unlink(alias.c_str()),"remove parent symlink");
    const auto linked=fixture.directory+"/linked";
    require(!link(fixture.token.c_str(),linked.c_str()),"create synthetic hardlink");reject(auth,"hardlink rejected");
    require(!unlink(linked.c_str()),"remove synthetic hardlink");
    require(!chmod(fixture.token.c_str(),0666),"set unsafe file mode");reject(auth,"writable cache rejected");
    require(!chmod(fixture.token.c_str(),0644),"set original-compatible file mode");
    require(auth.onGetToken(3,false,out),"nonwritable original 0644 cache supported");
    require(!chmod(fixture.token.c_str(),0600),"restore private file mode");
    require(!chmod(fixture.directory.c_str(),0777),"set unsafe immediate parent");reject(auth,"writable parent rejected");
    require(!chmod(fixture.directory.c_str(),0700),"restore private parent");
    ReadOnlyMiioAuth wrong_owner("fixture.auth",fixture.token,fixture.session,static_cast<uid_t>(geteuid()+1));
    reject(wrong_owner,"unexpected file owner rejected");
    require(!unlink(fixture.token.c_str())&&!mkfifo(fixture.token.c_str(),0600),"create synthetic fifo");reject(auth,"fifo rejected without blocking");
    require(!unlink(fixture.token.c_str())&&!mkdir(fixture.token.c_str(),0700),"create synthetic directory file");reject(auth,"nonregular file rejected");
    require(!rmdir(fixture.token.c_str()),"remove synthetic directory");fixture.reset();
    for(const auto& bad:std::vector<std::string>{"",std::string(257,'x'),"has space","line\ninside",std::string("binary\0value",12),"comma,value","colon:value"}) {
        fixture.write(fixture.token,bad);reject(auth,"invalid cache bytes rejected without leaking or overwriting output");
    }
    fixture.reset();
    ReadOnlyMiioAuth relative("fixture.auth","relative-token",fixture.session,geteuid());reject(relative,"relative cache path rejected");
    ReadOnlyMiioAuth parent_dot("fixture.auth",fixture.directory+"/../token",fixture.session,geteuid());reject(parent_dot,"dot component rejected");
    ReadOnlyMiioAuth long_path("fixture.auth","/"+std::string(4096,'a'),fixture.session,geteuid());reject(long_path,"oversized cache path rejected");
    ReadOnlyMiioAuth nul_path("fixture.auth",fixture.token+std::string("\0suffix",7),fixture.session,geteuid());reject(nul_path,"nul cache path rejected");
}
void storage_shape_and_bounds() {
    auto owned=std::make_shared<MemoryStorage>("fixture.storage");std::shared_ptr<Capability> base=owned;
    require(base->getName()=="fixture.storage"&&base.use_count()==2,"ordinary storage shared_ptr owner");
    auto v=slots(base.get());
    require(v[0]&&v[1]&&v[2]&&v[1]!=v[2],"storage name/destructor prefix");
    require(reinterpret_cast<const std::string& (*)(const void*)>(v[0])(base.get())=="fixture.storage","storage slot 0 name");
    using Pair=bool (*)(void*,std::string&,std::string&);
    using Remove=bool (*)(void*,std::string&);
    std::string key="fixture-key",value=std::string("binary\0value",12),out="unchanged";
    require(!reinterpret_cast<Pair>(v[4])(base.get(),key,out)&&out=="unchanged","storage slot 4 missing read preserves output");
    require(reinterpret_cast<Pair>(v[3])(base.get(),key,value),"storage slot 3 write");
    require(reinterpret_cast<Pair>(v[4])(base.get(),key,out)&&out==value,"storage slot 4 binary-safe read");
    require(reinterpret_cast<std::int64_t (*)(void*)>(v[7])(base.get())==static_cast<std::int64_t>(MemoryStorage::kPayloadBytes-key.size()-value.size()),"storage slot 7 available payload");
    require(reinterpret_cast<Remove>(v[5])(base.get(),key),"storage slot 5 remove");
    require(!owned->removeKeyValue(key),"missing removal is false");
    require(reinterpret_cast<bool (*)(void*)>(v[6])(base.get()),"storage slot 6 clear");
    require(owned->getAvailableSpace()==static_cast<std::int64_t>(MemoryStorage::kPayloadBytes),"empty storage full budget");
    key="a";value.assign(MemoryStorage::kPayloadBytes-1,'x');
    require(owned->writeKeyValue(key,value)&&owned->getAvailableSpace()==0,"exact payload limit accepted");
    std::string nextkey="b",small="x";
    require(!owned->writeKeyValue(nextkey,small),"new entry beyond payload rejected");
    auto too_big=value+"x";
    require(!owned->writeKeyValue(key,too_big)&&owned->readKeyValue(key,out)&&out==value,"oversized replacement retains prior value");
    value="";require(owned->writeKeyValue(key,value)&&owned->getAvailableSpace()==static_cast<std::int64_t>(MemoryStorage::kPayloadBytes-1),"replacement reclaims payload");
    require(owned->clearKeyValues(),"clear payload fixture");
    size_t payload=0;
    for(size_t i=0;i<MemoryStorage::kMaximumEntries;++i) {
        key="key-"+std::to_string(i);value="v";payload+=key.size()+value.size();
        require(owned->writeKeyValue(key,value),"entry within count bound");
    }
    require(owned->getAvailableSpace()==static_cast<std::int64_t>(MemoryStorage::kPayloadBytes-payload),"all entries charged exactly");
    key="entry-129";require(!owned->writeKeyValue(key,value),"entry count bound rejected");
    key="key-0";value="new";require(owned->writeKeyValue(key,value),"existing entry update at count limit");
    require(owned->removeKeyValue(key),"remove entry frees count");key="entry-129";require(owned->writeKeyValue(key,value),"freed entry count reused");
    require(owned->clearKeyValues(),"clear entry fixture");
    value="v";
    for(auto invalid:std::vector<std::string>{"",std::string(257,'k'),std::string("nul\0key",7)}) {
        out="unchanged";
        require(!owned->writeKeyValue(invalid,value)&&!owned->readKeyValue(invalid,out)&&out=="unchanged"&&!owned->removeKeyValue(invalid),"invalid keys preserve storage and output");
    }
    key.assign(256,'k');require(owned->writeKeyValue(key,value),"maximum key accepted");
    require(owned->clearKeyValues(),"clear maximum key fixture");
    std::atomic<bool> threads_ok{true};std::vector<std::thread> threads;
    for(unsigned t=0;t<8;++t)threads.emplace_back([&,t]{
        std::string k="thread-"+std::to_string(t),read;
        for(unsigned n=0;n<256;++n) {
            std::string val="value-"+std::to_string(n);
            if(!owned->writeKeyValue(k,val)||!owned->readKeyValue(k,read)||read!=val)threads_ok=false;
        }
    });
    for(auto& thread:threads)thread.join();
    require(threads_ok,"concurrent bounded map operations");
    payload=0;
    for(unsigned t=0;t<8;++t){key="thread-"+std::to_string(t);require(owned->readKeyValue(key,out)&&out=="value-255","concurrent final values");payload+=key.size()+out.size();}
    require(owned->getAvailableSpace()==static_cast<std::int64_t>(MemoryStorage::kPayloadBytes-payload),"concurrent exact accounting");
    require(owned->clearKeyValues()&&owned->getAvailableSpace()==static_cast<std::int64_t>(MemoryStorage::kPayloadBytes),"clear never reads official storage");
}
} // namespace
int main() {
    try {auth_shape_and_cache();storage_shape_and_bounds();}
    catch(...){return 1;}
    printf("{\"checks\":%u,\"auth_storage_slots\":8,\"ram_payload_bytes\":%zu,\"ram_entries\":%zu,"
           "\"synthetic_files_only\":true,\"sdk_loaded\":false,\"engine_created\":false,\"network\":false,\"real_identity_read\":false}\n",
           checks,MemoryStorage::kPayloadBytes,MemoryStorage::kMaximumEntries);
    return 0;
}
