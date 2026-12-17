/* Inspect ONLY the original full matcher result; never copy capture values
 * across this host-only ABI. The selected branch owns the classification. */
#ifndef LX06_PROTECTED_EXPRESSION_REVIEW_FIXTURE
#error "protected expression review is fixture-only"
#endif
struct gpr_hit { int kind, branch, variables; };
size_t gpr_hit_size(void) {return sizeof(struct gpr_hit);}
int gpr_resolve(const char *phrase,const char *word,unsigned budget,struct gpr_hit *out) {
    if(!phrase||!word||!out) return EXPR_INVALID;
    struct lx06_match_result *result=calloc(1,sizeof(*result));
    if(!result) return EXPR_CAPACITY;
    struct lx06_match_candidate candidate={"protected-review",0,phrase};
    int branch=-1;
    int rc=lx06_expr_template_match(word,&candidate,1,result,&branch,budget);
    if(!rc) {
        struct gpr_hit next={result->kind,branch,result->var_count};
        *out=next;
    }
    rki_wipe(result,sizeof(*result));free(result);
    return rc;
}
