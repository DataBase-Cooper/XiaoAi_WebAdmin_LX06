/* Host-only warning inspection AFTER the one existing expression runtime.
 * Reuse its compiler, branch expansion and lowering. Never match text here. */
#ifndef LX06_EXPRESSION_REVIEW_FIXTURE
#error "expression review is fixture-only"
#endif
struct ger_shape {
    int branches, syntax, supported, count, fixed, variables;
    struct a_segment segments[9];
};
_Static_assert(sizeof(((struct lx06_seg *)0)->lit)==sizeof(((struct a_segment *)0)->literal),
    "review literal ABI");
_Static_assert(sizeof(((struct lx06_pat *)0)->seg)/sizeof(struct lx06_seg)<=9,
    "review segment ABI");
size_t ger_shape_size(void) {return sizeof(struct ger_shape);}
/* No live loans escape. All failure outputs are unchanged. Unsupported shapes
 * are explicit metadata, never an empty/disjoint pattern. */
static int ger_condition(const char *phrase,unsigned branch,unsigned condition,
        int single,unsigned *conditions,struct ger_shape *out) {
    if(!phrase||!out) return EXPR_INVALID;
    struct expr_program *p=calloc(1,sizeof(*p));
    struct expr_branch *b=calloc(1,sizeof(*b));
    struct lx06_pat *pat=calloc(1,sizeof(*pat));
    struct ger_shape *shape=calloc(1,sizeof(*shape));
    int rc=EXPR_CAPACITY;
    if(!p||!b||!pat||!shape) goto done;
    rc=lx06_expr_compile(phrase,strnlen(phrase,EXPR_BYTES+1),p);
    if(!rc) rc=lx06_expr_branch(p,branch,b);
    if(rc) goto done;
    if(condition>=b->count) {rc=EXPR_INVALID;goto done;}
    shape->branches=p->branches;shape->syntax=p->syntax;
    int lists=0;
    for(unsigned i=0;i<p->slots;i++) lists|=p->lists[i];
    /* The current original matcher refuses a list ANYWHERE in the program,
     * even when a scalar-only OR branch could otherwise match this text. */
    if((!single||b->count==1)&&!lists) {
        rc=expr_lower(p,&b->conditions[condition],pat);
        if(rc) goto done;
        shape->supported=1;shape->count=pat->segs;
        shape->fixed=pat->fixed;shape->variables=pat->vars;
        for(int i=0;i<pat->segs;i++) {
            struct a_segment *s=&shape->segments[i];
            s->variable=pat->seg[i].var;
            s->minimum=pat->seg[i].vmin;s->maximum=pat->seg[i].vmax;
            memcpy(s->literal,pat->seg[i].lit,sizeof(s->literal));
        }
    }
    *out=*shape;
    if(conditions) *conditions=b->count;
done:
    if(p) {rki_wipe(p,sizeof(*p));free(p);}
    if(b) {rki_wipe(b,sizeof(*b));free(b);}
    if(pat) {rki_wipe(pat,sizeof(*pat));free(pat);}
    if(shape) {rki_wipe(shape,sizeof(*shape));free(shape);}
    return rc;
}
/* Preserve the original single-condition accessor and its unsupported marker. */
int ger_describe(const char *phrase,unsigned branch,struct ger_shape *out) {
    return ger_condition(phrase,branch,0,1,NULL,out);
}
/* AND conditions remain separate anchored patterns. No concatenation, score
 * summation, capture inference or text matching occurs in this accessor.
 * Both outputs remain unchanged on failure, including invalid indices. */
int ger_describe_condition(const char *phrase,unsigned branch,unsigned condition,
        unsigned *conditions,struct ger_shape *out) {
    if(!conditions) return EXPR_INVALID;
    return ger_condition(phrase,branch,condition,0,conditions,out);
}
