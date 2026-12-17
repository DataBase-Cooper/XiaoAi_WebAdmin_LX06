/* Offline-audited helper for a future standalone SDK process.
 * This file does not create/start an Engine, read credentials, open IPC, or
 * mutate an official config. The caller supplies an identity-checked SDK and
 * an already valid config object. Public named methods perform all access;
 * private map offsets and fixed code addresses are never used.
 * A snapshot may contain device/application settings: transport it only over
 * protected local IPC, never log or export its contents.
 */
#pragma once
#include <json/json.h>
#include <dlfcn.h>
#include <cmath>
#include <cstdint>
#include <set>
#include <string>
#include <vector>
#include "native-config-symbols.hpp"

namespace lx06_native_config {
class ConfigSnapshot {
    void* sdk_;
    std::set<std::string> keys_;
    static constexpr size_t kBudget=64*1024;
    static constexpr size_t kMaxWire=64*1024;
    static bool text(const std::string& s,size_t limit) {
        return s.size()<=limit && s.find('\0')==std::string::npos;
    }
    template<class T> bool get(const char* symbol,void* object,const std::string& key,T& value) const {
        using Fn=bool (*)(void*,const std::string&,T&);
        auto fn=reinterpret_cast<Fn>(dlsym(sdk_,symbol));
        return fn && fn(object,key,value);
    }
    template<class T> bool put(const char* symbol,void* object,const std::string& key,T value) const {
        // The SDK put methods have ordinary scalar/void return ABI; the
        // return is deliberately ignored. No aggregate result is fabricated.
        using Fn=void (*)(void*,const std::string&,T);
        auto fn=reinterpret_cast<Fn>(dlsym(sdk_,symbol));
        if(!fn)return false;
        fn(object,key,value);return true;
    }
    bool put_string(void* object,const std::string& key,const std::string& value) const {
        using Fn=void (*)(void*,const std::string&,const std::string&);
        auto fn=reinterpret_cast<Fn>(dlsym(sdk_,kPutString));
        if(!fn)return false;
        fn(object,key,value);return true;
    }
    template<class T> bool put_vector(const char* symbol,void* object,const std::string& key,std::vector<T>& value) const {
        using Fn=void (*)(void*,const std::string&,std::vector<T>&);
        auto fn=reinterpret_cast<Fn>(dlsym(sdk_,symbol));
        if(!fn)return false;
        fn(object,key,value);return true;
    }
    static bool charge(size_t& bytes,size_t n) {
        if(n>kBudget-bytes)return false;
        bytes+=n;return true;
    }
    static bool wire_fits(const Json::Value& records) {
        // Logical bytes alone miss JSON escaping and per-element overhead.
        // Peak temporary serialization is itself bounded by logical limits;
        // never deliver/apply a snapshot exceeding the protected IPC budget.
        Json::FastWriter writer;
        return writer.write(records).size()<=kMaxWire;
    }
public:
    explicit ConfigSnapshot(void* checked_sdk):sdk_(checked_sdk) {
        for(const char* symbol:kConfigPublicStrings) {
            auto key=static_cast<const std::string*>(dlsym(sdk_,symbol));
            if(key && !key->empty() && text(*key,128))keys_.insert(*key);
        }
    }
    bool ready() const {
        if(keys_.empty() || keys_.size()>256 || !dlsym(sdk_,kConfigCtor))return false;
        const char* methods[]={kGetString,kGetBoolean,kGetInteger,kGetLong,kGetDouble,kGetFloat,
            kGetByte,kGetByteVector,kGetStringVector,kPutString,kPutBoolean,kPutInteger,
            kPutLong,kPutDouble,kPutFloat,kPutByte,kPutByteVector,kPutStringVector};
        for(auto symbol:methods)if(!dlsym(sdk_,symbol))return false;
        return true;
    }
    size_t public_key_count() const {return keys_.size();}
    bool capture(void* object,Json::Value& output) const {
        if(!object || !ready())return false;
        Json::Value records(Json::arrayValue);size_t bytes=0;
        for(const auto& key:keys_) {
            Json::Value item(Json::objectValue),value;const char* type=nullptr;
            std::string s;bool b=false;int i=0;long long l=0;double real=0;float f=0;unsigned char byte=0;
            std::vector<unsigned char> binary;std::vector<std::string> strings;
            if(get(kGetString,object,key,s)) {
                if(!text(s,8192)||!charge(bytes,s.size()))return false;
                type="string";value=s;
            } else if(get(kGetBoolean,object,key,b)) {type="bool";value=b;}
            else if(get(kGetInteger,object,key,i)) {type="int";value=i;}
            else if(get(kGetLong,object,key,l)) {type="long";value=Json::Int64(l);}
            else if(get(kGetDouble,object,key,real)) {
                if(!std::isfinite(real))return false;
                type="real";value=real;
            } else if(get(kGetFloat,object,key,f)) {
                if(!std::isfinite(f))return false;
                type="float";value=double(f);
            } else if(get(kGetByte,object,key,byte)) {
                type="byte";value=Json::UInt(byte);
            } else if(get(kGetByteVector,object,key,binary)) {
                if(binary.size()>1024 || !charge(bytes,binary.size()*4+2))return false;
                type="bytes";value=Json::Value(Json::arrayValue);
                for(auto v:binary)value.append(Json::UInt(v));
            } else if(get(kGetStringVector,object,key,strings)) {
                if(strings.size()>1024)return false;
                type="strings";value=Json::Value(Json::arrayValue);
                for(const auto& v:strings) {
                    if(!text(v,8192)||!charge(bytes,v.size()+3))return false;
                    value.append(v);
                }
            } else continue; // Public constants also contain enum values.
            if(!charge(bytes,key.size()+64))return false;
            item["key"]=key;item["type"]=type;item["value"]=value;records.append(item);
        }
        if(!wire_fits(records))return false;
        output=records;return true;
    }
    bool restore(void* independent_object,const Json::Value& records) const {
        if(!independent_object || !ready() || !records.isArray() || records.size()>256)return false;
        std::set<std::string> seen;size_t bytes=0;
        // Validate the entire snapshot before applying even one setting.
        for(const auto& item:records) {
            if(!item.isObject() || item.size()!=3 || !item["key"].isString() || !item["type"].isString() || !item.isMember("value"))return false;
            auto key=item["key"].asString(),type=item["type"].asString();const auto& value=item["value"];
            if(!keys_.count(key)||!seen.insert(key).second||!charge(bytes,key.size()+64))return false;
            if(type=="string") {
                if(!value.isString()||!text(value.asString(),8192)||!charge(bytes,value.asString().size()))return false;
            } else if(type=="bool") {if(!value.isBool())return false;}
            else if(type=="int") {if(!value.isInt())return false;}
            else if(type=="long") {if(!value.isInt64())return false;}
            else if(type=="real") {if(!value.isDouble()||!std::isfinite(value.asDouble()))return false;}
            else if(type=="float") {if(!value.isDouble()||!std::isfinite(value.asFloat()))return false;}
            else if(type=="byte") {if(!value.isUInt()||value.asUInt()>255)return false;}
            else if(type=="bytes") {
                if(!value.isArray()||value.size()>1024||!charge(bytes,value.size()*4+2))return false;
                for(const auto& v:value)if(!v.isUInt()||v.asUInt()>255)return false;
            } else if(type=="strings") {
                if(!value.isArray()||value.size()>1024)return false;
                for(const auto& v:value)if(!v.isString()||!text(v.asString(),8192)||!charge(bytes,v.asString().size()+3))return false;
            } else return false;
        }
        if(!wire_fits(records))return false;
        for(const auto& item:records) {
            auto key=item["key"].asString(),type=item["type"].asString();const auto& value=item["value"];
            bool ok=false;
            if(type=="string")ok=put_string(independent_object,key,value.asString());
            else if(type=="bool")ok=put(kPutBoolean,independent_object,key,value.asBool());
            else if(type=="int")ok=put(kPutInteger,independent_object,key,value.asInt());
            else if(type=="long")ok=put(kPutLong,independent_object,key,static_cast<long long>(value.asInt64()));
            else if(type=="real")ok=put(kPutDouble,independent_object,key,value.asDouble());
            else if(type=="float")ok=put(kPutFloat,independent_object,key,value.asFloat());
            else if(type=="byte")ok=put(kPutByte,independent_object,key,static_cast<unsigned char>(value.asUInt()));
            else if(type=="bytes") {
                std::vector<unsigned char> v;for(const auto& part:value)v.push_back(static_cast<unsigned char>(part.asUInt()));
                ok=put_vector(kPutByteVector,independent_object,key,v);
            } else if(type=="strings") {
                std::vector<std::string> v;for(const auto& part:value)v.push_back(part.asString());
                ok=put_vector(kPutStringVector,independent_object,key,v);
            }
            if(!ok)return false;
        }
        return true;
    }
};
} // namespace lx06_native_config
