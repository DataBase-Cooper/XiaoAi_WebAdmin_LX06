/* Offline ARM ABI harness; never create an Engine or read an account record.
 *
 * The SDK owns Event allocation and its shared_ptr deleter. Only the verified
 * named build/toJson entry points cross the boundary; no AIVS class layout is
 * declared here. Json::Value comes from the real JsonCpp 1.8.4 headers and its
 * methods must be linked to the same SDK, not a host JsonCpp implementation.
 */
#ifdef __arm__
// GCC 12's shared_ptr headers otherwise require glibc 2.32. The target has
// glibc 2.25: use a private always-multithreaded flag, not libc interposition.
#define __libc_single_threaded lx06_roundtrip_single_threaded
#endif
#include <memory>
#ifdef __arm__
#undef __libc_single_threaded
extern "C" {
__attribute__((visibility("hidden"))) char lx06_roundtrip_single_threaded = 0;
}
#endif

#include <json/value.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <dlfcn.h>
#include <fcntl.h>
#include <string>
#include <unistd.h>

#ifdef __arm__
static_assert(sizeof(Json::Value) == 24, "Unexpected ARM JsonCpp 1.8.4 ABI");
static_assert(sizeof(std::shared_ptr<void>) == 8, "Unexpected ARM shared_ptr ABI");
static_assert(sizeof(std::string) == 24, "Unexpected ARM C++11 string ABI");
#endif

namespace {
constexpr std::size_t kMaxInput = 16 * 1024;
constexpr const char kBuildEvent[] =
    "_ZN4aivs5Event5buildERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEERSt10shared_ptrIS0_E";
constexpr const char kEventToJson[] =
    "_ZNK4aivs5Event6toJsonERN4Json5ValueE";
using BuildEvent = bool (*)(const std::string&, std::shared_ptr<void>&);
using EventToJson = bool (*)(const void*, Json::Value&);

void report(const char* build, const char* tojson) {
  std::fprintf(stderr,
      "build=%s tojson=%s sizeof_json=%zu sizeof_shared_ptr=%zu sizeof_string=%zu\n",
      build, tojson, sizeof(Json::Value), sizeof(std::shared_ptr<void>),
      sizeof(std::string));
}

// Keep SDK diagnostics, including a possible rejected input echo, out of both
// output streams. /dev/null is the only file this harness opens itself.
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

bool read_input(std::string& input) {
  char buffer[1024];
  for (;;) {
    const ssize_t count = read(STDIN_FILENO, buffer, sizeof(buffer));
    if (count == 0) return true;
    if (count < 0) {
      if (errno == EINTR) continue;
      return false;
    }
    const std::size_t size = static_cast<std::size_t>(count);
    if (size > kMaxInput - input.size() || std::memchr(buffer, '\0', size))
      return false;
    // Preserve the complete JSON, including whitespace and Unicode bytes.
    input.append(buffer, size);
  }
}

int roundtrip(void* library, const std::string& input) {
  const char* build_status = "not_run";
  const char* json_status = "not_run";
  std::string serialized;
  int result = 3;
  try {
    auto build = reinterpret_cast<BuildEvent>(dlsym(library, kBuildEvent));
    auto to_json = reinterpret_cast<EventToJson>(dlsym(library, kEventToJson));
    if (!build || !to_json) build_status = "symbol_missing";
    if (build && to_json) {
      QuietSdkOutput quiet;
      if (!quiet.ready()) build_status = "output_unavailable";
      if (quiet.ready()) {
        std::shared_ptr<void> event;
        build_status = "failed";
        if (build(input, event) && event) {
          build_status = "ok";
          Json::Value json;
          json_status = "failed";
          if (to_json(event.get(), json)) {
            json_status = "ok";
            serialized = json.toStyledString();
            result = 0;
          }
        }
        // json and the SDK-owned Event are destroyed before output restores,
        // and before main closes its dlopen reference.
      }
    }
  } catch (...) {
    // Exception messages may contain input: only fixed status labels escape.
    result = 3;
  }
  report(build_status, json_status);
  if (result == 0) {
    if (std::fwrite(serialized.data(), 1, serialized.size(), stdout) !=
            serialized.size() || std::fflush(stdout) != 0)
      result = 4;
  }
  return result;
}
}  // namespace

int main(int argc, char** argv) {
  std::string input;
  try {
    if (argc != 2 || !read_input(input)) {
      report("not_run", "not_run");
      return 2;
    }
  } catch (...) {
    report("not_run", "not_run");
    return 2;
  }
  void* library = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
  if (!library) {
    report("library_unavailable", "not_run");
    return 3;
  }
  const int result = roundtrip(library, input);
  dlclose(library);
  return result;
}
