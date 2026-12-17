/* Offline loop/protocol fixtures. No SDK is loaded, no Engine.start/Auth,
 * no real identity, HTTP, audio download, or speaker access. Mock release is
 * deliberately not evidence for the real SDK lifecycle. Child cases _exit.
 */
#define main lx06_unexecuted_session_worker_main
#include "native-tts-session-worker.cpp"
#undef main
#include <stdexcept>
#include <thread>
#include <sys/wait.h>

namespace {
struct MockEvent { std::string id, text; };
struct MockInstruction { std::string id, url; };
const char* const synthetic_url = "https://invalid.example/native-fixture.mp3?fixture-only=1";
std::shared_ptr<InstructionAdapter>* mock_callback = nullptr;

bool fixture_to_json(const void* value, Json::Value& json) {
  const auto& instruction = *static_cast<const MockInstruction*>(value);
  json["header"]["id"] = "fixture-instruction";
  json["header"]["namespace"] = "SpeechSynthesizer";
  json["header"]["name"] = "Speak";
  json["header"]["dialog_id"] = instruction.id;
  json["payload"]["url"] = instruction.url;
  return true;
}
bool fixture_build(const std::string& text, Opaque& event) {
  Json::Value json;
  if (!strict_json(text, json) || json["payload"]["text"].asString() == "BUILDFAIL") return false;
  auto object = std::make_shared<MockEvent>();
  object->id = json["header"]["id"].asString();
  object->text = json["payload"]["text"].asString();
  event = object;
  return true;
}
void fixture_callback(const std::shared_ptr<InstructionAdapter>& callback, const std::string& id) {
  Opaque instruction = std::make_shared<MockInstruction>(MockInstruction{id, synthetic_url});
  callback->process(instruction);
}
bool fixture_post(void*, Opaque& event) {
  const auto data = std::static_pointer_cast<MockEvent>(event);
  if (data->text == "POSTFAIL") return false;
  if (data->text == "NONE") return true;
  const auto callback = *mock_callback;
  if (data->text == "SYNC") fixture_callback(callback, data->id);
  else {
    const std::string id = data->id;
    std::thread([callback, id] {
      poll(nullptr, 0, 120);
      fixture_callback(callback, id);
    }).detach();
  }
  return true;
}
void fixture_release(void*) {}

void require(bool condition, const char* message) {
  if (!condition) throw std::runtime_error(message);
}

class Fixture {
 public:
  pid_t pid = -1;
  int fd = -1, metadata = -1;
  explicit Fixture() {
    int sockets[2], pipefd[2];
    require(socketpair(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0, sockets) == 0, "socketpair");
    require(pipe2(pipefd, O_CLOEXEC) == 0, "metadata_pipe");
    pid = fork(); require(pid >= 0, "fork");
    if (!pid) {
      close(sockets[0]); close(pipefd[0]);
      dup2(pipefd[1], STDOUT_FILENO); close(pipefd[1]);
      const rlimit no_core{0, 0}; setrlimit(RLIMIT_CORE, &no_core);
      std::signal(SIGPIPE, SIG_IGN);
      IpcOutput output;
      suppress_sdk_output();
      WorkerState state;
      state.instruction = std::make_shared<InstructionAdapter>("mock-instruction", fixture_to_json);
      mock_callback = &state.instruction;
      void* methods[1]{reinterpret_cast<void*>(fixture_post)};
      struct MockEngine { void** vptr; } engine{methods};
      state.engine = Opaque(&engine, [](void*) {});
      state.slots.post = 0;
      state.actual_release = fixture_release;
      SessionChannel channel(sockets[1]);
      // Root-only private-channel validation is exercised on root test hosts;
      // the loop itself is also runnable by ordinary unprivileged developers.
      if (geteuid() == 0 && !channel.validate()) _exit(91);
      session_loop(channel, output, state, fixture_build);
    }
    close(sockets[1]); close(pipefd[1]); fd = sockets[0]; metadata = pipefd[0];
    auto header = receive(2000).first;
    require(header.type == NTTS_READY && header.generation == 1 && header.request_id == 0, "ready_frame");
  }
  ~Fixture() {
    if (fd >= 0) close(fd);
    if (metadata >= 0) close(metadata);
    if (pid > 0) { kill(pid, SIGKILL); waitpid(pid, nullptr, 0); }
  }
  void send(unsigned type, std::uint64_t id = 0, std::uint64_t gen = 1,
            const std::string& text = {}, unsigned code = 0) {
    unsigned char packet[NTTS_MAX_PACKET];
    ntts_header header{static_cast<std::uint16_t>(type), id, gen,
                       static_cast<std::uint32_t>(text.size()), code};
    require(text.size() <= NTTS_MAX_PAYLOAD, "fixture_payload_bound");
    ntts_encode(packet, &header);
    std::memcpy(packet + NTTS_HEADER_BYTES, text.data(), text.size());
    require(::send(fd, packet, NTTS_HEADER_BYTES + text.size(), MSG_NOSIGNAL) ==
        static_cast<ssize_t>(NTTS_HEADER_BYTES + text.size()), "send_frame");
  }
  void raw(const std::string& packet) {
    require(::send(fd, packet.data(), packet.size(), MSG_NOSIGNAL) ==
        static_cast<ssize_t>(packet.size()), "send_raw");
  }
  std::pair<ntts_header, std::string> receive(int timeout = 2000) {
    pollfd item{fd, POLLIN, 0}; require(poll(&item, 1, timeout) > 0, "response_timeout");
    unsigned char packet[NTTS_MAX_PACKET];
    const ssize_t n = recv(fd, packet, sizeof(packet), 0);
    ntts_header header{};
    require(n > 0 && ntts_decode(packet, static_cast<std::size_t>(n), &header) == 0, "response_frame");
    return {header, std::string(reinterpret_cast<char*>(packet + NTTS_HEADER_BYTES), header.payload_len)};
  }
  void expect(unsigned type, std::uint64_t id, std::uint64_t gen, unsigned code = 0, int timeout = 2000) {
    auto frame = receive(timeout);
    require(frame.first.type == type && frame.first.request_id == id &&
        frame.first.generation == gen && frame.first.code == code, "response_contract");
    if (type == NTTS_URL) require(frame.second == synthetic_url, "private_url_payload");
    else require(frame.second.empty(), "non_url_payload_empty");
  }
  void stop(bool eof = false, int expected_exit = 0) {
    if (!eof) send(NTTS_END);
    close(fd); fd = -1;
    int status = 0;
    const auto deadline = now_ms() + 2500;
    while (waitpid(pid, &status, WNOHANG) == 0) {
      require(now_ms() < deadline, "child_cleanup_timeout"); poll(nullptr, 0, 10);
    }
    pid = -1;
    require(WIFEXITED(status) && WEXITSTATUS(status) == expected_exit, "child_exit_code");
    std::string output; char chunk[4096]; ssize_t n;
    while ((n = read(metadata, chunk, sizeof(chunk))) > 0) output.append(chunk, static_cast<std::size_t>(n));
    require(output.find(synthetic_url) == std::string::npos && output.find("fixture-only") == std::string::npos,
            "url_never_stdout");
    require(output.find("native_session_worker_result") != std::string::npos, "bounded_metadata_result");
    close(metadata); metadata = -1;
  }
};

void run_loop_cases() {
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "SYNC"); f.expect(NTTS_POSTED, 1, 1); f.expect(NTTS_URL, 1, 1);
    f.send(NTTS_REQUEST, 2, 1, "SYNC"); f.expect(NTTS_POSTED, 2, 1); f.expect(NTTS_URL, 2, 1); f.stop(); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "DELAY"); f.expect(NTTS_POSTED, 1, 1);
    f.send(NTTS_CANCEL, 1, 1); f.send(NTTS_CANCEL, 1, 1);
    f.expect(NTTS_STATUS, 1, 1, NTTS_CANCELLED);
    f.send(NTTS_ADVANCE, 0, 2); f.send(NTTS_REQUEST, 2, 2, "DELAY");
    f.expect(NTTS_POSTED, 2, 2);
    f.send(NTTS_CANCEL, 1, 1); f.expect(NTTS_STATUS, 1, 1, NTTS_CANCELLED);
    f.expect(NTTS_URL, 2, 2); f.stop(); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "DELAY"); f.expect(NTTS_POSTED, 1, 1);
    f.send(NTTS_ADVANCE, 0, 5); f.send(NTTS_ADVANCE, 0, 2);
    f.expect(NTTS_STATUS, 1, 1, NTTS_CANCELLED);
    f.send(NTTS_REQUEST, 2, 4, "SYNC"); f.expect(NTTS_STATUS, 2, 4, NTTS_CANCELLED);
    f.send(NTTS_REQUEST, 3, 5, "SYNC"); f.expect(NTTS_POSTED, 3, 5); f.expect(NTTS_URL, 3, 5); f.stop(); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "DELAY"); f.expect(NTTS_POSTED, 1, 1);
    f.send(NTTS_REQUEST, 2, 1, "SYNC"); f.expect(NTTS_STATUS, 2, 1, NTTS_UNAVAILABLE);
    f.expect(NTTS_URL, 1, 1); f.stop(); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "BUILDFAIL"); f.expect(NTTS_STATUS, 1, 1, NTTS_UNAVAILABLE);
    f.send(NTTS_REQUEST, 2, 1, "POSTFAIL"); f.expect(NTTS_POSTED, 2, 1);
    f.expect(NTTS_STATUS, 2, 1, NTTS_AFTER_POST_FAILURE);
    f.send(NTTS_REQUEST, 3, 1, "SYNC"); f.expect(NTTS_POSTED, 3, 1); f.expect(NTTS_URL, 3, 1); f.stop(); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "NONE"); f.expect(NTTS_POSTED, 1, 1);
    f.send(NTTS_CANCEL, 1, 1); f.expect(NTTS_STATUS, 1, 1, NTTS_CANCELLED, 9000);
    f.send(NTTS_REQUEST, 2, 2, "SYNC"); f.expect(NTTS_POSTED, 2, 2); f.expect(NTTS_URL, 2, 2); f.stop(); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "NONE"); f.expect(NTTS_POSTED, 1, 1);
    f.expect(NTTS_STATUS, 1, 1, NTTS_AFTER_POST_FAILURE, 9000); f.stop(); }
  { Fixture f; f.stop(true); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, "NONE"); f.expect(NTTS_POSTED, 1, 1);
    const auto began = now_ms(); f.stop(); require(now_ms() - began < 1500, "end_does_not_wait_deadline"); }
  { Fixture f;
    f.raw("invalid"); f.expect(NTTS_STATUS, 0, 1, NTTS_PROTOCOL); f.stop(true, 2); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, std::string("a\0b", 3)); f.expect(NTTS_STATUS, 1, 1, NTTS_PROTOCOL); f.stop(true, 2); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, std::string("\xc0\x80", 2)); f.expect(NTTS_STATUS, 1, 1, NTTS_PROTOCOL); f.stop(true, 2); }
  { Fixture f;
    f.send(NTTS_REQUEST, 1, 1, std::string(513, 'x')); f.expect(NTTS_STATUS, 1, 1, NTTS_PROTOCOL); f.stop(true, 2); }
}

