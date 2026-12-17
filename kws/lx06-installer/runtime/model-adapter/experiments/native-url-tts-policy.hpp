/* Offline isolation policy, not an SDK hook or a proven cloud protocol.
 * The caller supplies a fresh 128-bit nonce and forwards pass_official input
 * byte-for-byte. Never send Engine Cancel for a local timeout/cancellation.
 * No binary callback is accepted here: binary isolation and SDK bookkeeping
 * remain separate, unproven requirements for any future live implementation.
 */
#ifndef LX06_NATIVE_URL_TTS_POLICY_HPP
#define LX06_NATIVE_URL_TTS_POLICY_HPP

#include <array>
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <mutex>
#include <string>
#include <vector>
extern "C" {
#include "../../doubao/src/json.h"
}

namespace lx06_native_tts_lab {
enum class Disposition { deliver_url, drop_owned, pass_official, protocol_fault };
enum class Code {
  ready, invalid_nonce, invalid_text, busy, capacity, started, cancelled,
  timed_out, official, delivered, late_owned, owned_non_result, malformed,
  oversized, unknown_owned_id, conflicting_ids, unexpected_stream, invalid_url
};
struct BeginResult {
  bool ok = false;
  std::string id, json;
  Code code = Code::ready;
};
struct DispatchResult {
  Disposition disposition = Disposition::protocol_fault;
  std::string id, url;
  Code code = Code::malformed;
};
struct Trace {
  std::uint64_t now = 0;
  std::string id;
  Code code = Code::ready;
};

class UrlTtsPolicy {
 public:
  static constexpr std::size_t kMaxRequests = 8;
  static constexpr std::size_t kMaxText = 512;
  static constexpr std::size_t kMaxJson = 16 * 1024;
  static constexpr std::size_t kMaxUrl = 4096;

  explicit UrlTtsPolicy(const std::string& nonce_hex_32,
                        std::uint64_t timeout_ms = 10000)
      : timeout_ms_(timeout_ms) {
    if (nonce_hex_32.size() != 32 || timeout_ms == 0) return;
    prefix_ = "lx06-url-";
    for (char c : nonce_hex_32) {
      if (c >= 'A' && c <= 'F') c = static_cast<char>(c + ('a' - 'A'));
      if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) {
        prefix_.clear(); return;
      }
      prefix_ += c;
    }
    prefix_ += '-';
    valid_ = true;
  }
  bool valid() const { return valid_; }
  const std::string& prefix() const { return prefix_; }
  bool active() const {
    std::lock_guard<std::mutex> guard(lock_); return active_ >= 0;
  }
  std::size_t registered_count() const {
    std::lock_guard<std::mutex> guard(lock_); return count_;
  }
  Trace last_trace() const {
    std::lock_guard<std::mutex> guard(lock_); return trace_;
  }

  BeginResult begin(const std::string& text, std::uint64_t now) {
    std::lock_guard<std::mutex> guard(lock_);
    expire_locked(now);
    BeginResult result;
    if (!valid_) result.code = Code::invalid_nonce;
    else if (text.empty() || text.size() > kMaxText ||
             text.find('\0') != std::string::npos || !utf8(text))
      result.code = Code::invalid_text;
    else if (active_ >= 0) result.code = Code::busy;
    else if (count_ == kMaxRequests) result.code = Code::capacity;
    else {
      Entry& entry = entries_[count_];
      entry.id = prefix_ + std::to_string(count_ + 1);
      entry.state = State::active;
      entry.deadline = timeout_ms_ > std::numeric_limits<std::uint64_t>::max() - now
          ? std::numeric_limits<std::uint64_t>::max() : now + timeout_ms_;
      active_ = static_cast<int>(count_++);
      result.ok = true; result.id = entry.id; result.code = Code::started;
      // Event::build/toJson was observed to omit input header.dialog_id.
      // The request therefore sends only the supported header fields.
      result.json = "{\"header\":{\"id\":" + quote(entry.id) +
          ",\"namespace\":\"SpeechSynthesizer\",\"name\":\"Synthesize\"},"
          "\"payload\":{\"text\":" + quote(text) +
          ",\"tts\":{\"codec\":\"MP3\",\"audio_type\":\"URL\","
          "\"lang\":\"zh-CN\"},\"need_avatar\":false}}";
    }
    record(now, result.id, result.code);
    return result;
  }

  bool cancel(std::uint64_t now) {
    std::lock_guard<std::mutex> guard(lock_);
    if (active_ < 0) return false;
    Entry& entry = entries_[static_cast<std::size_t>(active_)];
    entry.state = State::cancelled; active_ = -1;
    record(now, entry.id, Code::cancelled); return true;
  }
  bool expire(std::uint64_t now) {
    std::lock_guard<std::mutex> guard(lock_); return expire_locked(now);
  }

