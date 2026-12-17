/* Pure offline mock tests. Passing does not prove cloud correlation fields,
 * binary callback isolation, or correct SDK-internal dialog bookkeeping.
 */
#include "native-url-tts-policy.hpp"
#include <atomic>
#include <cstdio>
#include <thread>
#include <utility>

using namespace lx06_native_tts_lab;
namespace {
const char* kNonce = "0123456789abcdef0123456789abcdef";
std::vector<std::pair<std::string, bool>> checks;
void check(bool ok, const char* name) {
  checks.emplace_back(name, ok);
  if (!ok) std::fprintf(stderr, "failed=%s\n", name);
}
std::string response(const std::string& id, const char* association = "dialog_id",
                     const char* name = "Speak", const char* url = "https://tts.example.test/result.mp3") {
  return "{\"header\":{\"" + std::string(association) + "\":\"" + id +
      "\",\"namespace\":\"SpeechSynthesizer\",\"name\":\"" + name +
      "\"},\"payload\":{\"url\":\"" + url + "\"}}";
}
bool is(const DispatchResult& r, Disposition d, Code c) {
  return r.disposition == d && r.code == c;
}
}  // namespace

int main() {
  {
    UrlTtsPolicy bad("short"), zero(kNonce, 0);
    UrlTtsPolicy good("ABCDEF0123456789ABCDEF0123456789");
    check(!bad.valid() && !bad.begin("offline", 0).ok && !zero.valid() &&
          good.valid() && good.prefix() == "lx06-url-abcdef0123456789abcdef0123456789-",
          "nonce_is_explicit_128_bit_hex");
  }
  {
    UrlTtsPolicy p(kNonce);
    const std::string text = "完整问题：\"故宫\"\\路径\n第二行\t结束";
    const auto r = p.begin(text, 100);
    xz_json_doc doc;
    bool valid = r.ok && xz_json_parse(&doc, r.json.data(), r.json.size()) == 0;
    char decoded[513], codec[16], type[16], lang[16];
    if (valid) {
      const int h = xz_json_object_get(&doc, doc.root, "header");
      const int payload = xz_json_object_get(&doc, doc.root, "payload");
      const int tts = xz_json_object_get(&doc, payload, "tts");
      valid = xz_json_object_get(&doc, h, "dialog_id") < 0 &&
          xz_json_get_string(&doc, payload, "text", decoded, sizeof(decoded)) == 0 &&
          text == decoded &&
          xz_json_get_string(&doc, tts, "codec", codec, sizeof(codec)) == 0 &&
          xz_json_get_string(&doc, tts, "audio_type", type, sizeof(type)) == 0 &&
          xz_json_get_string(&doc, tts, "lang", lang, sizeof(lang)) == 0 &&
          std::string(codec) == "MP3" && std::string(type) == "URL" && std::string(lang) == "zh-CN";
    }
    check(valid, "request_json_preserves_escaped_text_and_url_tts_fields");
    check(p.begin("second", 101).code == Code::busy && p.registered_count() == 1,
          "only_one_active_request");
    const auto result = p.dispatch(response(r.id), 102);
    check(is(result, Disposition::deliver_url, Code::delivered) && result.id == r.id &&
          result.url == "https://tts.example.test/result.mp3" && !p.active(),
          "exact_dialog_id_delivers_observed_url");
    check(is(p.dispatch(response(r.id), 103), Disposition::drop_owned, Code::late_owned),
          "completed_request_remains_tombstone");
    const auto trace = p.last_trace();
    check(trace.now == 103 && trace.id == r.id && trace.code == Code::late_owned,
          "trace_contains_only_time_identifier_and_code");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    std::string raw = response(r.id, "request_id");
    raw.insert(raw.find("\"namespace\""), "\"id\":\"different-response-id\",");
    check(is(p.dispatch(raw, 1), Disposition::deliver_url, Code::delivered),
          "request_id_correlation_allows_different_response_id");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    std::string raw = response(r.id);
    raw.insert(raw.find("\"namespace\""), "\"id\":\"different-response-id\",");
    check(is(p.dispatch(raw, 1), Disposition::deliver_url, Code::delivered),
          "dialog_id_correlation_allows_different_response_id");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    check(is(p.dispatch(response(r.id, "id"), 1), Disposition::deliver_url, Code::delivered),
          "exact_id_fallback_correlation");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    const std::string raw = " \n{ \"header\" : {\"id\":\"official-response\",\"namespace\":\"SpeechSynthesizer\",\"name\":\"Speak\"},\"payload\":{\"url\":\"https://official.example/a.mp3\"}}\t";
    std::string forwarded;
    const auto result = p.dispatch(raw, 1);
    if (result.disposition == Disposition::pass_official) forwarded = raw;
    check(is(result, Disposition::pass_official, Code::official) && forwarded == raw && p.active(),
          "unrelated_official_json_is_forwarded_byte_for_byte");
    const auto own = p.dispatch(response(r.id), 2);
    if (own.disposition == Disposition::pass_official) forwarded = "bad";
    check(forwarded == raw && own.disposition == Disposition::deliver_url,
          "owned_instruction_never_reaches_mock_official_callback");
  }
  {
    UrlTtsPolicy p(kNonce, 10); const auto first = p.begin("one", 5);
    check(!p.expire(14) && p.expire(15) && !p.active(), "deadline_boundary_expires_locally");
    const auto second = p.begin("two", 16);
    check(second.ok && second.id != first.id &&
          is(p.dispatch(response(first.id), 17), Disposition::drop_owned, Code::late_owned) && p.active() &&
          is(p.dispatch(response(second.id), 18), Disposition::deliver_url, Code::delivered),
          "late_timed_out_reply_cannot_complete_new_request");
  }
  {
    UrlTtsPolicy p(kNonce); const auto first = p.begin("one", 1);
    const bool cancelled = p.cancel(2), repeated = p.cancel(2);
    const auto second = p.begin("two", 3);
    check(cancelled && !repeated && second.ok && second.id != first.id,
          "cancel_is_local_and_new_request_gets_new_identifier");
    check(is(p.dispatch(response(first.id), 5), Disposition::drop_owned, Code::late_owned) && p.active() &&
          is(p.dispatch(response(second.id), 6), Disposition::deliver_url, Code::delivered),
          "cancelled_reply_never_crosses_into_later_request");
    check(!p.cancel(7), "repeated_cancel_after_completion_is_harmless");
  }
  {
    UrlTtsPolicy p(kNonce); bool all = true;
    std::string first;
    for (unsigned i = 0; i < 8; ++i) {
      const auto r = p.begin("bounded", i * 2);
      if (i == 0) first = r.id;
      all = all && r.ok && p.cancel(i * 2 + 1);
    }
    const auto ninth = p.begin("no slot", 20);
    check(all && p.registered_count() == 8 && !ninth.ok && ninth.code == Code::capacity &&
          is(p.dispatch(response(first), 21), Disposition::drop_owned, Code::late_owned),
          "eight_permanent_tombstones_never_recycle");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    const auto result = p.dispatch(response(p.prefix() + "999"), 1);
    check(is(result, Disposition::protocol_fault, Code::unknown_owned_id) && result.url.empty() &&
          !p.active() && is(p.dispatch(response(r.id), 2), Disposition::drop_owned, Code::late_owned),
          "prefix_without_registered_id_faults_and_drops");
  }
  {
    UrlTtsPolicy p(kNonce); const auto first = p.begin("one", 0); p.cancel(1);
    const auto second = p.begin("two", 2);
    std::string raw = response(first.id);
    raw.insert(raw.find("\"namespace\""), "\"request_id\":\"" + second.id + "\",");
    check(is(p.dispatch(raw, 3), Disposition::protocol_fault, Code::conflicting_ids) && !p.active(),
          "conflicting_registered_associations_fault");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    std::string raw = response(r.id);
    raw.insert(raw.find("\"namespace\""), "\"request_id\":\"foreign-request\",");
    check(is(p.dispatch(raw, 1), Disposition::protocol_fault, Code::conflicting_ids),
          "foreign_primary_association_conflicting_with_owned_id_faults");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    check(is(p.dispatch(response(r.id, "dialog_id", "SpeakStream"), 1),
             Disposition::protocol_fault, Code::unexpected_stream) && !p.active(),
          "unexpected_stream_is_never_accepted_or_forwarded");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    std::string raw = response(r.id, "dialog_id", "Finish");
    const auto ignored = p.dispatch(raw, 1);
    check(is(ignored, Disposition::drop_owned, Code::owned_non_result) && p.active(),
          "owned_non_result_is_dropped_without_success");
    check(is(p.dispatch(response(r.id, "dialog_id", "Speak", "http://cdn.example/a.mp3"), 2),
             Disposition::deliver_url, Code::delivered), "http_cdn_url_can_be_observed_without_fetch");
  }
  {
    const char* rejected[] = {"file:///tmp/a.mp3", "https:///a.mp3", "https://user:pass@example/a.mp3",
                              "https://example/a\\nheader", "https://example/\\\\ambiguous"};
    bool all = true;
    for (const char* url : rejected) {
      UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
      all = all && is(p.dispatch(response(r.id, "dialog_id", "Speak", url), 1),
                      Disposition::protocol_fault, Code::invalid_url);
    }
    check(all, "unsafe_schemes_authorities_and_control_bytes_are_rejected");
  }
  {
    UrlTtsPolicy p(kNonce);
    check(p.begin(std::string(512, 'x'), 0).ok && p.cancel(1) &&
          p.begin(std::string(513, 'x'), 2).code == Code::invalid_text &&
          p.begin(std::string("x\0y", 3), 3).code == Code::invalid_text &&
          p.begin(std::string("\xc0\x80", 2), 4).code == Code::invalid_text &&
          p.registered_count() == 1, "text_bound_nul_and_invalid_utf8_do_not_consume_slots");
    check(is(p.dispatch(std::string(16385, ' '), 5), Disposition::protocol_fault, Code::oversized),
          "json_over_16_kib_is_rejected");
    check(is(p.dispatch(std::string("{\0}", 3), 6), Disposition::protocol_fault, Code::malformed) &&
          is(p.dispatch("{", 7), Disposition::protocol_fault, Code::malformed),
          "nul_and_malformed_json_are_rejected");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    std::string raw = response(r.id);
    raw.insert(raw.find("\"namespace\""), "\"dialog_id\":\"foreign\",");
    check(is(p.dispatch(raw, 1), Disposition::protocol_fault, Code::malformed),
          "duplicate_correlation_keys_are_rejected");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    std::string raw = response(r.id);
    raw.replace(raw.find("dialog_id"), 9, "dia\\u006cog_id");
    check(is(p.dispatch(raw, 1), Disposition::deliver_url, Code::delivered),
          "escaped_ascii_correlation_key_still_matches_exact_id");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    std::string raw = response(r.id);
    raw.insert(raw.find("\"namespace\""), "\"dia\\u006cog_id\":\"foreign\",");
    check(is(p.dispatch(raw, 1), Disposition::protocol_fault, Code::malformed),
          "escaped_duplicate_correlation_key_is_rejected");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    const std::string raw = "{\"header\":{\"id\":\"official\"}," + response(r.id).substr(1);
    check(is(p.dispatch(raw, 1), Disposition::protocol_fault, Code::malformed),
          "duplicate_root_header_cannot_hide_owned_instruction");
  }
  {
    UrlTtsPolicy p(kNonce); const auto r = p.begin("one", 0);
    check(is(p.dispatch(response(r.id, "dialog_id", "Speak", "https://tts.example/a\\u0000suffix"), 1),
             Disposition::protocol_fault, Code::invalid_url), "escaped_nul_cannot_truncate_url");
  }
  {
    UrlTtsPolicy p(kNonce, 10);
    const auto max = std::numeric_limits<std::uint64_t>::max();
    check(p.begin("one", max - 2).ok && !p.expire(max - 1) && p.expire(max),
          "deadline_arithmetic_saturates_without_wraparound");
  }
  {
    UrlTtsPolicy p(kNonce); std::atomic<unsigned> accepted{0};
    std::vector<std::thread> workers;
    for (unsigned i = 0; i < 8; ++i)
      workers.emplace_back([&] { if (p.begin("concurrent", 0).ok) ++accepted; });
    for (auto& worker : workers) worker.join();
    check(accepted == 1 && p.registered_count() == 1, "concurrent_begin_keeps_single_active");
  }
  unsigned failed = 0;
  std::printf("{\"mode\":\"offline_mock_only\",\"sdk_loaded\":false,\"engine_created\":false,"
              "\"device_access\":false,\"network_calls\":false,\"checks\":[");
  for (std::size_t i = 0; i < checks.size(); ++i) {
    if (i) std::printf(",");
    std::printf("{\"name\":\"%s\",\"passed\":%s}", checks[i].first.c_str(), checks[i].second ? "true" : "false");
    if (!checks[i].second) ++failed;
  }
  std::printf("],\"passed\":%zu,\"failed\":%u,\"limits\":["
              "\"Does not prove cloud correlation fields\","
              "\"Does not prove binary callback isolation\","
              "\"Does not prove SDK dialog bookkeeping\"]}\n", checks.size() - failed, failed);
  return failed ? 1 : 0;
}
