#include "wake-dispatch-result.h"
#include <string.h>
const char lx06_k1_fixture_only[] = "LX06_TEST_FIXTURE_ONLY:K1-rev1";

int lx06_k1_match_stub(const char *text, const struct lx06_match_candidate *c,
                      int count, enum lx06_k1_source source,
                      uint64_t owner, uint64_t epoch,
                      struct lx06_k1_dispatch_view *out) {
    if (!out) return -1;
    memset(out, 0, sizeof(*out));
    out->match.index = -1;
    out->line = -1;
    if (!text || !owner || !epoch || count < 0 || count > 128 ||
        (count && !c) || (source != LX06_K1_LOCAL && source != LX06_K1_OFFICIAL))
        return -1;
    out->owner = owner;
    out->epoch = epoch;
    out->source = source;
    if (lx06_template_match(text, c, count, &out->match)) return -1;
    if (out->match.kind == LX06_MATCH_EXACT || out->match.kind == LX06_MATCH_TEMPLATE) {
        int i = out->match.index;
        out->script = c[i].script;
        out->line = c[i].line;
        out->text = text;
    }
    return 0;
}

int lx06_k1_accept_stub(const struct lx06_k1_dispatch_view *r,
                        uint64_t owner, uint64_t epoch) {
    return r && owner && epoch && r->owner == owner && r->epoch == epoch &&
        r->script && r->script[0] &&
        (r->match.kind == LX06_MATCH_EXACT || r->match.kind == LX06_MATCH_TEMPLATE);
}
