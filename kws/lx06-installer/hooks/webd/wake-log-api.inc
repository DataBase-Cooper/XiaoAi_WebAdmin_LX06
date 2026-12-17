/* These endpoints share Web88's authenticated request dispatch. */
#include "../xiaoai/wake-log.h"

static void ww_log_metrics(char out[128], uint32_t result) {
  strcpy(out,(result & WAKE_LOG_MISSED) ? ",\"matched\":false" : "");
  unsigned score = result & 1023u, threshold = (result >> 10) & 127u;
  const char *const reasons[] = {"", "below_threshold", "confirmation", "competing", "phrase", "capture"};
  unsigned reason = result >> WAKE_LOG_REASON_SHIFT;
  if (reason >= sizeof(reasons) / sizeof(reasons[0])) reason = 0;
  if (score <= 1000 && threshold && threshold <= 99)
    snprintf(out, 128, ",\"score\":%u.%03u,\"threshold\":0.%02u,\"matched\":%s,\"reason\":\"%s\"",
             score / 1000, score % 1000, threshold, result & WAKE_LOG_MISSED ? "false" : "true",
             reasons[reason]);
}

static const char *ww_log_report_word(uint32_t word) {
  switch (word) {
  case WAKE_LOG_OFFICIAL: return "official_xiaoai";
  case WAKE_LOG_NIHAO: return "nihao_xiaozhi";
  case WAKE_LOG_GUANJIA: return "nihao_guanjia";
  default:
    if (word>WAKE_LOG_MARKET && word<WAKE_LOG_MARKET+1000000000u) {
      static char id[16];
      snprintf(id,sizeof(id),"kw_%u",word-WAKE_LOG_MARKET);
      return id;
    }
    return NULL;
  }
}

static void h_oww_wake_log(int fd) {
  struct wake_log_entry *entries = calloc(WAKE_LOG_LIMIT, sizeof(*entries));
  size_t out_cap = 64 + (size_t)WAKE_LOG_LIMIT * (192 + WAKE_LOG_ALTERNATES * 160);
  char *out = malloc(out_cap);
  if (!entries || !out) {
    free(entries);
    free(out);
    app_http_error(fd, 503, "内存不足，请稍后重试");
    return;
  }
  unsigned count = 0;
  int dir = wake_log_open(0);
  if (dir >= 0) {
    for (unsigned slot = 0; slot < WAKE_LOG_LIMIT; ++slot) {
      struct wake_log_entry entry;
      int file = wake_log_read(dir, slot, &entry);
      if (file < 0) continue;
      close(file);
      unsigned at = count++;
      while (at && entries[at - 1].id < entry.id) {
        entries[at] = entries[at - 1];
        --at;
      }
      entries[at] = entry;
    }
    close(dir);
  }
  strcpy(out, "{\"ok\":true,\"events\":[");
  size_t used = strlen(out);
  const size_t start = used;
  for (unsigned i = 0; i < count; ++i) {
    const struct wake_log_entry *entry = &entries[i];
    time_t when = (time_t)entry->when;
    struct tm local;
    char stamp[20];
    if (!localtime_r(&when, &local) || !strftime(stamp, sizeof(stamp), "%F %T", &local)) continue;
    char metrics[128];
    ww_log_metrics(metrics, entry->result);
    if (used + 512 >= out_cap) break;
    used += (size_t)snprintf(out + used, out_cap - used,
                            "%s{\"id\":%u,\"time\":\"%s\",\"word\":\"%s\",\"recording\":%s,\"reportable\":%s%s",
                            used == start ? "" : ",", entry->id, stamp, wake_log_label(entry->word),
                            entry->bytes ? "true" : "false",
                            entry->bytes && !(entry->result & WAKE_LOG_MISSED) &&
                            ww_log_report_word(entry->word) ? "true" : "false", metrics);
    if (entry->alternate_count) {
      used += (size_t)snprintf(out + used, out_cap - used, ",\"alternatives\":[");
      for (unsigned j = 0; j < entry->alternate_count; ++j) {
        const struct wake_log_candidate *candidate = &entry->alternatives[j];
        ww_log_metrics(metrics, candidate->result);
        if (used + 200 >= out_cap) break;
        used += (size_t)snprintf(out + used, out_cap - used, "%s{\"word\":\"%s\"%s}",
                                j ? "," : "", wake_log_label(candidate->word), metrics);
      }
      out[used++] = ']';
    }
    out[used++] = '}';
  }
  strcpy(out + used, "]}");
  send_simple(fd, 200, "OK", "application/json; charset=utf-8", out, strlen(out),
              "Cache-Control: no-store\r\n");
  free(entries);
  free(out);
}

static int ww_log_copy_pcm(int out, int input, unsigned left) {
  while (left) {
    unsigned char buffer[4096];
    ssize_t n = read(input, buffer, left < sizeof(buffer) ? left : sizeof(buffer));
    if (n < 0 && errno == EINTR) continue;
    if (n <= 0 || wake_log_write_all(out, buffer, (size_t)n)) return -1;
    left -= (unsigned)n;
  }
  return 0;
}

static void h_oww_wake_audio(int fd, const char *query) {
  uint64_t requested;
  if (!query || strncmp(query, "id=", 3) || !ww_pair_number(query + 3, &requested) ||
      !requested || requested > UINT32_MAX) {
    app_http_error(fd, 400, "录音编号无效");
    return;
  }
  struct wake_log_entry entry;
  int dir = wake_log_open(0);
  int file = dir >= 0 ? wake_log_read(dir, requested % WAKE_LOG_LIMIT, &entry) : -1;
  if (dir >= 0) close(dir);
  if (file < 0 || entry.id != requested || !entry.bytes) {
    if (file >= 0) close(file);
    app_http_error(fd, 404, "录音不可用或已被新记录替换");
    return;
  }
  unsigned char wav[44];
  ww_log_wav_header(wav, entry.bytes);
  char response[160];
  int h = snprintf(response, sizeof(response),
    "HTTP/1.1 200 OK\r\nContent-Type: audio/wav\r\nContent-Length: %u\r\n"
    "Cache-Control: no-store\r\nConnection: close\r\n\r\n", entry.bytes + (unsigned)sizeof(wav));
  if (h > 0 && (size_t)h < sizeof(response) && !write_all(fd, response, (size_t)h) &&
      !wake_log_write_all(fd, wav, sizeof(wav)))
    (void)ww_log_copy_pcm(fd, file, entry.bytes);
  close(file);
}
