/* Strictly offline ARM SDK configuration/object ABI self-test.
 *
 * This executable never creates an Engine, opens a transport, reads an
 * account, or uses a real device identity. Run only with the isolated runner,
 * which must check the SDK hash and enforce the no-network policy externally.
 * JsonCpp MUST be the real 1.8.4 headers with methods from this same SDK.
 *
 * Object extents are from the original LX06 binary's make_shared allocation:
 * AivsConfig: 60 - 12 = 48 bytes; ClientInfo: 120 - 12 = 108 bytes.
 * ClientInfo has an inlined zero/vtable initialization, not an exported ctor.
 * We call its statically audited non-deleting vtable slot 0, then free the
 * original guard allocation base. Slot 1 is observed but NEVER called.
 *
 * No named AivsConfig destructor exists. At most eight constructed configs
 * remain alive until fflush + _exit. This is a bounded research harness,
 * explicitly NOT a production lifetime/deleter implementation.
 */
#ifdef __arm__
// Match the existing event harness on glibc 2.25 without libc interposition.
#define __libc_single_threaded lx06_config_client_single_threaded
#endif
#include <memory>
#ifdef __arm__
#undef __libc_single_threaded
extern "C" {
__attribute__((visibility("hidden"))) char lx06_config_client_single_threaded = 0;
}
#endif

#include <json/reader.h>
#include <json/value.h>
#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <cstring>
#include <dlfcn.h>
#include <fcntl.h>
#include <new>
#include <string>
#include <unistd.h>
#include <vector>

#ifdef __arm__
static_assert(sizeof(Json::Value) == 24, "Unexpected ARM JsonCpp 1.8.4 ABI");
static_assert(sizeof(std::shared_ptr<void>) == 8, "Unexpected ARM shared_ptr ABI");
static_assert(sizeof(std::string) == 24, "Unexpected ARM C++11 string ABI");
#endif

namespace {
constexpr std::size_t kConfigSize = 48;
constexpr std::size_t kClientSize = 108;
constexpr unsigned kIterationsPerGuard = 4;
constexpr std::size_t kGuardSizes[] = {8, 16};
constexpr std::size_t kMaxConfigs = 8;
constexpr unsigned char kLeadingGuard = 0xa5;
constexpr unsigned char kTrailingGuard = 0x5a;

using Ctor = void (*)(void*);
using PutBool = void (*)(void*, const std::string&, bool);
using PutInt = void (*)(void*, const std::string&, int);
using PutLong = void (*)(void*, const std::string&, long long);
using PutString = void (*)(void*, const std::string&, const std::string&);
using GetBool = bool (*)(void*, const std::string&, bool&);
using GetInt = bool (*)(void*, const std::string&, int&);
using GetLong = bool (*)(void*, const std::string&, long long&);
using GetString = bool (*)(void*, const std::string&, std::string&);
using FromJson = bool (*)(void*, const Json::Value&);
using ToJson = bool (*)(const void*, Json::Value&);
using NonDeletingDtor = void (*)(void*);

struct Api {
  Ctor config_ctor = nullptr;
  PutBool put_bool = nullptr;
  PutInt put_int = nullptr;
  PutLong put_long = nullptr;
  PutString put_string = nullptr;
  GetBool get_bool = nullptr;
  GetInt get_int = nullptr;
  GetLong get_long = nullptr;
  GetString get_string = nullptr;
  FromJson client_from_json = nullptr;
  ToJson client_to_json = nullptr;
  void** client_address_point = nullptr;
};

// Match the existing event roundtrip harness: even an SDK error must not echo
// arbitrary contents into the runner report. Only fixed check labels escape.
class QuietSdkOutput {
 public:
  QuietSdkOutput() {
    std::fflush(stdout);
    std::fflush(stderr);
    saved_out_ = dup(STDOUT_FILENO);
    saved_err_ = dup(STDERR_FILENO);
    null_ = open("/dev/null", O_WRONLY | O_CLOEXEC);
    if (saved_out_ < 0 || saved_err_ < 0 || null_ < 0) return;
    if (dup2(null_, STDOUT_FILENO) < 0) return;
    if (dup2(null_, STDERR_FILENO) < 0) return;
    ready_ = true;
  }
  ~QuietSdkOutput() {
    std::fflush(stdout);
    std::fflush(stderr);
    if (saved_out_ >= 0) {
      dup2(saved_out_, STDOUT_FILENO);
      close(saved_out_);
    }
    if (saved_err_ >= 0) {
      dup2(saved_err_, STDERR_FILENO);
      close(saved_err_);
    }
    if (null_ >= 0) close(null_);
  }
  bool ready() const { return ready_; }
  QuietSdkOutput(const QuietSdkOutput&) = delete;
  QuietSdkOutput& operator=(const QuietSdkOutput&) = delete;

