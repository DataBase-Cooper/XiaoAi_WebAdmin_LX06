#ifndef LX06_KMSG_NUMERIC_H
#define LX06_KMSG_NUMERIC_H
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>

#define KN_RECORD_MAX 16384u
#define KN_SCAN_RECORDS 16384u
#define KN_SCAN_MS 250u
struct kn_options { uint64_t after_seq, after_us; unsigned after, clock_anchor, max_records, max_ms; };
struct kn_io { ssize_t (*read_record)(void *, void *, size_t); int (*clock_us)(void *, uint64_t *); void *context; };
/* Only fixed numeric fields are serialized. No message/header bytes escape. */
struct kn_result {
 uint64_t schema, mode, after_seq, clock_anchor_present, after_monotonic_us;
 uint64_t first_seq, last_seq, monotonic_min_us, monotonic_max_us, last_monotonic_us;
 uint64_t scan_first_seq, scan_last_seq, records, scanned_records, ignored_records, non_kernel_records;
 uint64_t read_errors, interrupted_reads, last_errno, gap, gap_events, epipe;
 uint64_t malformed, oversized, nonmonotonic, sequence_reset, timestamp_reset;
 uint64_t source_opened, reached_end, limit_reached, clock_error, empty_source;
 uint64_t elapsed_us, complete, argument_error;
 uint64_t oom_invoked, oom_killed, kernel_fault, panic;
};
void kn_init(struct kn_result *, const struct kn_options *);
void kn_scan(struct kn_result *, const struct kn_options *, struct kn_io *);
void kn_print(const struct kn_result *);
int kn_status(const struct kn_result *);
#endif