  DispatchResult dispatch(const std::string& raw, std::uint64_t now) {
    std::lock_guard<std::mutex> guard(lock_);
    expire_locked(now);
    if (raw.size() > kMaxJson) return fault(now, "", Code::oversized);
    if (raw.empty() || raw.find('\0') != std::string::npos)
      return fault(now, "", Code::malformed);
    std::unique_ptr<xz_json_doc> doc(new xz_json_doc);
    if (xz_json_parse(doc.get(), raw.data(), raw.size()) != 0)
      return fault(now, "", Code::malformed);
    bool object_good = true;
    const int header = object_member(*doc, doc->root, "header", object_good);
    if (!object_good) return fault(now, "", Code::malformed);
    if (header < 0)
      return finish(now, Disposition::pass_official, "", "", Code::official);

    const char* names[] = {"dialog_id", "request_id", "id"};
    Field fields[3];
    int matched = -1;
    for (std::size_t i = 0; i < 3; ++i) {
      fields[i] = field(*doc, header, names[i], 128);
      if (!fields[i].good) return fault(now, "", Code::malformed);
      if (!fields[i].present || fields[i].value.empty()) continue;
      const int index = find(fields[i].value);
      if (index >= 0) {
        if (matched >= 0 && index != matched)
          return fault(now, fields[i].value, Code::conflicting_ids);
        matched = index;
      } else if (valid_ && fields[i].value.compare(0, prefix_.size(), prefix_) == 0)
        return fault(now, fields[i].value, Code::unknown_owned_id);
    }
    if (matched < 0)
      return finish(now, Disposition::pass_official, "", "", Code::official);
    Entry& entry = entries_[static_cast<std::size_t>(matched)];
    // An unrelated response header.id is normal when dialog_id/request_id
    // carries the exact request ID. Two disagreeing correlation IDs are not.
    for (std::size_t i = 0; i < 2; ++i)
      if (fields[i].present && !fields[i].value.empty() &&
          fields[i].value != entry.id)
        return fault(now, entry.id, Code::conflicting_ids);
    if (entry.state != State::active)
      return finish(now, Disposition::drop_owned, entry.id, "", Code::late_owned);

    const Field ns = field(*doc, header, "namespace", 80);
    const Field name = field(*doc, header, "name", 80);
    if (!ns.good || !name.good || !ns.present || !name.present)
      return fault(now, entry.id, Code::malformed);
    if (ns.value == "SpeechSynthesizer" && name.value == "SpeakStream")
      return fault(now, entry.id, Code::unexpected_stream);
    if (ns.value != "SpeechSynthesizer" || name.value != "Speak")
      return finish(now, Disposition::drop_owned, entry.id, "", Code::owned_non_result);
    const int payload = object_member(*doc, doc->root, "payload", object_good);
    if (!object_good) return fault(now, entry.id, Code::malformed);
    const Field url = field(*doc, payload, "url", kMaxUrl);
    if (!url.good || !url.present || !http_url(url.value))
      return fault(now, entry.id, Code::invalid_url);
    entry.state = State::complete; active_ = -1;
    return finish(now, Disposition::deliver_url, entry.id, url.value, Code::delivered);
  }

 private:
  enum class State { active, complete, cancelled, expired, faulted };
  struct Entry { std::string id; std::uint64_t deadline = 0; State state = State::expired; };
  struct Field { bool present = false, good = true; std::string value; };
  std::array<Entry, kMaxRequests> entries_;
  std::size_t count_ = 0;
  int active_ = -1;
  std::string prefix_;
  std::uint64_t timeout_ms_;
  bool valid_ = false;
  mutable std::mutex lock_;
  Trace trace_;

