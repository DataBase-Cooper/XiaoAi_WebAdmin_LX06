/* Offline-only regression model; no SDK loading, account access or network. */
#include "native-tts-policy.hpp"
#include <cassert>
#include <memory>

using namespace lx06_native_tts_lab;

#ifdef __arm__
static_assert(sizeof(std::shared_ptr<void>) == 8, "Unexpected ARM shared_ptr ABI");
static_assert(sizeof(std::string) == 24, "Unexpected ARM C++11 string ABI");
#endif

int main() {
  bool refresh_seen = true;
  int type_seen = -1, reads = 0;
  TokenReadOnly token([&](int type, bool refresh, std::string& value) {
    ++reads; type_seen = type; refresh_seen = refresh;
    value = "offline-test-value"; return true;
  });
  std::string out;
  assert(token.get(3, true, out));
  assert(!refresh_seen && type_seen == 3 && reads == 1);
  assert(out == "offline-test-value");
  TokenReadOnly denied([](int, bool, std::string&) { return false; });
  assert(!denied.get(3, true, out) && out == "offline-test-value");

  std::map<std::string, std::string> official{{"key", "original"}};
  StorageOverlay storage([&](std::string& key, std::string& value) {
    const auto item = official.find(key);
    if (item == official.end()) return false;
    value = item->second; key = "reader-mutated-copy"; return true;
  }, 32);
  assert(storage.read("key", out) && out == "original");
  assert(storage.write("key", "private"));
  assert(storage.read("key", out) && out == "private");
  assert(official.at("key") == "original");

  StorageOverlay tiny([](std::string&, std::string&) { return false; },
                      64, 2, 4);
  assert(!tiny.write("long-key", "v"));
  assert(!tiny.remove("long-key"));
  assert(tiny.write("a", "1") && tiny.remove("b"));
  assert(!tiny.write("c", "3") && !tiny.remove("c"));
  assert(tiny.remove("a"));
  assert(tiny.write("b", "2"));  // Tombstone replacement does not grow entries.
  assert(!tiny.write("c", "3"));
  tiny.clear();
  assert(tiny.write("c", "3"));
  assert(storage.remove("key") && !storage.read("key", out));
  assert(official.at("key") == "original");
  assert(storage.available() == 29);
  assert(storage.write("key", "private"));
  assert(storage.available() == 22);
  assert(storage.remove("key") && storage.available() == 29);
  assert(!storage.write("huge", std::string(40, 'x')));
  storage.clear();
  assert(!storage.read("key", out) && storage.available() == 32);
  assert(official.at("key") == "original");

  StreamEpoch stream(8);
  assert(stream.begin(1));
  assert(stream.accept(1, 5));
  assert(!stream.accept(1, 4));
  stream.consumed(1, 5);
  assert(stream.accept(1, 8));
  stream.cancel(1);
  assert(!stream.accept(1, 1));
  assert(!stream.begin(2));  // Drain cannot be misattributed to the next turn.
  stream.terminal(9);       // A stale terminal cannot release this stream.
  assert(!stream.begin(2));
  stream.terminal(1);
  assert(stream.begin(2));
  assert(!stream.accept(1, 1));
  assert(stream.accept(2, 8));
  stream.consumed(1, 8);  // Late old-player completion must not free new budget.
  assert(!stream.accept(2, 1));
  stream.consumed(2, 1);
  assert(stream.accept(2, 1));
  stream.terminal(2);
  return 0;
}
