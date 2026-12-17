/* Private host fixture ABI. No product registration or runtime permission. */
#ifndef LX06_GENERATOR_DECLARATION_DRAFT_H
#define LX06_GENERATOR_DECLARATION_DRAFT_H
#include "declaration-reader.h"
#ifndef LX06_REV11_TEMPLATE_FIXTURE
#error "revision11 generator consumption is fixture-only"
#endif

struct gen_field { const char *key, *value; };
struct gen_candidate {
    int scope, line;
    const char *phrase, *ctl_row;
};
struct gen_summary {
    size_t entries, counts[DECL_SCOPES], phrase_bytes;
    unsigned channel_start_ms, channel_max_ms, control_start_ms, control_max_ms;
    int control_enabled, local_window, official_channel;
};
/* Check generated declarations against the SAME original native cfg and
 * projections. Expected entries/candidates are ordered host analysis data.
 * No header/CTL parsing here, no caps check, execution, or persistence.
 * Header-only regular FD, borrowed and offset-preserved. Summary atomic on
 * every refusal. Unknown comments/body policy remains the original reader's;
 * this does not attest an arbitrary shell script's executable body. */
int gen_verify_fd(int fd, const char *app,
                  const struct gen_field *fields, size_t field_count,
                  const struct gen_candidate *candidates, size_t candidate_count,
                  struct gen_summary *out);
#endif
