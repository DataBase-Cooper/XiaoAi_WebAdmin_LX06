/* Real SDK config-copy selftest using synthetic settings only.
 * No Engine, device files, credentials, sockets or cloud operations.
 * Unknown AivsConfig destruction is intentionally left to process exit.
 */
#define _GNU_SOURCE 1
#ifdef __arm__
#define __libc_single_threaded lx06_snapshot_single_threaded
#endif
#include <memory>
#ifdef __arm__
#undef __libc_single_threaded
extern "C" { __attribute__((visibility("hidden"))) char lx06_snapshot_single_threaded=0; }
#endif
#include "native-config-snapshot.hpp"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <unistd.h>

using namespace lx06_native_config;
#ifdef __arm__
static_assert(sizeof(std::string)==24,"stock ARM C++11 string ABI");
static_assert(sizeof(std::vector<unsigned char>)==12,"stock ARM vector ABI");
#endif

static void require(bool ok,const char* stage) {
    if(!ok){fprintf(stderr,"config-snapshot-selftest: %s\n",stage);_exit(1);}
}

int main(int argc,char** argv) {
    if(argc!=2)return 2;
    void* sdk=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);require(sdk,"load exact SDK");
    ConfigSnapshot io(sdk);require(io.ready(),"named config interface");
    using Constructor=void (*)(void*);
    auto ctor=reinterpret_cast<Constructor>(dlsym(sdk,kConfigCtor));require(ctor,"public constructor");
    // The object span is independently established by the exact original
    // allocator/disposal audit; guards also catch constructor/put overrun.
    auto a=new unsigned char[80],b=new unsigned char[80];
    memset(a,0xa5,80);memset(b,0xa5,80);ctor(a+16);ctor(b+16);
    std::set<std::string> keys;
    for(const char* symbol:kConfigPublicStrings) {
        auto value=static_cast<const std::string*>(dlsym(sdk,symbol));
        if(value&&!value->empty())keys.insert(*value);
    }
    require(keys.size()>=9,"public fixture keys");
    Json::Value fixture(Json::arrayValue);auto at=keys.begin();
    auto add=[&](const char* type,const Json::Value& value){
        Json::Value item(Json::objectValue);item["key"]=*at++;item["type"]=type;item["value"]=value;fixture.append(item);
    };
    add("string",Json::Value("纯离线配置，无设备凭据。"));add("bool",true);add("int",123);
    add("long",Json::Value(Json::Int64(5000000000LL)));add("real",1.25);add("float",0.5);add("byte",123);
    Json::Value bytes(Json::arrayValue);bytes.append(0);bytes.append(1);bytes.append(255);add("bytes",bytes);
    Json::Value strings(Json::arrayValue);strings.append("中文");strings.append("fixture");add("strings",strings);
    require(io.restore(a+16,fixture),"typed fixture put");
    Json::Value first;require(io.capture(a+16,first),"public-key getter snapshot");
    for(const auto& expected:fixture) {
        bool found=false;
        for(const auto& actual:first)if(actual["key"]==expected["key"]) {
            require(actual["type"]==expected["type"],"native value type preserved");
            // JsonCpp may represent a positive integer as intValue or
            // uintValue; canonical JSON preserves the exact decimal integer
            // without converting through double (including large DID-like values).
            Json::FastWriter writer;
            require(writer.write(actual["value"])==writer.write(expected["value"]),"typed value preserved");found=true;
        }
        require(found,"fixture key captured");
    }
    require(io.restore(b+16,first),"independent config reconstruction");
    Json::Value second;require(io.capture(b+16,second)&&first==second,"second object roundtrip");
    unsigned rejected=0;
    auto reject=[&](const Json::Value& invalid){
        require(!io.restore(b+16,invalid),"reject malformed snapshot");
        Json::Value after;require(io.capture(b+16,after)&&after==second,"validation leaves independent object unchanged");rejected++;
    };
    auto bad=fixture;bad.append(fixture[0]);reject(bad);
    bad=fixture;bad[0]["key"]="not.a.public.sdk.key";reject(bad);
    bad=fixture;bad[0]["type"]="unknown";reject(bad);
    bad=fixture;bad[0]["value"]=std::string(8193,'x');reject(bad);
    bad=fixture;bad[7]["value"][2]=256;reject(bad);
    bad=fixture;bad[1]["value"]="true";reject(bad);
    bad=fixture;bad[6]["value"]=256;reject(bad);
    bad=fixture;bad[5]["value"]=1e300;reject(bad);
    bad=fixture;bad[0]["value"]=std::string(8192,'\1');bad[1]["type"]="string";bad[1]["value"]=std::string(8192,'\1');reject(bad);
    for(unsigned i=0;i<16;i++)require(a[i]==0xa5&&b[i]==0xa5&&a[64+i]==0xa5&&b[64+i]==0xa5,"object span guards");
    printf("{\"public_keys\":%zu,\"captured_keys\":%u,\"synthetic_types\":9,\"invalid_snapshots_rejected\":%u,"
           "\"roundtrip\":true,\"guards\":true,\"engine_created\":false,\"credential_reads\":false}\n",
           io.public_key_count(),first.size(),rejected);
    fflush(stdout);_exit(0);
}
