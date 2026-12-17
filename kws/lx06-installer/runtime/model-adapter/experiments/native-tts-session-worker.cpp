/* Independent, session-owned SDK TTS worker. Research candidate, not firmware.
 *
 * CLI: --session-worker <exact-checked-SDK-path> --control-fd N
 * stdin: one protected local snapshot JSON, EOF, at most 96 KiB.
 * One independent Engine lives for this session and is released once at exit.
 * Real URLs travel ONLY on the inherited private SOCK_SEQPACKET descriptor.
 * stdout is bounded metadata, never snapshot/text/URL/cached credentials.
 * The external runner MUST verify the exact SDK hash before allowing start.
 * One inflight request, no text queue. Cancel is logical drop/drain only;
 * it never calls unverified Engine.interrupt, restarts Engine, or plays audio.
 *
 * Config (48 bytes) and ClientInfo (108 bytes) match the offline-verified
 * original allocations. Config uses its named C1 + ConfigSnapshot.restore.
 * ClientInfo uses the audited zero/vtable inline ctor + named fromJson, and
 * the audited non-deleting D1 followed by deletion of the guard block base.
 * Config has no proven deleter and remains alive until _exit (one per worker).
 * Never substitute base Engine stub functions for actual object vslots.
 *
 * Build this executable with -rdynamic: its named Instruction::build wrapper
 * captures bounded JSON in this process only when named toJson is absent.
 * No object bytes/layouts are read to reconstruct an Instruction.
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE 1
#endif
#ifdef __arm__
#define __libc_single_threaded lx06_native_process_single_threaded
#endif
#include <memory>
#ifdef __arm__
#undef __libc_single_threaded
extern "C" {
__attribute__((visibility("hidden"))) char lx06_native_process_single_threaded = 0;
}
#endif

#include <json/json.h>
#include <algorithm>
#include <atomic>
#include <cerrno>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <dlfcn.h>
#include <fcntl.h>
#include <map>
#include <mutex>
#include <new>
#include <poll.h>
#include <string>
#include <sys/resource.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
#include "native-config-snapshot.hpp"
#include "native-sdk-nominated-cache.hpp"
#include "native-tts-ipc.h"

#define LX06_INSTRUCTION_BUILD "_ZN4aivs11Instruction5buildERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt10shared_ptrIS0_E"

namespace {
using Opaque = std::shared_ptr<void>;
using Capability = lx06_native_sdk::Capability;
constexpr char kSdkHash[] = "6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45";
constexpr std::size_t kMaxInput = 96 * 1024;
constexpr std::size_t kConfigBytes = 48, kClientBytes = 108, kGuardBytes = 16;
constexpr unsigned char kBefore = 0xa5, kAfter = 0x5a;
constexpr char kFactory[] = "_ZN4aivs6Engine6createERSt10shared_ptrINS_10AivsConfigEERS1_INS_8Settings10ClientInfoEEi";
constexpr char kClientFromJson[] = "_ZN4aivs8Settings10ClientInfo8fromJsonERKN4Json5ValueE";
constexpr char kClientVtable[] = "_ZTVN4aivs8Settings10ClientInfoE";
constexpr char kEngineVtable[] = "_ZTVN4aivs6EngineE";
constexpr char kRegister[] = "_ZN4aivs6Engine18registerCapabilityESt10shared_ptrINS_10CapabilityEE";
constexpr char kStart[] = "_ZN4aivs6Engine5startEv";
constexpr char kPost[] = "_ZN4aivs6Engine9postEventERSt10shared_ptrINS_5EventEE";
constexpr char kRelease[] = "_ZN4aivs6Engine7releaseEv";
constexpr char kInstructionToJson[] = "_ZNK4aivs11Instruction6toJsonERN4Json5ValueE";
constexpr char kAuthName[] = "_ZN4aivs14AuthCapability4NAMEB5cxx11E";
constexpr char kStorageName[] = "_ZN4aivs17StorageCapability4NAMEB5cxx11E";
constexpr char kInstructionName[] = "_ZN4aivs21InstructionCapability4NAMEB5cxx11E";
constexpr char kEventBuild[] = "_ZN4aivs5Event5buildERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt10shared_ptrIS0_E";
using Factory = Opaque (*)(Opaque&, Opaque&, int);
using Ctor = void (*)(void*);
using FromJson = bool (*)(void*, const Json::Value&);
using ToJson = bool (*)(const void*, Json::Value&);
using Builder = bool (*)(const std::string&, Opaque&);
using D1 = void (*)(void*);
using Register = bool (*)(void*, std::shared_ptr<Capability>);
using Release = void (*)(void*);
using Start = bool (*)(void*);
using Post = bool (*)(void*, Opaque&);
volatile std::sig_atomic_t cancel_requested = 0;

void on_termination(int) { cancel_requested = 1; }

struct Options {
  int control_fd = -1;
};

bool parse_descriptor(const char* text, int& value) {
  if (!text || !*text || std::strlen(text) > 7) return false;
  unsigned parsed = 0;
  for (const char* at = text; *at; ++at) {
    if (*at < '0' || *at > '9') return false;
    parsed = parsed * 10 + static_cast<unsigned>(*at - '0');
  }
  if (parsed < 3 || parsed > 1048575) return false;
  value = static_cast<int>(parsed); return true;
}

bool parse_options(int argc, char** argv, Options& options) {
  return argc == 5 && !std::strcmp(argv[1], "--session-worker") &&
      argv[2] && *argv[2] && !std::strcmp(argv[3], "--control-fd") &&
      parse_descriptor(argv[4], options.control_fd);
}

#ifdef __arm__
static_assert(sizeof(Json::Value) == 24, "ARM JsonCpp 1.8.4 ABI mismatch");
static_assert(sizeof(std::string) == 24, "ARM C++11 string ABI mismatch");
static_assert(sizeof(Opaque) == 8, "ARM shared_ptr ABI mismatch");
#endif

std::uint64_t now_ms() {
  timespec ts{};
  if (clock_gettime(CLOCK_MONOTONIC, &ts)) return 0;
  return static_cast<std::uint64_t>(ts.tv_sec) * 1000 + ts.tv_nsec / 1000000;
}

class IpcOutput {
 public:
  IpcOutput() : fd_(dup(STDOUT_FILENO)) {
    if (fd_ >= 0) {
      const int flags = fcntl(fd_, F_GETFL, 0);
      if (flags < 0 || fcntl(fd_, F_SETFL, flags | O_NONBLOCK) < 0) {
        close(fd_); fd_ = -1;
      }
    }
  }
  bool ready() const { return fd_ >= 0; }
  bool emit(const Json::Value& value) noexcept {
    try {
      Json::FastWriter writer;
      const std::string line = writer.write(value);
      if (line.size() > 8192) return false;
      std::lock_guard<std::mutex> guard(mutex_);
      if (line.size() > 64 * 1024 - bytes_) return false;
      std::size_t offset = 0;
      const std::uint64_t deadline = now_ms() + 250;
      while (offset < line.size()) {
        const ssize_t n = write(fd_, line.data() + offset, line.size() - offset);
        if (n > 0) { offset += static_cast<std::size_t>(n); continue; }
        if (n < 0 && errno == EINTR) continue;
        if (n < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) {
          if (now_ms() >= deadline) return false;
          pollfd poller{fd_, POLLOUT, 0};
          if (poll(&poller, 1, 20) >= 0) continue;
          if (errno == EINTR) continue;
        }
        return false;
      }
      bytes_ += line.size();
      return true;
    } catch (...) { return false; }
  }
  void phase(const char* name, bool ok = true) {
    Json::Value item(Json::objectValue);
    item["type"] = "phase"; item["name"] = name; item["ok"] = ok;
    item["monotonic_ms"] = Json::UInt64(now_ms());
    emit(item);
  }

 private:
  int fd_;
  std::size_t bytes_ = 0;
  std::mutex mutex_;
};

// SDK diagnostics must never share the local protocol channel. The worker
// intentionally keeps this redirection until _exit, including late SDK logs.
bool suppress_sdk_output() {
  std::fflush(stdout); std::fflush(stderr);
  const int fd = open("/dev/null", O_WRONLY | O_CLOEXEC);
  if (fd < 0) return false;
  const bool ok = dup2(fd, STDOUT_FILENO) >= 0 && dup2(fd, STDERR_FILENO) >= 0;
  close(fd); return ok;
}

bool read_input(std::string& input) {
  char block[2048];
  const std::uint64_t deadline = now_ms() + 5000;
  for (;;) {
    if (cancel_requested || now_ms() >= deadline) return false;
    pollfd poller{STDIN_FILENO, POLLIN, 0};
    const int ready = poll(&poller, 1, 100);
    if (ready < 0) { if (errno == EINTR) continue; return false; }
    if (!ready) continue;
    const ssize_t n = read(STDIN_FILENO, block, sizeof(block));
    if (n == 0) return !input.empty();
    if (n < 0) { if (errno == EINTR) continue; return false; }
    const std::size_t size = static_cast<std::size_t>(n);
    if (size > kMaxInput - input.size() || std::memchr(block, '\0', size)) return false;
    input.append(block, size);
  }
}

bool no_decoded_nul(const Json::Value& value, unsigned depth = 0) {
  if (depth > 32) return false;
  if (value.isString()) return value.asString().find('\0') == std::string::npos;
  if (value.isObject()) {
    for (const std::string& name : value.getMemberNames()) {
      if (name.find('\0') != std::string::npos || !no_decoded_nul(value[name], depth + 1)) return false;
    }
  } else if (value.isArray()) {
    for (const auto& item : value) if (!no_decoded_nul(item, depth + 1)) return false;
  }
  return true;
}

bool strict_json(const std::string& text, Json::Value& output) {
  if (text.empty() || text.find('\0') != std::string::npos) return false;
  Json::CharReaderBuilder builder;
  builder["collectComments"] = false;
  builder["allowComments"] = false;
  builder["strictRoot"] = true;
  builder["failIfExtra"] = true;
  builder["rejectDupKeys"] = true;
  builder["allowSpecialFloats"] = false;
  builder["allowDroppedNullPlaceholders"] = false;
  builder["allowNumericKeys"] = false;
  builder["stackLimit"] = 64;
  std::unique_ptr<Json::CharReader> reader(builder.newCharReader());
  std::string errors; // Not exported: parser errors can include snapshot data.
  return reader && reader->parse(text.data(), text.data() + text.size(), &output, &errors) &&
         no_decoded_nul(output);
}

bool snapshot_schema(const Json::Value& snapshot) {
  return snapshot.isObject() && snapshot.size() == 5 &&
      snapshot["schema"].isInt() && snapshot["schema"].asInt() == 1 &&
      snapshot["sdk_sha256"].isString() && snapshot["sdk_sha256"].asString() == kSdkHash &&
      snapshot["factory_type"].isInt() && snapshot["factory_type"].asInt() == 2 &&
      snapshot["config"].isArray() && snapshot["client"].isObject();
}

struct GuardedSpan {
  unsigned char* base = nullptr;
  unsigned char* object = nullptr;
  std::size_t size = 0;
  static GuardedSpan allocate(std::size_t size) {
    GuardedSpan span;
    span.base = static_cast<unsigned char*>(::operator new(kGuardBytes + size + kGuardBytes));
    span.object = span.base + kGuardBytes; span.size = size;
    std::memset(span.base, kBefore, kGuardBytes);
    std::memset(span.object, 0xcc, size);
    std::memset(span.object + size, kAfter, kGuardBytes);
    return span;
  }
  bool guards() const {
    return base && std::all_of(base, object, [](unsigned char c) { return c == kBefore; }) &&
        std::all_of(object + size, object + size + kGuardBytes,
                    [](unsigned char c) { return c == kAfter; });
  }
};

class InstructionCapture {
  struct Entry { std::weak_ptr<void> identity; std::string json; };
  std::map<const void*, Entry> entries_;
  std::size_t bytes_ = 0;
  std::mutex mutex_;
  void prune() {
    for (auto it = entries_.begin(); it != entries_.end();) {
      if (it->second.identity.expired()) {
        bytes_ -= it->second.json.size(); it = entries_.erase(it);
      } else ++it;
    }
  }
 public:
  std::atomic<unsigned> builds{0};
  bool capture(const Opaque& object, const std::string& json) {
    if (!object || json.empty() || json.size() > 16 * 1024 || json.find('\0') != std::string::npos) return false;
    std::lock_guard<std::mutex> lock(mutex_);
    prune();
    auto existing = entries_.find(object.get());
    const std::size_t old = existing == entries_.end() ? 0 : existing->second.json.size();
    if ((existing == entries_.end() && entries_.size() >= 16) ||
        json.size() > 128 * 1024 - (bytes_ - old)) return false;
    entries_[object.get()] = {object, json};
    bytes_ = bytes_ - old + json.size(); ++builds; return true;
  }
  bool take(const Opaque& object, std::string& json) {
    std::lock_guard<std::mutex> lock(mutex_);
    auto it = entries_.find(object.get());
    if (it == entries_.end()) return false;
    const Opaque identity = it->second.identity.lock();
    const bool same = identity && identity.get() == object.get() &&
        !identity.owner_before(object) && !object.owner_before(identity);
    bytes_ -= it->second.json.size();
    if (same) json.swap(it->second.json);
    entries_.erase(it); return same;
  }
  std::size_t size() {
    std::lock_guard<std::mutex> lock(mutex_); prune(); return entries_.size();
  }
  void clear() {
    std::lock_guard<std::mutex> lock(mutex_); entries_.clear(); bytes_ = 0;
  }
};

// Do not rely on executable .init_array with the research runner's manually
// linked modern Scrt1 + stock glibc 2.25 startup. An unconstructed global map
// has a null begin pointer rather than its empty-tree sentinel (gdb evidence
// from factory smoke attempt 3). Construct this explicitly in main instead.
InstructionCapture* capture_state = nullptr;
Builder sdk_instruction_build = nullptr;

bool http_url(const std::string& url) {
  if (url.size() > 4096 || url.find('\0') != std::string::npos) return false;
  const std::size_t scheme = url.compare(0, 8, "https://") == 0 ? 8 :
                             url.compare(0, 7, "http://") == 0 ? 7 : 0;
  if (!scheme || url.size() <= scheme || url[scheme] == '/' || url[scheme] == '?' || url[scheme] == '#') return false;
  for (const unsigned char c : url) if (c <= 0x20 || c == 0x7f) return false;
  return true;
}

class InstructionAdapter final : public Capability {
  const std::string name_;
  const ToJson to_json_;
  std::mutex request_mutex_;
  std::string expected_request_, private_url_;
  bool url_ready_ = false;
 public:
  std::atomic<unsigned> urls{0}, rejected{0}, binary_rejected{0};
  std::atomic<unsigned> association_rejected{0};
  std::atomic<std::uint64_t> url_received_ms{0};
  InstructionAdapter(std::string name, ToJson to_json)
      : name_(std::move(name)), to_json_(to_json) {}
  const std::string& getName() const noexcept override { return name_; }
  void arm_request(const std::string& id) {
    std::lock_guard<std::mutex> lock(request_mutex_);
    expected_request_ = id;
    lx06_native_sdk::capability_detail::wipe(private_url_);
    url_ready_ = false; url_received_ms.store(0);
  }
  void clear_private_url() {
    std::lock_guard<std::mutex> lock(request_mutex_);
    lx06_native_sdk::capability_detail::wipe(private_url_);
    expected_request_.clear(); url_ready_ = false;
  }
  bool take_url(std::string& out) {
    std::lock_guard<std::mutex> lock(request_mutex_);
    if (!url_ready_) return false;
    out.swap(private_url_);
    expected_request_.clear(); url_ready_ = false;
    return true;
  }
  virtual bool process(Opaque& instruction) noexcept {
    try {
      if (!instruction) { ++rejected; return false; }
      Json::Value json;
      std::string captured;
      const bool captured_ok = capture_state && capture_state->take(instruction, captured);
      const bool parsed = to_json_ ? to_json_(instruction.get(), json) :
          captured_ok && strict_json(captured, json);
      if (!parsed || !json.isObject() || !no_decoded_nul(json)) { ++rejected; return false; }
      const Json::Value& header = json["header"];
      const Json::Value& payload = json["payload"];
      if (!header.isObject() || !header["namespace"].isString() ||
          !header["name"].isString()) { ++rejected; return false; }
      // Unknown instructions have no official callback side effect.
      if (header["namespace"].asString() != "SpeechSynthesizer" ||
          header["name"].asString() != "Speak") return true;
      if (!payload.isObject() || !payload["url"].isString() ||
          !http_url(payload["url"].asString())) { ++rejected; return false; }
      for (const char* key : {"id", "dialog_id", "request_id"}) {
        if (header.isMember(key)) {
          if (!header[key].isString() || header[key].asString().size() > 128) {
            ++rejected; return false;
          }
        }
      }
      std::lock_guard<std::mutex> lock(request_mutex_);
      // Only this request's dialog_id authorizes the URL. Callbacks only
      // store one bounded result; main alone writes IPC or touches Engine.
      if (expected_request_.empty() || !header["dialog_id"].isString() ||
          header["dialog_id"].asString() != expected_request_ ||
          (header.isMember("request_id") &&
           header["request_id"].asString() != expected_request_) || url_ready_) {
        ++association_rejected; return false;
      }
      private_url_ = payload["url"].asString(); url_ready_ = true;
      url_received_ms.store(now_ms());
      ++urls; return true;
    } catch (...) { ++rejected; return false; }
  }
  virtual bool process(const std::uint8_t*, std::uint32_t) noexcept {
    ++binary_rejected; return false;
  }
};

struct EngineSlots {
  // Exact SDK ELF symbol _ZTVN4aivs6EngineE has st_size=104 (0x68):
  // 2 metadata words + 24 function words on ARM32. The external fingerprint
  // runner must check this symbol size as well as the exact library hash.
  static constexpr int kBaseMethodSlots = 24;
  static constexpr unsigned kBaseSymbolBytes = 104;
  int reg = -1, start = -1, post = -1, release = -1;
  void *reg_stub = nullptr, *start_stub = nullptr, *post_stub = nullptr, *release_stub = nullptr;
  void* sdk_base = nullptr;
  bool resolve(void* sdk) {
    void** table = static_cast<void**>(dlsym(sdk, kEngineVtable));
    reg_stub = dlsym(sdk, kRegister); start_stub = dlsym(sdk, kStart);
    post_stub = dlsym(sdk, kPost); release_stub = dlsym(sdk, kRelease);
    if (!table || !reg_stub || !start_stub || !post_stub || !release_stub) return false;
    Dl_info identity{};
    if (!dladdr(dlsym(sdk, kFactory), &identity) || !identity.dli_fbase) return false;
    sdk_base = identity.dli_fbase;
    if (!dladdr(table, &identity) || identity.dli_fbase != sdk_base) return false;
    for (int i = 0; i < kBaseMethodSlots; ++i) {
      if (table[i + 2] == reg_stub) { if (reg >= 0) return false; reg = i; }
      if (table[i + 2] == start_stub) { if (start >= 0) return false; start = i; }
      if (table[i + 2] == post_stub) { if (post >= 0) return false; post = i; }
      if (table[i + 2] == release_stub) { if (release >= 0) return false; release = i; }
    }
    return reg >= 0 && start >= 0 && post >= 0 && release >= 0;
  }
  bool actual(void* object) const {
    if (!object) return false;
    void** table = *static_cast<void***>(object);
    if (!(table && table[reg] && table[reg] != reg_stub &&
        table[start] && table[start] != start_stub && table[post] && table[post] != post_stub &&
        table[release] && table[release] != release_stub)) return false;
    Dl_info identity{};
    if (!dladdr(table, &identity) || identity.dli_fbase != sdk_base) return false;
    for (const int slot : {reg, start, post, release})
      if (!dladdr(table[slot], &identity) || identity.dli_fbase != sdk_base) return false;
    return true;
  }
};

// The state deliberately outlives all early failure paths. On an unknown SDK
// lifecycle, _exit reclaims the isolated process rather than guessing cleanup.
struct WorkerState {
  GuardedSpan config_span, client_span;
  Opaque config, client, engine;
  std::shared_ptr<lx06_native_sdk::NominatedCacheMiioAuth> auth;
  lx06_native_sdk::AuthDiagnostics auth_diagnostics{};
  std::shared_ptr<lx06_native_sdk::MemoryStorage> storage;
  std::shared_ptr<InstructionAdapter> instruction;
  EngineSlots slots;
  Release actual_release = nullptr;
  bool release_started = false;
  bool factory_created = false, released = false, engine_reclaimed = false;
  bool url_probe = false, start_called = false, started = false, post_called = false, posted = false;
  unsigned post_delay_ms = 0;
  std::string event_id;
  Opaque probe_event;
  std::uint64_t start_enter_ms = 0, start_return_ms = 0, post_ms = 0;
  bool registered_auth = false, registered_storage = false, registered_instruction = false;
  bool capture_selftest = false, client_destroyed = false, client_guards = true;
  unsigned private_urls_sent = 0;
};

void cleanup_known_engine(WorkerState& state) {
  if (state.engine && state.actual_release && !state.release_started) {
    state.release_started = true;
    state.actual_release(state.engine.get());
    state.released = true;
  }
  if (state.engine && state.released) {
    std::weak_ptr<void> retired = state.engine;
    state.engine.reset();
    state.engine_reclaimed = retired.expired();
  }
  if (state.released && state.engine_reclaimed) {
    // Capture only counters and policy flags after the SDK has joined its
    // threads. Never serialize cache contents or the nominated directory.
    if (state.auth) state.auth_diagnostics = state.auth->diagnostics();
    state.auth.reset(); state.storage.reset();
    state.client.reset();
    state.config.reset(); // Deliberate no-op Config deleter, research only.
    state.probe_event.reset();
    if (state.instruction) state.instruction->clear_private_url();
    if (capture_state) capture_state->clear();
  }
}

bool sdk_name(void* sdk, const char* symbol, std::string& name) {
  const auto* value = static_cast<const std::string*>(dlsym(sdk, symbol));
  if (!value || value->empty() || value->size() > 128 || value->find('\0') != std::string::npos) return false;
  name = *value; return true;
}

[[noreturn]] void finish(IpcOutput& output, WorkerState& state, const char* status, int code) {
  try { cleanup_known_engine(state); }
  catch (...) { status = "cleanup_exception"; code = 1; }
  Json::Value result(Json::objectValue);
  result["type"] = "native_session_worker_result";
  result["mode"] = "session_worker";
  result["monotonic_ms"] = Json::UInt64(now_ms());
  result["status"] = status; result["passed"] = code == 0;
  result["sdk_fingerprint_policy"] = "external runner must verify exact hash";
  result["factory_type"] = 2;
  result["factory_created"] = state.factory_created;
  result["engine_released"] = state.released;
  result["engine_reclaimed"] = state.engine_reclaimed;
  result["registered"]["auth"] = state.registered_auth;
  result["registered"]["storage"] = state.registered_storage;
  result["registered"]["instruction"] = state.registered_instruction;
  result["slots"]["register"] = state.slots.reg;
  result["slots"]["start"] = state.slots.start;
  result["slots"]["post"] = state.slots.post;
  result["slots"]["release"] = state.slots.release;
  result["engine_base_vtable_expected_symbol_bytes"] = EngineSlots::kBaseSymbolBytes;
  result["start_called"] = state.start_called; result["post_called"] = state.post_called;
  result["start_returned_true"] = state.started; result["post_returned_true"] = state.posted;
  result["credential_file_reads_allowed"] = state.url_probe;
  // Failure paths before release can retain the capability. diagnostics()
  // is a synchronized value snapshot and contains no credential material.
  const auto auth_diagnostics = state.auth ? state.auth->diagnostics() : state.auth_diagnostics;
  Json::Value diagnostics(Json::objectValue);
  diagnostics["token_calls"] = Json::UInt64(auth_diagnostics.token_calls);
  diagnostics["token_success"] = Json::UInt64(auth_diagnostics.token_success);
  diagnostics["force_refresh_calls"] = Json::UInt64(auth_diagnostics.force_refresh_calls);
  diagnostics["state_calls"] = Json::UInt64(auth_diagnostics.state_calls);
  diagnostics["last_state"] = auth_diagnostics.last_state;
  diagnostics["oauth_code_calls"] = Json::UInt64(auth_diagnostics.oauth_code_calls);
  diagnostics["expiry_calls"] = Json::UInt64(auth_diagnostics.expiry_calls);
  diagnostics["authorization_token_calls"] = Json::UInt64(auth_diagnostics.authorization_token_calls);
  diagnostics["cache_reads_enabled"] = auth_diagnostics.cache_reads_enabled;
  diagnostics["nominated_policy_enabled"] = auth_diagnostics.nominated_policy_enabled;
  diagnostics["token_file_ok"] = auth_diagnostics.token_file_ok;
  diagnostics["session_file_ok"] = auth_diagnostics.session_file_ok;
  diagnostics["parent_exception_used"] = auth_diagnostics.parent_exception_used;
  diagnostics["file_policy_rejected"] = auth_diagnostics.file_policy_rejected;
  result["sdk_auth_diagnostics"] = diagnostics;
  result["post_delay_ms"] = state.post_delay_ms;
  if (state.url_probe) {
    result["event_id"] = state.event_id;
    result["timing"]["start_enter_ms"] = Json::UInt64(state.start_enter_ms);
    result["timing"]["start_return_ms"] = Json::UInt64(state.start_return_ms);
    result["timing"]["post_ms"] = Json::UInt64(state.post_ms);
    result["connection_confirmed"] = false;
    result["audio_downloaded"] = false; result["audio_played"] = false;
    result["url_payload_exported_to_stdout"] = false;
    result["private_urls_sent"] = state.private_urls_sent;
  }
  result["capture_selftest"] = state.capture_selftest;
  result["capture_selftest_uses_direct_mock_callback"] = !state.url_probe;
  result["sdk_internal_build_interposition_proven"] = state.url_probe && state.instruction &&
      state.instruction->urls.load() != 0 && capture_state && capture_state->builds.load() != 0;
  result["client_destroyed"] = state.client_destroyed;
  result["client_guards_ok"] = state.client_guards;
  result["config_guards_ok"] = state.config_span.base ? state.config_span.guards() : true;
  result["config_research_keepalive"] = true;
  result["production_deleter"] = false;
  result["capture_entries_remaining"] = Json::UInt(capture_state ? capture_state->size() : 0);
  if (state.instruction) {
    result["instruction_urls"] = state.instruction->urls.load();
    result["binary_rejected"] = state.instruction->binary_rejected.load();
    result["instruction_rejected"] = state.instruction->rejected.load();
    result["association_rejected"] = state.instruction->association_rejected.load();
    result["url_received_ms"] = Json::UInt64(state.instruction->url_received_ms.load());
  }
  if (!output.emit(result)) code = 1;
  std::fflush(stdout); std::fflush(stderr); _exit(code);
}

bool make_event_id(std::string& id) {
  const int fd = open("/dev/urandom", O_RDONLY | O_CLOEXEC);
  if (fd < 0) return false;
  unsigned char nonce[16];
  std::size_t have = 0;
  while (have < sizeof(nonce)) {
    const ssize_t n = read(fd, nonce + have, sizeof(nonce) - have);
    if (n < 0 && errno == EINTR && !cancel_requested) continue;
    if (n <= 0 || cancel_requested) { close(fd); return false; }
    have += static_cast<std::size_t>(n);
  }
  close(fd);
  constexpr char hex[] = "0123456789abcdef";
  id = "lx06-native-tts-";
  for (const unsigned char byte : nonce) { id += hex[byte >> 4]; id += hex[byte & 15]; }
  return true;
}

std::string probe_event_json(const std::string& id, const std::string& text) {
  Json::Value event(Json::objectValue);
  event["header"]["id"] = id;
  event["header"]["namespace"] = "SpeechSynthesizer";
  event["header"]["name"] = "Synthesize";
  // Only bounded validated UTF-8 text; no caller-supplied Event JSON.
  event["payload"]["text"] = text;
  event["payload"]["tts"]["codec"] = "MP3";
  event["payload"]["tts"]["audio_type"] = "URL";
  event["payload"]["tts"]["lang"] = "zh-CN";
  event["payload"]["need_avatar"] = false;
  Json::FastWriter writer;
  return writer.write(event);
}

class SessionChannel {
  int fd_;
 public:
  explicit SessionChannel(int fd) : fd_(fd) {}
  bool validate() {
    int type = 0; socklen_t bytes = sizeof(type);
    struct ucred peer{}; socklen_t peer_bytes = sizeof(peer);
    if (fd_ < 3 || getsockopt(fd_, SOL_SOCKET, SO_TYPE, &type, &bytes) ||
        bytes != sizeof(type) || type != SOCK_SEQPACKET ||
        getsockopt(fd_, SOL_SOCKET, SO_PEERCRED, &peer, &peer_bytes) ||
        peer_bytes != sizeof(peer) || peer.uid != 0 || geteuid() != 0) return false;
    sockaddr_storage address{}; socklen_t address_bytes = sizeof(address);
    if (getsockname(fd_, reinterpret_cast<sockaddr*>(&address), &address_bytes) ||
        address.ss_family != AF_UNIX) return false;
    const int flags = fcntl(fd_, F_GETFL), descriptor = fcntl(fd_, F_GETFD);
    return flags >= 0 && descriptor >= 0 &&
        fcntl(fd_, F_SETFL, flags | O_NONBLOCK) == 0 &&
        fcntl(fd_, F_SETFD, descriptor | FD_CLOEXEC) == 0;
  }
  bool send(unsigned type, std::uint64_t id, std::uint64_t generation,
            unsigned code = NTTS_OK, const std::string& payload = {}) {
    if (payload.size() > NTTS_MAX_PAYLOAD) return false;
    unsigned char packet[NTTS_MAX_PACKET];
    ntts_header header{static_cast<std::uint16_t>(type), id, generation,
                       static_cast<std::uint32_t>(payload.size()), code};
    ntts_encode(packet, &header);
    if (!payload.empty()) std::memcpy(packet + NTTS_HEADER_BYTES, payload.data(), payload.size());
    const std::size_t bytes = NTTS_HEADER_BYTES + payload.size();
    const std::uint64_t deadline = now_ms() + 250;
    for (;;) {
      const ssize_t sent = ::send(fd_, packet, bytes, MSG_DONTWAIT | MSG_NOSIGNAL);
      if (sent == static_cast<ssize_t>(bytes)) return true;
      if (sent < 0 && errno == EINTR && !cancel_requested) continue;
      if (sent < 0 && (errno == EAGAIN || errno == EWOULDBLOCK) &&
          !cancel_requested && now_ms() < deadline) {
        pollfd item{fd_, POLLOUT, 0};
        if (poll(&item, 1, 10) >= 0) continue;
        if (errno == EINTR) continue;
      }
      return false;
    }
  }
  // 1 complete frame, 0 no frame yet, -1 malformed/IO, -2 owner EOF.
  int receive(ntts_header& header, std::string& payload) {
    unsigned char packet[NTTS_MAX_PACKET];
    iovec part{packet, sizeof(packet)}; msghdr message{};
    message.msg_iov = &part; message.msg_iovlen = 1;
    const ssize_t bytes = recvmsg(fd_, &message, MSG_DONTWAIT | MSG_CMSG_CLOEXEC);
    if (bytes < 0 && (errno == EAGAIN || errno == EWOULDBLOCK || errno == EINTR)) return 0;
    if (bytes == 0) return -2;
    if (bytes < 0 || (message.msg_flags & (MSG_TRUNC | MSG_CTRUNC)) ||
        ntts_decode(packet, static_cast<std::size_t>(bytes), &header)) return -1;
    payload.assign(reinterpret_cast<char*>(packet + NTTS_HEADER_BYTES), header.payload_len);
    return 1;
  }
  bool wait() {
    pollfd item{fd_, POLLIN, 0};
    const int n = poll(&item, 1, 10);
    return n >= 0 || errno == EINTR;
  }
};

struct Inflight {
  bool active = false, cancelled = false;
  std::uint64_t id = 0, generation = 0, deadline = 0;
};

// Main is the sole Engine owner. SDK callbacks store one URL under their
// short mutex; they never send IPC, call Engine, download, or play audio.
[[noreturn]] void session_loop(SessionChannel& channel, IpcOutput& output,
                             WorkerState& state, Builder event_build) {
  std::uint64_t floor = NTTS_DEFAULT_GENERATION;
  Inflight flight;
  if (!channel.send(NTTS_READY, 0, floor)) finish(output, state, "ready_ipc_failed", 1);
  while (!cancel_requested) {
    // Drain controls before consuming a URL so an already queued cancellation
    // takes precedence. The broker and player also fence every generation.
    for (unsigned batch = 0; batch < 16; ++batch) {
      ntts_header header{}; std::string payload;
      const int got = channel.receive(header, payload);
      if (!got) break;
      if (got == -2) finish(output, state, "owner_closed", 0);
      if (got < 0) {
        channel.send(NTTS_STATUS, 0, floor, NTTS_PROTOCOL);
        finish(output, state, "invalid_control_frame", 2);
      }
      if (header.code != NTTS_OK) {
        channel.send(NTTS_STATUS, header.request_id, header.generation, NTTS_PROTOCOL);
        finish(output, state, "invalid_control_code", 2);
      }
      if (header.type == NTTS_END && payload.empty())
        finish(output, state, "session_ended", 0);
      if (header.type == NTTS_ADVANCE && payload.empty() && !header.request_id && header.generation) {
        floor = std::max(floor, header.generation);
        if (flight.active && flight.generation < floor) flight.cancelled = true;
        continue;
      }
      if (header.type == NTTS_CANCEL && payload.empty() && header.request_id && header.generation) {
        if (flight.active && flight.id == header.request_id && flight.generation == header.generation)
          flight.cancelled = true;
        else if (!channel.send(NTTS_STATUS, header.request_id, header.generation, NTTS_CANCELLED))
          finish(output, state, "cancel_ipc_failed", 1);
        continue;
      }
      if (header.type != NTTS_REQUEST || !header.request_id || !header.generation ||
          !ntts_text_valid(reinterpret_cast<const unsigned char*>(payload.data()), payload.size())) {
        channel.send(NTTS_STATUS, header.request_id, header.generation, NTTS_PROTOCOL);
        finish(output, state, "invalid_request", 2);
      }
      if (header.generation < floor) {
        if (!channel.send(NTTS_STATUS, header.request_id, header.generation, NTTS_CANCELLED))
          finish(output, state, "stale_ipc_failed", 1);
        continue;
      }
      if (flight.active) {
        // A conforming broker owns the two-entry pending queue. Never queue
        // text here or destroy the existing inflight on a second request.
        if (!channel.send(NTTS_STATUS, header.request_id, header.generation, NTTS_UNAVAILABLE))
          finish(output, state, "busy_ipc_failed", 1);
        continue;
      }
      floor = std::max(floor, header.generation);
      state.event_id.clear(); state.probe_event.reset();
      if (!make_event_id(state.event_id)) {
        if (!channel.send(NTTS_STATUS, header.request_id, header.generation, NTTS_UNAVAILABLE))
          finish(output, state, "event_id_ipc_failed", 1);
        continue;
      }
      state.instruction->arm_request(state.event_id);
      const std::string event_json = probe_event_json(state.event_id, payload);
      lx06_native_sdk::capability_detail::wipe(payload);
      if (!event_build(event_json, state.probe_event) || !state.probe_event) {
        state.instruction->clear_private_url(); state.probe_event.reset();
        if (!channel.send(NTTS_STATUS, header.request_id, header.generation, NTTS_UNAVAILABLE))
          finish(output, state, "event_build_ipc_failed", 1);
        continue;
      }
      flight = {true, false, header.request_id, header.generation, now_ms() + 8000};
      // POSTED is an attempted-post fence, sent immediately before the call:
      // a worker crash after this point must never trigger legacy resynthesis.
      if (!channel.send(NTTS_POSTED, flight.id, flight.generation))
        finish(output, state, "posted_ipc_failed", 1);
      void** table = *static_cast<void***>(state.engine.get());
      const auto post = reinterpret_cast<Post>(table[state.slots.post]);
      state.post_called = true; state.post_ms = now_ms();
      state.posted = post(state.engine.get(), state.probe_event);
      if (!state.posted) {
        state.instruction->clear_private_url(); state.probe_event.reset();
        if (!channel.send(NTTS_STATUS, flight.id, flight.generation, NTTS_AFTER_POST_FAILURE))
          finish(output, state, "post_failure_ipc_failed", 1);
        flight = {};
      }
    }
    if (flight.active) {
      lx06_native_sdk::capability_detail::Secret result;
      const bool got_url = state.instruction->take_url(result.value);
      const bool expired = now_ms() >= flight.deadline;
      if (got_url || expired) {
        const bool cancelled = flight.cancelled || flight.generation < floor;
        const bool within_deadline = got_url && state.instruction->url_received_ms.load() <= flight.deadline;
        const bool valid = got_url && ntts_url_valid(
            reinterpret_cast<const unsigned char*>(result.value.data()), result.value.size());
        const bool sent = !cancelled && valid && within_deadline ?
            channel.send(NTTS_URL, flight.id, flight.generation, NTTS_OK, result.value) :
            channel.send(NTTS_STATUS, flight.id, flight.generation,
                         cancelled ? NTTS_CANCELLED : NTTS_AFTER_POST_FAILURE);
        if (!sent) finish(output, state, "result_ipc_failed", 1);
        if (!cancelled && valid && within_deadline) ++state.private_urls_sent;
        state.instruction->clear_private_url(); state.probe_event.reset(); flight = {};
      }
    }
    if (!channel.wait()) finish(output, state, "control_poll_failed", 1);
  }
  finish(output, state, "session_cancelled", 0);
}
} // namespace

// A real exported symbol, not a mangled-name dlsym guess or a private pointer
// read. The SDK's original build owns allocation and the shared_ptr deleter.
extern "C" __attribute__((visibility("default")))
bool lx06_capture_instruction_build(const std::string&, Opaque&)
    asm(LX06_INSTRUCTION_BUILD);
extern "C" bool lx06_capture_instruction_build(const std::string& json, Opaque& output) {
  try {
    if (!sdk_instruction_build || !capture_state || json.empty() || json.size() > 16 * 1024 ||
        json.find('\0') != std::string::npos) return false;
    if (!sdk_instruction_build(json, output) || !output) return false;
    if (!capture_state->capture(output, json)) { output.reset(); return false; }
    return true;
  } catch (...) { return false; }
}

int main(int argc, char** argv) {
  const struct rlimit no_core = {0, 0};
  if (setrlimit(RLIMIT_CORE, &no_core) != 0) _exit(2);
  std::signal(SIGPIPE, SIG_IGN);
  std::signal(SIGTERM, on_termination);
  std::signal(SIGINT, on_termination);
  IpcOutput output;
  WorkerState* state = new WorkerState;
  if (!output.ready() || !suppress_sdk_output()) _exit(2);
  try {
    capture_state = new InstructionCapture;
    Options options;
    if (!parse_options(argc, argv, options))
      finish(output, *state, "invalid_arguments", 2);
    SessionChannel channel(options.control_fd);
    if (!channel.validate()) finish(output, *state, "invalid_private_channel", 2);
    state->url_probe = true;
    if (sizeof(void*) != 4 || sizeof(Json::Value) != 24 || sizeof(std::string) != 24 || sizeof(Opaque) != 8)
      finish(output, *state, "unsupported_abi", 2);
    std::string input;
    Json::Value snapshot;
    if (!read_input(input) || !strict_json(input, snapshot) || !snapshot_schema(snapshot))
      finish(output, *state, "invalid_snapshot", 2);
    output.phase("snapshot_validated");
    void* sdk = dlopen(argv[2], RTLD_NOW | RTLD_LOCAL);
    if (!sdk) finish(output, *state, "sdk_load_failed", 3);
    const auto ctor = reinterpret_cast<Ctor>(dlsym(sdk, lx06_native_config::kConfigCtor));
    const auto from_json = reinterpret_cast<FromJson>(dlsym(sdk, kClientFromJson));
    void* client_vtable = dlsym(sdk, kClientVtable);
    const auto factory = reinterpret_cast<Factory>(dlsym(sdk, kFactory));
    sdk_instruction_build = reinterpret_cast<Builder>(dlsym(sdk, LX06_INSTRUCTION_BUILD));
    const auto instruction_to_json = reinterpret_cast<ToJson>(dlsym(sdk, kInstructionToJson));
    if (!ctor || !from_json || !client_vtable || !factory || !sdk_instruction_build || !state->slots.resolve(sdk))
      finish(output, *state, "required_symbol_missing", 3);
    if (sdk_instruction_build == &lx06_capture_instruction_build)
      finish(output, *state, "instruction_build_resolution_recursive", 3);
    Dl_info builder_identity{};
    if (!dladdr(reinterpret_cast<void*>(sdk_instruction_build), &builder_identity) ||
        builder_identity.dli_fbase != state->slots.sdk_base)
      finish(output, *state, "instruction_build_not_from_checked_sdk", 3);
    lx06_native_config::ConfigSnapshot config_io(sdk);
    if (!config_io.ready()) finish(output, *state, "config_interface_unavailable", 3);
    state->config_span = GuardedSpan::allocate(kConfigBytes);
    ctor(state->config_span.object);
    state->config = Opaque(state->config_span.object, [](void*) {});
    if (!config_io.restore(state->config.get(), snapshot["config"]) || !state->config_span.guards())
      finish(output, *state, "config_restore_failed", 4);
    state->client_span = GuardedSpan::allocate(kClientBytes);
    std::memset(state->client_span.object, 0, kClientBytes);
    void** address_point = reinterpret_cast<void**>(static_cast<unsigned char*>(client_vtable) + 8);
    if (!address_point[0] || !address_point[1]) finish(output, *state, "client_destructor_missing", 3);
    std::memcpy(state->client_span.object, &address_point, sizeof(address_point));
    const D1 d1 = reinterpret_cast<D1>(address_point[0]);
    state->client = Opaque(state->client_span.object, [state, d1](void* object) {
      state->client_guards = state->client_span.guards();
      d1(object);
      state->client_guards = state->client_span.guards() && state->client_guards;
      ::operator delete(state->client_span.base);
      state->client_span.base = nullptr; state->client_span.object = nullptr;
      state->client_destroyed = true;
    });
    if (!from_json(state->client.get(), snapshot["client"]) || !state->client_span.guards())
      finish(output, *state, "client_restore_failed", 4);
    std::string auth_name, storage_name, instruction_name;
    if (!sdk_name(sdk, kAuthName, auth_name) || !sdk_name(sdk, kStorageName, storage_name) ||
        !sdk_name(sdk, kInstructionName, instruction_name))
      finish(output, *state, "capability_name_missing", 3);
    state->auth = std::make_shared<lx06_native_sdk::NominatedCacheMiioAuth>(auth_name, true,
        lx06_native_sdk::CacheDirectoryPolicy::AllowRootOwnedNominatedMiioDirectory, "/data/miio");
    state->storage = std::make_shared<lx06_native_sdk::MemoryStorage>(storage_name);
    state->instruction = std::make_shared<InstructionAdapter>(instruction_name, instruction_to_json);
    output.phase("independent_objects_ready");
    state->engine = factory(state->config, state->client, 2);
    state->factory_created = static_cast<bool>(state->engine);
    output.phase("factory_returned", state->factory_created);
    if (!state->engine) finish(output, *state, "factory_returned_empty", 5);
    if (!state->slots.actual(state->engine.get()))
      finish(output, *state, "engine_actual_vslots_invalid", 5);
    void** table = *static_cast<void***>(state->engine.get());
    const auto reg = reinterpret_cast<Register>(table[state->slots.reg]);
    state->actual_release = reinterpret_cast<Release>(table[state->slots.release]);
    state->registered_auth = reg(state->engine.get(), state->auth);
    state->registered_instruction = reg(state->engine.get(), state->instruction);
    state->registered_storage = reg(state->engine.get(), state->storage);
    output.phase("capabilities_registered", state->registered_auth &&
                 state->registered_instruction && state->registered_storage);
    if (!state->registered_auth || !state->registered_instruction || !state->registered_storage) {
      channel.send(NTTS_STATUS, 0, NTTS_DEFAULT_GENERATION, NTTS_UNAVAILABLE);
      finish(output, *state, "capability_registration_failed", 1);
    }
    const auto event_build = reinterpret_cast<Builder>(dlsym(sdk, kEventBuild));
    if (!event_build) {
      channel.send(NTTS_STATUS, 0, NTTS_DEFAULT_GENERATION, NTTS_UNAVAILABLE);
      finish(output, *state, "event_preparation_failed", 1);
    }
    state->start_enter_ms = now_ms(); state->start_called = true;
    const auto start_engine = reinterpret_cast<Start>(table[state->slots.start]);
    state->started = start_engine(state->engine.get());
    state->start_return_ms = now_ms();
    output.phase("engine_start_returned", state->started);
    if (!state->started) {
      channel.send(NTTS_STATUS, 0, NTTS_DEFAULT_GENERATION, NTTS_UNAVAILABLE);
      finish(output, *state, "engine_start_failed", 1);
    }
    // Snapshot and parse tree never leave process memory or survive session
    // shutdown. The independent Config/Client objects now own restored data.
    lx06_native_sdk::capability_detail::wipe(input);
    snapshot = Json::Value();
    session_loop(channel, output, *state, event_build);
  } catch (...) {
    try { cleanup_known_engine(*state); } catch (...) {}
    finish(output, *state, "exception", 1);
  }
}