void run_callback_cases() {
  InstructionAdapter adapter("mock", fixture_to_json);
  adapter.arm_request("current");
  Opaque old = std::make_shared<MockInstruction>(MockInstruction{"previous", synthetic_url});
  require(!adapter.process(old), "old_dialog_rejected");
  Opaque current = std::make_shared<MockInstruction>(MockInstruction{"current", synthetic_url});
  require(adapter.process(current) && !adapter.process(current), "duplicate_url_rejected");
  std::string url; require(adapter.take_url(url) && url == synthetic_url, "take_current_url");
  require(!adapter.process(current) && !adapter.take_url(url), "late_result_cannot_revive");
  adapter.arm_request("next"); require(!adapter.process(current), "old_result_after_next_rejected");
  require(!adapter.process(reinterpret_cast<const std::uint8_t*>("x"), 1), "binary_callback_rejected");
  adapter.clear_private_url();
}
}

int main() {
  try {
    run_callback_cases(); run_loop_cases();
    std::puts("{\"passed\":true,\"loop_cases\":13,\"callback_checks\":6,\"mock_only\":true,\"sdk_loaded\":false,\"engine_start_called\":false,\"real_auth_read\":false,\"url_on_stdout\":false}");
    return 0;
  } catch (const std::exception& error) {
    // Every error message is a fixed fixture label, never a packet value.
    std::fprintf(stderr, "fixture failed: %s\n", error.what()); return 1;
  }
}