  void record(std::uint64_t now, const std::string& id, Code code) {
    trace_.now = now; trace_.id = id; trace_.code = code;
  }
  bool expire_locked(std::uint64_t now) {
    if (active_ < 0) return false;
    Entry& entry = entries_[static_cast<std::size_t>(active_)];
    if (now < entry.deadline) return false;
    entry.state = State::expired; active_ = -1;
    record(now, entry.id, Code::timed_out); return true;
  }
  int find(const std::string& id) const {
    for (std::size_t i = 0; i < count_; ++i)
      if (entries_[i].id == id) return static_cast<int>(i);
    return -1;
  }
  DispatchResult finish(std::uint64_t now, Disposition disposition,
                        const std::string& id, const std::string& url, Code code) {
    record(now, id, code);
    DispatchResult result;
    result.disposition = disposition; result.id = id;
    result.url = url; result.code = code; return result;
  }
  DispatchResult fault(std::uint64_t now, const std::string& id, Code code) {
    if (active_ >= 0) {
      entries_[static_cast<std::size_t>(active_)].state = State::faulted;
      active_ = -1;
    }
    return finish(now, Disposition::protocol_fault, id, "", code);
  }
  static bool utf8(const std::string& text) {
    for (std::size_t i = 0; i < text.size();) {
      const unsigned char c = static_cast<unsigned char>(text[i++]);
      if (c < 0x80) continue;
      unsigned remaining, cp, minimum;
      if (c >= 0xc2 && c <= 0xdf) { remaining = 1; cp = c & 0x1f; minimum = 0x80; }
      else if (c >= 0xe0 && c <= 0xef) { remaining = 2; cp = c & 0x0f; minimum = 0x800; }
      else if (c >= 0xf0 && c <= 0xf4) { remaining = 3; cp = c & 7; minimum = 0x10000; }
      else return false;
      if (remaining > text.size() - i) return false;
      while (remaining--) {
        const unsigned char d = static_cast<unsigned char>(text[i++]);
        if ((d & 0xc0) != 0x80) return false;
        cp = (cp << 6) | (d & 0x3f);
      }
      if (cp < minimum || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) return false;
    }
    return true;
  }
  static std::string quote(const std::string& text) {
    const char* hex = "0123456789abcdef";
    std::string out = "\"";
    for (unsigned char c : text) {
      if (c == '"' || c == '\\') { out += '\\'; out += static_cast<char>(c); }
      else if (c < 0x20) { out += "\\u00"; out += hex[c >> 4]; out += hex[c & 15]; }
      else out += static_cast<char>(c);
    }
    out += '"'; return out;
  }
  // Recognize escaped ASCII field names too, so aliases cannot hide duplicate
  // correlation keys from xz_json_object_get's first-match behavior.
  static bool key_is(const xz_json_doc& doc, int token, const char* wanted) {
    const auto& t = doc.tokens[token];
    if (t.type != XZ_JSON_STRING) return false;
    std::string decoded;
    for (std::size_t i = t.start; i < t.end; ++i) {
      unsigned char c = static_cast<unsigned char>(doc.source[i]);
      if (c == '\\') {
        if (++i >= t.end) return false;
        c = static_cast<unsigned char>(doc.source[i]);
        if (c == 'u') {
          unsigned cp = 0;
          if (i + 4 >= t.end) return false;
          for (unsigned n = 0; n < 4; ++n) {
            const char h = doc.source[++i];
            cp = (cp << 4) | (h <= '9' ? h - '0' : h <= 'F' ? h - 'A' + 10 : h - 'a' + 10);
          }
          if (cp > 0x7f) return false;
          c = static_cast<unsigned char>(cp);
        } else if (c == 'b') c = '\b';
        else if (c == 'f') c = '\f';
        else if (c == 'n') c = '\n';
        else if (c == 'r') c = '\r';
        else if (c == 't') c = '\t';
      }
      decoded += static_cast<char>(c);
    }
    return decoded == wanted;
  }
  static bool encoded_nul(const xz_json_doc& doc, int token) {
    const auto& t = doc.tokens[token];
    for (std::size_t i = t.start; i < t.end; ++i) {
      if (doc.source[i] != '\\') continue;
      if (++i < t.end && doc.source[i] == 'u' && i + 4 < t.end &&
          std::memcmp(doc.source + i + 1, "0000", 4) == 0) return true;
    }
    return false;
  }
  static int object_member(const xz_json_doc& doc, int object, const char* key,
                           bool& good) {
    int result = -1;
    if (object < 0 || doc.tokens[object].type != XZ_JSON_OBJECT) return result;
    for (int k = doc.tokens[object].first_child; k >= 0;) {
      const int value = doc.tokens[k].next_sibling;
      if (value < 0) { good = false; return -1; }
      if (key_is(doc, k, key)) {
        if (result >= 0 || doc.tokens[value].type != XZ_JSON_OBJECT) {
          good = false; return -1;
        }
        result = value;
      }
      k = doc.tokens[value].next_sibling;
    }
    return result;
  }
  static Field field(const xz_json_doc& doc, int object, const char* key,
                     std::size_t capacity) {
    Field result;
    if (object < 0 || doc.tokens[object].type != XZ_JSON_OBJECT) return result;
    for (int k = doc.tokens[object].first_child; k >= 0;) {
      const int value = doc.tokens[k].next_sibling;
      if (value < 0) { result.good = false; return result; }
      if (key_is(doc, k, key)) {
        if (result.present || doc.tokens[value].type != XZ_JSON_STRING || encoded_nul(doc, value)) {
          result.good = false; return result;
        }
        result.present = true;
        const auto& kt = doc.tokens[k];
        const std::string raw_key(doc.source + kt.start, kt.end - kt.start);
        std::vector<char> buffer(capacity + 1);
        if (xz_json_get_string(&doc, object, raw_key.c_str(), buffer.data(), buffer.size()) != 0) {
          result.good = false; return result;
        }
        result.value = buffer.data();
      }
      k = doc.tokens[value].next_sibling;
    }
    return result;
  }
  static bool http_url(const std::string& url) {
    // Observation only: do not download or play the returned CDN URL here.
    const std::size_t start = url.compare(0, 8, "https://") == 0 ? 8 :
        url.compare(0, 7, "http://") == 0 ? 7 : 0;
    if (start == 0 || url.size() <= start || url.size() > kMaxUrl) return false;
    const std::size_t end = url.find_first_of("/?#", start);
    const std::string authority = url.substr(start, end == std::string::npos ? end : end - start);
    if (authority.empty() || authority.find('@') != std::string::npos) return false;
    for (unsigned char c : url) if (c <= 0x20 || c == 0x7f || c == '\\') return false;
    return true;
  }
};
}  // namespace lx06_native_tts_lab
#endif
