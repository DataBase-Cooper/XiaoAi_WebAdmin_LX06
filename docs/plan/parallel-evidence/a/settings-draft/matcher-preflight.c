/* Host-only T23 introspection. Build beside the SHA-pinned, existing WT1
 * isolated matcher. No recognition/parser/pinyin implementation is copied. */
#ifndef LX06_PREFLIGHT_DRAFT_FIXTURE
#error "T23 fixture only: exclude from production"
#endif
#ifndef LX06_PREFLIGHT_MATCHER_INCLUDED
#include "template-matcher.c"
#endif
#include "wake_pinyin.h"
#include "wake_policy.h"

struct a_segment {
    int variable, minimum, maximum;
    char literal[513];
};
struct a_pattern {
    int count, fixed, variables;
    struct a_segment segments[8];
};

int a_describe(const char *phrase, struct a_pattern *out) {
    struct lx06_pat pat;
    if (!out) return 0;
    memset(out, 0, sizeof(*out));
    if (!parse_pat(phrase, &pat)) return 0;
    out->count = pat.segs; out->fixed = pat.fixed; out->variables = pat.vars;
    for (int i = 0; i < pat.segs; ++i) {
        out->segments[i].variable = pat.seg[i].var;
        out->segments[i].minimum = pat.seg[i].vmin;
        out->segments[i].maximum = pat.seg[i].vmax;
        strcpy(out->segments[i].literal, pat.seg[i].lit);
    }
    return 1;
}

/* Keep the result ABI private; structured captures still belong to K1. */
int a_resolve(const char *text, const struct lx06_match_candidate *c, int n, int *index) {
    struct lx06_match_result result;
    if (!index || lx06_template_match(text, c, n, &result)) return -1;
    *index = result.index;
    return result.kind;
}

/* The existing warning scorer has an eight-syllable comparison budget. A
 * missing character or longer phrase is explicitly unexamined, never safe. */
int a_pronunciation(const char *left, const char *right, float *score) {
    char a[1025], b[1025];
    int na, nb;
    if (!left || !right || !score) return 0;
    *score = 0;
    na = wake_pinyin_phrase(left, a, sizeof(a));
    nb = wake_pinyin_phrase(right, b, sizeof(b));
    if (na < 1 || na > 8 || nb < 1 || nb > 8) return 0;
    *score = wake_pinyin_warn_similarity(left, right);
    return 1;
}

float a_pronunciation_threshold(void) { return WAKE_PINYIN_WARN; }