 private:
  int saved_out_ = -1, saved_err_ = -1, null_ = -1;
  bool ready_ = false;
};

struct Check {
  std::string name;
  bool passed;
};

struct NumericReadback {
  std::string name;
  Json::ValueType fixture_type;
  Json::ValueType parsed_type;
  bool int64_available;
  Json::Int64 fixture_int64;
  Json::Int64 parsed_int64;
};

struct Results {
  std::vector<Check> checks;
  std::vector<Check> observations;
  std::vector<NumericReadback> numeric_readbacks;
  unsigned configs = 0;
  unsigned clients = 0;
  unsigned passed = 0;
  unsigned failed = 0;

  void add(const std::string& name, bool passed_check) {
    checks.push_back({name, passed_check});
    if (passed_check) ++passed;
    else ++failed;
  }
  void observe(const std::string& name, bool value) {
    observations.push_back({name, value});
  }
};

// The exact object span is surrounded by guards; never allocate a fictional
// larger C++ object or pass an interior pointer to operator delete.
struct GuardedSpan {
  unsigned char* allocation = nullptr;
  unsigned char* object = nullptr;
  std::size_t object_size = 0;
  std::size_t guard_size = 0;

  static GuardedSpan allocate(std::size_t size, std::size_t guard) {
    GuardedSpan span;
    span.object_size = size;
    span.guard_size = guard;
    span.allocation = static_cast<unsigned char*>(
        ::operator new(guard + size + guard));
    span.object = span.allocation + guard;
    std::memset(span.allocation, kLeadingGuard, guard);
    std::memset(span.object, 0xcc, size);
    std::memset(span.object + size, kTrailingGuard, guard);
    return span;
  }
  bool leading_ok() const {
    return std::all_of(allocation, object, [](unsigned char byte) {
      return byte == kLeadingGuard;
    });
  }
  bool trailing_ok() const {
    return std::all_of(object + object_size,
                       object + object_size + guard_size,
                       [](unsigned char byte) { return byte == kTrailingGuard; });
  }
  void check(Results& results, const std::string& label) const {
    results.add(label + ".leading_guard", leading_ok());
    results.add(label + ".trailing_guard", trailing_ok());
  }
};

template <typename Function>
bool symbol(void* library, const char* name, Function& output) {
  output = reinterpret_cast<Function>(dlsym(library, name));
  return output != nullptr;
}

bool resolve(void* library, Api& api, Results& results) {
  bool ok = true;
#define RESOLVE(member, mangled) \
  do { \
    const bool found = symbol(library, mangled, api.member); \
    results.add("symbol." #member, found); \
    ok = found && ok; \
  } while (false)
  RESOLVE(config_ctor, "_ZN4aivs10AivsConfigC1Ev");
  RESOLVE(put_bool, "_ZN4aivs10AivsConfig10putBooleanERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEb");
  RESOLVE(put_int, "_ZN4aivs10AivsConfig10putIntegerERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEi");
  RESOLVE(put_long, "_ZN4aivs10AivsConfig7putLongERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEEx");
  RESOLVE(put_string, "_ZN4aivs10AivsConfig9putStringERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_");
  RESOLVE(get_bool, "_ZN4aivs10AivsConfig10getBooleanERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERb");
  RESOLVE(get_int, "_ZN4aivs10AivsConfig10getIntegerERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERi");
  RESOLVE(get_long, "_ZN4aivs10AivsConfig7getLongERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERx");
  RESOLVE(get_string, "_ZN4aivs10AivsConfig9getStringERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERS6_");
  RESOLVE(client_from_json, "_ZN4aivs8Settings10ClientInfo8fromJsonERKN4Json5ValueE");
  RESOLVE(client_to_json, "_ZNK4aivs8Settings10ClientInfo6toJsonERN4Json5ValueE");
#undef RESOLVE
  void* vtable = dlsym(library, "_ZTVN4aivs8Settings10ClientInfoE");
  results.add("symbol.client_vtable", vtable != nullptr);
  if (vtable) {
    // ARM Itanium vtable prefix: offset-to-top and typeinfo, two 4-byte words.
    api.client_address_point = reinterpret_cast<void**>(
        static_cast<unsigned char*>(vtable) + 8);
    const bool d1 = api.client_address_point[0] != nullptr;
    const bool d0 = api.client_address_point[1] != nullptr;
    results.add("client.slot0_non_deleting_destructor_present", d1);
    results.add("client.slot1_deleting_destructor_present_not_called", d0);
    ok = d1 && d0 && ok;
  } else {
    ok = false;
  }
  return ok;
}

void test_config(Api& api, Results& results, GuardedSpan& span,
                 const std::string& label, unsigned iteration) {
  api.config_ctor(span.object);
  ++results.configs;
  span.check(results, label + ".constructed");
  const std::string bkey = "offline.bool";
  const std::string ikey = "offline.integer";
  const std::string lkey = "offline.long";
  const std::string skey = "offline.string";
  const std::string missing = "offline.never_written";
  const bool expected_bool = (iteration % 2) != 0;
  const int expected_int = -1234567 - static_cast<int>(iteration);
  const long long expected_long = 0x12345678abcdefLL + iteration;
  const std::string expected_string = "offline-fixture-\xe6\xb5\x8b\xe8\xaf\x95-" +
                                      std::to_string(iteration);
  api.put_bool(span.object, bkey, expected_bool);
  api.put_int(span.object, ikey, expected_int);
  api.put_long(span.object, lkey, expected_long);
  api.put_string(span.object, skey, expected_string);
  bool bvalue = !expected_bool;
  int ivalue = 991;
  long long lvalue = 992;
  std::string svalue = "unchanged";
  const bool bfound = api.get_bool(span.object, bkey, bvalue);
  const bool ifound = api.get_int(span.object, ikey, ivalue);
  const bool lfound = api.get_long(span.object, lkey, lvalue);
  const bool sfound = api.get_string(span.object, skey, svalue);
  results.add(label + ".bool_value_and_type", bfound && bvalue == expected_bool);
  results.add(label + ".integer_value_and_type", ifound && ivalue == expected_int);
  results.add(label + ".long_value_and_type", lfound && lvalue == expected_long);
  results.add(label + ".string_value_and_type", sfound && svalue == expected_string);

  // A false return remains a false return. Sentinels prove the harness does not
  // turn missing/mistyped values into plausible defaults.
  bvalue = true;
  ivalue = 991;
  lvalue = 992;
  svalue = "unchanged";
  results.add(label + ".missing_bool_reports_false_preserves_output",
              !api.get_bool(span.object, missing, bvalue) && bvalue);
  results.add(label + ".missing_integer_reports_false_preserves_output",
              !api.get_int(span.object, missing, ivalue) && ivalue == 991);
  results.add(label + ".missing_long_reports_false_preserves_output",
              !api.get_long(span.object, missing, lvalue) && lvalue == 992);
  results.add(label + ".missing_string_reports_false_preserves_output",
              !api.get_string(span.object, missing, svalue) && svalue == "unchanged");
  results.add(label + ".bool_rejects_string",
              !api.get_bool(span.object, skey, bvalue) && bvalue);
  results.add(label + ".integer_rejects_long",
              !api.get_int(span.object, lkey, ivalue) && ivalue == 991);
  results.add(label + ".long_rejects_integer",
              !api.get_long(span.object, ikey, lvalue) && lvalue == 992);
  results.add(label + ".string_rejects_bool",
              !api.get_string(span.object, bkey, svalue) && svalue == "unchanged");
  // Check replacement through the named interface, including both bool states.
  api.put_bool(span.object, bkey, !expected_bool);
  bvalue = expected_bool;
  results.add(label + ".bool_overwrite",
              api.get_bool(span.object, bkey, bvalue) && bvalue == !expected_bool);
  span.check(results, label + ".after_access");
}

Json::Value client_fixture(bool complete) {
  Json::Value value(Json::objectValue);
  if (!complete) return value;
  // All 26 fields are from the statically audited ClientInfo parser. They are
  // synthetic fixture values only, never loaded from a speaker/account file.
  value["device_id"] = "offline-device";
  value["longitude"] = 113.5;
  value["latitude"] = 22.25;
  value["time_zone"] = "Asia/Shanghai";
  value["continuous_dialog"] = true;
  value["android_id"] = "offline-android";
  value["network"] = "WIFI";
  value["engine_id"] = "offline-engine";
  value["mode"] = "offline-mode";
  value["udid"] = "offline-udid";
  value["oaid"] = "offline-oaid";
  value["vaid"] = "offline-vaid";
  value["aaid"] = "offline-aaid";
  value["vid"] = "offline-vid";
  value["pid"] = "offline-pid";
  value["miot_did"] = "4294967297";
  value["timestamp"] = Json::Int64(4294967297LL);
  value["bind_id"] = "offline-bind";
  value["capabilities_version"] = Json::Int64(2);
  value["wake_up_with_voice_setting"]["voice"] = true;
  value["wake_up_with_voice_setting"]["voiceprint"] = false;
  value["gps_opened"] = false;
  value["sn"] = "offline-serial";
  value["custom_did"] = "offline-custom";
  value["restrict_imei"] = true;
  value["model_id"] = "offline-model";
  value["car_vid"] = "offline-car";
  return value;
}

// JsonCpp's Reader may classify a positive JSON integer as uintValue even
// when the writer's in-memory value was intValue. Compare those two integer
// representations exactly, without coercing strings/bools/reals or converting
// 64-bit numbers through double. All other JSON types must still match.
bool json_semantically_equal(const Json::Value& expected,
                             const Json::Value& parsed) {
  if (expected.type() != parsed.type()) {
    if (expected.type() == Json::intValue && parsed.type() == Json::uintValue) {
      const Json::Int64 signed_value = expected.asInt64();
      return signed_value >= 0 &&
          static_cast<Json::UInt64>(signed_value) == parsed.asUInt64();
    }
    if (expected.type() == Json::uintValue && parsed.type() == Json::intValue) {
      const Json::Int64 signed_value = parsed.asInt64();
      return signed_value >= 0 &&
          expected.asUInt64() == static_cast<Json::UInt64>(signed_value);
    }
    return false;
  }
  if (expected.type() == Json::objectValue) {
    const Json::Value::Members names = expected.getMemberNames();
    if (names != parsed.getMemberNames()) return false;
    for (const std::string& name : names)
      if (!json_semantically_equal(expected[name], parsed[name])) return false;
    return true;
  }
  if (expected.type() == Json::arrayValue) {
    if (expected.size() != parsed.size()) return false;
    for (Json::ArrayIndex i = 0; i < expected.size(); ++i)
      if (!json_semantically_equal(expected[i], parsed[i])) return false;
    return true;
  }
  return expected == parsed;
}

const char* json_type_name(Json::ValueType type) {
  switch (type) {
    case Json::nullValue: return "nullValue";
    case Json::intValue: return "intValue";
    case Json::uintValue: return "uintValue";
    case Json::realValue: return "realValue";
    case Json::stringValue: return "stringValue";
    case Json::booleanValue: return "booleanValue";
    case Json::arrayValue: return "arrayValue";
    case Json::objectValue: return "objectValue";
  }
  return "unknown";
}

void observe_timestamp(Results& results, const std::string& label,
                       const Json::Value& fixture, const Json::Value& parsed) {
  const Json::Value& original = fixture["timestamp"];
  const Json::Value& readback = parsed["timestamp"];
  const bool available = original.isInt64() && readback.isInt64();
  results.numeric_readbacks.push_back({label, original.type(), readback.type(),
      available, available ? original.asInt64() : 0,
      available ? readback.asInt64() : 0});
  results.add(label + ".asInt64_equal",
              available && original.asInt64() == readback.asInt64());
}

void test_client(Api& api, Results& results, std::size_t guard,
                 const std::string& label, bool complete) {
  GuardedSpan span = GuardedSpan::allocate(kClientSize, guard);
  std::memset(span.object, 0, kClientSize);
  std::memcpy(span.object, &api.client_address_point,
              sizeof(api.client_address_point));
  ++results.clients;
  span.check(results, label + ".initialized");
  Json::Value initialized;
  const bool initialized_to_json = api.client_to_json(span.object, initialized);
  results.add(label + ".initialized_to_json_empty_object",
              initialized_to_json && initialized == Json::Value(Json::objectValue));
  const Json::Value fixture = client_fixture(complete);
  const bool from_first = api.client_from_json(span.object, fixture);
  if (complete) results.add(label + ".from_json", from_first);
  else results.observe(label + ".empty_from_json_returned_true", from_first);
  Json::Value first;
  const bool to_first = (complete ? from_first : true) &&
      api.client_to_json(span.object, first);
  results.add(label + ".to_json_first", to_first);
  results.add(label + ".all_fixture_fields_preserved",
              to_first && first == fixture);
  Json::Value parsed_first;
  Json::Reader reader_first;
  const std::string serialized_first = to_first ? first.toStyledString() : "";
  const bool read_first = to_first &&
      reader_first.parse(serialized_first, parsed_first, false);
  results.add(label + ".read_first_serialization.parse_success", read_first);
  results.add(label + ".read_first_serialization.semantic_equal",
              read_first && json_semantically_equal(fixture, parsed_first));
  if (complete && read_first)
    observe_timestamp(results, label + ".first_timestamp", fixture, parsed_first);
  const bool from_second = read_first &&
      api.client_from_json(span.object, parsed_first);
  if (complete) results.add(label + ".from_json_readback", from_second);
  else results.observe(label + ".empty_readback_from_json_returned_true", from_second);
  Json::Value second;
  const bool to_second = (complete ? from_second : true) &&
      api.client_to_json(span.object, second);
  results.add(label + ".to_json_second", to_second);
  const std::string serialized_second = to_second ? second.toStyledString() : "";
  Json::Value parsed_second;
  Json::Reader reader_second;
  const bool read_second = to_second &&
      reader_second.parse(serialized_second, parsed_second, false);
  results.add(label + ".read_second_serialization.parse_success", read_second);
  results.add(label + ".read_second_serialization.semantic_equal",
              read_second && json_semantically_equal(fixture, parsed_second));
  if (complete && read_second)
    observe_timestamp(results, label + ".second_timestamp", fixture, parsed_second);
  results.add(label + ".two_serializations_equal",
              to_first && to_second && first == second &&
              serialized_first == serialized_second);
  if (complete && read_second) {
    // Also deserialize into a newly initialized object, so equality cannot be
    // explained by stale fields retained on the first object's second parse.
    GuardedSpan fresh = GuardedSpan::allocate(kClientSize, guard);
    std::memset(fresh.object, 0, kClientSize);
    std::memcpy(fresh.object, &api.client_address_point,
                sizeof(api.client_address_point));
    ++results.clients;
    fresh.check(results, label + ".fresh_initialized");
    const bool fresh_from = api.client_from_json(fresh.object, parsed_second);
    results.add(label + ".fresh_readback_from_json", fresh_from);
    Json::Value fresh_json;
    const bool fresh_to = fresh_from && api.client_to_json(fresh.object, fresh_json);
    results.add(label + ".fresh_readback_equal",
                fresh_to && fresh_json == fixture && fresh_json == second);
    fresh.check(results, label + ".fresh_before_destructor");
    const NonDeletingDtor fresh_d1 = reinterpret_cast<NonDeletingDtor>(
        api.client_address_point[0]);
    fresh_d1(fresh.object);
    fresh.check(results, label + ".fresh_after_non_deleting_destructor");
    ::operator delete(fresh.allocation);
  }
  span.check(results, label + ".before_destructor");
  const NonDeletingDtor d1 = reinterpret_cast<NonDeletingDtor>(
      api.client_address_point[0]);
  d1(span.object);
  span.check(results, label + ".after_non_deleting_destructor");
  ::operator delete(span.allocation);
  // The interior object pointer and slot 1 are deliberately never deleted/called.
}

[[noreturn]] void finish(const Results& results, int code) {
  // No dlclose and no AivsConfig destruction: see the bounded lifetime note.
  Json::Value report(Json::objectValue);
  report["mode"] = "offline_sdk_config_client";
  report["sdk_fingerprint_policy"] = "external runner must verify exact hash";
  report["sizes"]["config"] = Json::UInt(kConfigSize);
  report["sizes"]["client"] = Json::UInt(kClientSize);
  report["sizes"]["json"] = Json::UInt(sizeof(Json::Value));
  report["sizes"]["shared_ptr"] = Json::UInt(sizeof(std::shared_ptr<void>));
  report["sizes"]["string"] = Json::UInt(sizeof(std::string));
  for (const std::size_t guard : kGuardSizes)
    report["guards"].append(Json::UInt(guard));
  report["iterations"] = kIterationsPerGuard;
  report["config_objects_kept_alive"] = results.configs;
  report["client_lifecycles"] = results.clients;
  report["production_deleter"] = false;
  report["checks"] = Json::Value(Json::arrayValue);
  for (const Check& check : results.checks) {
    Json::Value item(Json::objectValue);
    item["name"] = check.name;
    item["passed"] = check.passed;
    report["checks"].append(item);
  }
  report["observations"] = Json::Value(Json::arrayValue);
  for (const Check& observation : results.observations) {
    Json::Value item(Json::objectValue);
    item["name"] = observation.name;
    item["value"] = observation.passed;
    report["observations"].append(item);
  }
  report["numeric_readbacks"] = Json::Value(Json::arrayValue);
  for (const NumericReadback& readback : results.numeric_readbacks) {
    Json::Value item(Json::objectValue);
    item["name"] = readback.name;
    item["fixture_type"] = json_type_name(readback.fixture_type);
    item["parsed_type"] = json_type_name(readback.parsed_type);
    item["asInt64_available"] = readback.int64_available;
    if (readback.int64_available) {
      item["fixture_asInt64"] = readback.fixture_int64;
      item["parsed_asInt64"] = readback.parsed_int64;
    }
    report["numeric_readbacks"].append(item);
  }
  report["passed"] = results.passed;
  report["failed"] = results.failed;
  const std::string json = report.toStyledString();
  if (std::fwrite(json.data(), 1, json.size(), stdout) != json.size()) code = 1;
  if (std::fflush(stdout) != 0) code = 1;
  std::fflush(stderr);
  _exit(code);
}
}  // namespace

int main(int argc, char** argv) {
  Results results;
  if (argc != 2) {
    results.add("arguments.exactly_one_sdk_path", false);
    finish(results, 2);
  }
  int code = 1;
  try {
    {
      QuietSdkOutput quiet;
      results.add("sdk_output_suppression", quiet.ready());
      if (quiet.ready()) {
        // ARM-only opaque layouts must never be exercised on a 64-bit host.
        const bool arm_abi = sizeof(void*) == 4 && sizeof(Json::Value) == 24 &&
                             sizeof(std::string) == 24;
        results.add("abi.arm_32bit_jsoncpp184", arm_abi);
        if (arm_abi) {
          void* library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
          results.add("sdk_library_loaded", library != nullptr);
          if (!library) code = 2;
          if (library) {
            Api api;
            const bool symbols = resolve(library, api, results);
            if (!symbols) code = 2;
            if (symbols) {
              GuardedSpan kept_configs[kMaxConfigs];
              for (const std::size_t guard : kGuardSizes) {
                for (unsigned i = 0; i < kIterationsPerGuard; ++i) {
                  const std::string label = "guard" + std::to_string(guard) +
                                            ".iteration" + std::to_string(i);
                  if (results.configs >= kMaxConfigs) {
                    results.add("config.bounded_object_limit", false);
                    break;
                  }
                  GuardedSpan& config = kept_configs[results.configs];
                  config = GuardedSpan::allocate(kConfigSize, guard);
                  test_config(api, results, config, label + ".config", i);
                  test_client(api, results, guard, label + ".client_empty", false);
                  test_client(api, results, guard, label + ".client_complete", true);
                }
              }
              results.add("config.bounded_object_limit", results.configs == kMaxConfigs);
              for (unsigned i = 0; i < results.configs; ++i)
                kept_configs[i].check(results, "config_retained" + std::to_string(i));
              code = results.failed == 0 ? 0 : 1;
            }
          }
        }
      }
    }
  } catch (...) {
    // Never print an exception message, SDK diagnostic, path, or fixture data.
    results.add("unhandled_exception", false);
    code = 1;
  }
  finish(results, code);
}
