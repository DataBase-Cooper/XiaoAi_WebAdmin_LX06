/* Experimental policy model only: not linked into firmware or LD_PRELOAD.
 *
 * This deliberately does not declare Xiaomi's undocumented C++ classes.
 * Static ABI evidence lives in docs/rc23-sdk-capability-abi-audit.md. A live
 * bridge must validate that evidence against its loaded SDK before calling it.
 * These independently testable policies keep a second Engine from refreshing
 * the official identity, writing official storage, or replaying canceled audio.
 */
#ifndef LX06_NATIVE_TTS_POLICY_HPP
#define LX06_NATIVE_TTS_POLICY_HPP

#include <cstddef>
#include <cstdint>
#include <functional>
#include <map>
#include <mutex>
#include <set>
#include <string>
#include <utility>

namespace lx06_native_tts_lab {

class TokenReadOnly {
 public:
  using Reader = std::function<bool(int, bool, std::string&)>;
  explicit TokenReadOnly(Reader reader) : reader_(std::move(reader)) {}

  bool get(int auth_type, bool /* auxiliary_requested_refresh */,
           std::string& out) {
    std::lock_guard<std::mutex> guard(lock_);
    std::string next;
    // The original forced-refresh path can drop miio identity and restart mico.
    // Only the official Engine is allowed to own that lifecycle.
    if (!reader_(auth_type, false, next) || next.empty()) return false;
    out.swap(next);
    return true;
  }

 private:
  Reader reader_;
  std::mutex lock_;
};

class StorageOverlay {
 public:
  using Reader = std::function<bool(std::string&, std::string&)>;
  explicit StorageOverlay(Reader reader, std::size_t capacity = 128 * 1024,
                          std::size_t max_entries = 128,
                          std::size_t max_key = 256)
      : reader_(std::move(reader)), capacity_(capacity),
        max_entries_(max_entries), max_key_(max_key) {}

  bool read(const std::string& key, std::string& out) {
    std::lock_guard<std::mutex> guard(lock_);
    if (key.size() > max_key_) return false;
    const auto found = values_.find(key);
    if (found != values_.end()) { out = found->second; return true; }
    if (!fallback_ || removed_.count(key)) return false;
    // Copy both arguments: an undocumented original reader must never mutate
    // the caller's key or a retained official record through an alias.
    std::string copy = key, value;
    if (!reader_(copy, value) || value.size() > capacity_) return false;
    out.swap(value);
    return true;
  }

  bool write(const std::string& key, const std::string& value) {
    std::lock_guard<std::mutex> guard(lock_);
    if (key.size() > max_key_) return false;
    const auto found = values_.find(key);
    const bool tombstone = removed_.count(key) != 0;
    if (found == values_.end() && !tombstone &&
        values_.size() + removed_.size() >= max_entries_) return false;
    const std::size_t previous = found == values_.end()
        ? (tombstone ? key.size() : 0)
        : found->first.size() + found->second.size();
    if (key.size() > capacity_ || value.size() > capacity_ - key.size())
      return false;
    const std::size_t next = key.size() + value.size();
    if (next > capacity_ - (used_ - previous)) return false;
    values_[key] = value;
    used_ = used_ - previous + next;
    removed_.erase(key);
    return true;
  }

  bool remove(const std::string& key) {
    std::lock_guard<std::mutex> guard(lock_);
    if (key.size() > max_key_) return false;
    const auto found = values_.find(key);
    if (found == values_.end() && !removed_.count(key) &&
        values_.size() + removed_.size() >= max_entries_) return false;
    if (found != values_.end()) {
      used_ -= found->first.size() + found->second.size();
      values_.erase(found);
    }
    // Bound tombstones too; a full overlay fails without exposing old values.
    if (!removed_.count(key)) {
      if (key.size() > capacity_ - used_) return false;
      removed_.insert(key);
      used_ += key.size();
    }
    return true;
  }

  void clear() {
    std::lock_guard<std::mutex> guard(lock_);
    values_.clear(); removed_.clear(); used_ = 0; fallback_ = false;
  }

  std::uint64_t available() const {
    std::lock_guard<std::mutex> guard(lock_);
    return capacity_ - used_;
  }

 private:
  Reader reader_;
  // This is a payload budget, not a hard RSS limit. Entry/key caps also bound
  // std::map/set node overhead; allocator/container overhead is additional.
  const std::size_t capacity_;
  const std::size_t max_entries_, max_key_;
  std::size_t used_ = 0;
  bool fallback_ = true;
  std::map<std::string, std::string> values_;
  std::set<std::string> removed_;
  mutable std::mutex lock_;
};

class StreamEpoch {
 public:
  explicit StreamEpoch(std::size_t budget = 64 * 1024) : budget_(budget) {}

  bool begin(std::uint64_t epoch) {
    std::lock_guard<std::mutex> guard(lock_);
    // A binary callback has no dialog id. Never overlap two native streams on
    // one TTS Engine; canceled data must reach terminal before reusing it.
    if (native_active_) return false;
    current_ = epoch; native_active_ = audible_ = true; pending_ = 0;
    return true;
  }

  bool accept(std::uint64_t epoch, std::size_t size) {
    std::lock_guard<std::mutex> guard(lock_);
    if (!native_active_ || !audible_ || epoch != current_ ||
        size > budget_ - pending_) return false;
    pending_ += size;
    return true;
  }

  void consumed(std::uint64_t epoch, std::size_t size) {
    std::lock_guard<std::mutex> guard(lock_);
    if (!native_active_ || epoch != current_) return;
    pending_ = size < pending_ ? pending_ - size : 0;
  }

  void cancel(std::uint64_t epoch) {
    std::lock_guard<std::mutex> guard(lock_);
    if (native_active_ && epoch == current_) {
      audible_ = false; pending_ = 0;
    }
  }

  void terminal(std::uint64_t epoch) {
    std::lock_guard<std::mutex> guard(lock_);
    if (native_active_ && epoch == current_) {
      native_active_ = audible_ = false; pending_ = 0;
    }
  }

 private:
  const std::size_t budget_;
  std::size_t pending_ = 0;
  std::uint64_t current_ = 0;
  bool native_active_ = false, audible_ = false;
  std::mutex lock_;
};

}  // namespace lx06_native_tts_lab
#endif
