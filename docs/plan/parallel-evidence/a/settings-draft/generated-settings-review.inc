/* Read-only synchronous loan from the SAME generated-settings-view snapshot.
 * No cfg parser, re-open, model connector, writer or runtime authorization. */
#ifndef LX06_GENERATED_SETTINGS_REVIEW_FIXTURE
#error "generated settings review is fixture-only"
#endif
#include "generated-settings-review.generated.h"
struct gsr_source {
    const struct cfg *cfg;
    const struct decl_table *table;
    struct rec_effective effective;
};
/* The caller retains the snapshot, immutable, through copying the projection.
 * These pointers must never outlive it. Failure leaves output unchanged. */
static int gsr_borrow(const struct gsv_snapshot *s,struct gsr_source *out) {
    if(!s||!s->object||!s->object->effective||!out) return CFG_INVALID;
    const struct rec_record *r=s->object->effective;
    if(r->table.source!=&r->cfg) return CFG_INVALID;
    *out=(struct gsr_source){&r->cfg,&r->table,r->effective};return CFG_OK;
}
/* The existing warning walk only understands simple templates. Decide this
 * with the CURRENT native compiler before its old shape accessor is used.
 * OR/AND/quotes/lists are pending, not safe/disjoint or malformed configs. */
int gsr_compatible(const char *phrase) {
    if(!phrase) return CFG_INVALID;
    struct expr_program *p=malloc(sizeof(*p));
    if(!p) return CFG_CAPACITY;
    int rc=lx06_expr_compile(phrase,strnlen(phrase,EXPR_BYTES+1),p);
    if(!rc) {
        struct a_pattern shape;
        rc=p->syntax?0:a_describe(phrase,&shape)?1:0;
        rki_wipe(&shape,sizeof(shape));
    }
    rki_wipe(p,sizeof(*p));free(p);return rc;
}
int gsr_source(const struct gsv_snapshot *s,struct gsr_source *out) {
    return gsr_borrow(s,out);
}
int gsr_render(const struct gsv_snapshot *s,size_t budget,struct gsv_json *out) {
    return gsv_render(s,budget,out);
}
void gsr_json_close(struct gsv_json *out) {gsv_json_close(out);}
