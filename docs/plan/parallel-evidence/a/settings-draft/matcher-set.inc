/* Included in the original matcher TU after template-runtime.inc.
 * Packed ASTs are private, never deserialized or supplied by a caller. */
#include "matcher-set.h"
#include <stddef.h>

#define EXPR_SET_MAGIC UINT32_C(0x53455431)
struct expr_set_row {
    uint32_t packed;
};
struct expr_set {
    uint32_t magic;
    uint64_t revision;
    size_t reserved, used;
    unsigned count, programs, branches;
    /* Fixed metadata also bounds candidate pointer space. Packed payload
     * follows the header; no internal pointers into temporary compiler state. */
    struct expr_set_row rows[EXPR_SET_MAX_ROWS];
    struct lx06_match_candidate candidates[EXPR_SET_MAX_ROWS];
    unsigned char exact[EXPR_SET_MAX_ROWS];
    unsigned char arena[];
};
/* A packed program omits the compiler's unused node/literal capacity. */
struct expr_set_program {
    uint16_t root, count, used, slots, branches, syntax;
    char names[EXPR_SLOTS][17];
    unsigned char lists[EXPR_SLOTS];
};
struct expr_set_walk {
    const struct expr_set *set;
    struct expr_program *program;
    struct expr_runtime *runtime;
    expr_set_valid_fn valid;
    void *ctx;
};
static int expr_match_inner(const char *, const struct lx06_match_candidate *, int,
                           struct lx06_match_result *, int *, unsigned *,
                           const unsigned char *, struct expr_set_walk *);
static void expr_set_clear(void *ptr, size_t bytes) {
    volatile unsigned char *p=ptr;
    while(bytes--) *p++=0;
}
static void *expr_set_reserve(struct expr_set *s, size_t n) {
    if(n>s->reserved-s->used) return NULL;
    void *p=(unsigned char *)s+s->used;
    s->used+=n; return p;
}
static int expr_set_copy_string(struct expr_set *s, const char *source, const char **out) {
    size_t n=source?expr_runtime_strlen(source,EXPR_BYTES+1):0;
    if(n>EXPR_BYTES) return EXPR_CAPACITY;
    char *copy=expr_set_reserve(s,n+1);
    if(!copy) return EXPR_CAPACITY;
    if(n) memcpy(copy,source,n);
    copy[n]=0; *out=copy; return EXPR_OK;
}
static int expr_set_pack(struct expr_set *s, const struct expr_program *p, uint32_t *offset) {
    size_t bytes=sizeof(struct expr_set_program)+p->count*sizeof(struct expr_node)+p->used;
    unsigned char *data=expr_set_reserve(s,bytes);
    if(!data) return EXPR_CAPACITY;
    *offset=(uint32_t)(data-(unsigned char *)s);
    struct expr_set_program header={.root=p->root,.count=p->count,.used=p->used,
        .slots=p->slots,.branches=p->branches,.syntax=p->syntax};
    memcpy(header.names,p->names,sizeof(header.names));
    memcpy(header.lists,p->lists,sizeof(header.lists));
    /* memcpy permits unaligned payload; no cast of packed bytes to structs. */
    memcpy(data,&header,sizeof(header)); data+=sizeof(header);
    memcpy(data,p->nodes,p->count*sizeof(struct expr_node)); data+=p->count*sizeof(struct expr_node);
    memcpy(data,p->literals,p->used); return EXPR_OK;
}
static void expr_set_unpack(const struct expr_set *s, unsigned row, struct expr_program *p) {
    const unsigned char *data=(const unsigned char *)s+s->rows[row].packed;
    struct expr_set_program header;
    memcpy(&header,data,sizeof(header)); data+=sizeof(header);
    memset(p,0,sizeof(*p));
    p->magic=EXPR_MAGIC; p->root=header.root; p->count=header.count;
    p->used=header.used; p->slots=header.slots; p->branches=header.branches; p->syntax=header.syntax;
    memcpy(p->names,header.names,sizeof(p->names)); memcpy(p->lists,header.lists,sizeof(p->lists));
    memcpy(p->nodes,data,p->count*sizeof(struct expr_node)); data+=p->count*sizeof(struct expr_node);
    memcpy(p->literals,data,p->used);
}
int lx06_expr_set_build(const struct lx06_match_candidate *cands, int count, uint64_t revision,
                       size_t limit, struct expr_set **out) {
    if(!out || !revision || count<0 || count>EXPR_SET_MAX_ROWS || (count && !cands)) return EXPR_INVALID;
    if(limit<sizeof(struct expr_set) || limit>EXPR_SET_MAX_BYTES) return EXPR_CAPACITY;
    struct expr_set *s=calloc(1,limit);
    struct expr_program *p=calloc(1,sizeof(*p));
    if(!s || !p) { free(s); free(p); return EXPR_CAPACITY; }
    s->reserved=limit; s->used=sizeof(*s); s->revision=revision; s->count=(unsigned)count;
    int rc=EXPR_OK;
    for(int i=0;i<count;i++) {
        if(!cands[i].phrase) { rc=EXPR_INVALID; break; }
        struct expr_set_row *row=&s->rows[i];
        struct lx06_match_candidate *candidate=&s->candidates[i];
        rc=expr_set_copy_string(s,cands[i].script,&candidate->script); if(rc) break;
        rc=expr_set_copy_string(s,cands[i].phrase,&candidate->phrase); if(rc) break;
        candidate->line=cands[i].line;
        rc=lx06_expr_compile(candidate->phrase,strlen(candidate->phrase),p); if(rc) break;
        for(unsigned v=0;v<p->slots;v++) if(p->lists[v]) { rc=EXPR_LIST_PENDING; break; }
        if(rc) break;
        s->exact[i]=(unsigned char)(!p->syntax && !p->slots);
        rc=expr_set_pack(s,p,&row->packed); if(rc) break;
        s->programs++; s->branches+=p->branches;
    }
    expr_set_clear(p,sizeof(*p)); free(p);
    if(rc) { expr_set_clear(s,limit); free(s); return rc; }
    /* Retain only actual bytes. The temporary bounded arena and the compact
     * object briefly coexist; usage reports steady allocation, NOT build peak. */
    struct expr_set *compact=calloc(1,s->used);
    if(!compact) { expr_set_clear(s,limit); free(s); return EXPR_CAPACITY; }
    memcpy(compact,s,s->used);
    for(unsigned i=0;i<s->count;i++) {
        compact->candidates[i].script=(const char *)compact+(s->candidates[i].script-(const char *)s);
        compact->candidates[i].phrase=(const char *)compact+(s->candidates[i].phrase-(const char *)s);
    }
    compact->reserved=compact->used; compact->magic=EXPR_SET_MAGIC;
    expr_set_clear(s,limit); free(s);
    *out=compact; return EXPR_OK;
}
int lx06_expr_set_usage(const struct expr_set *s, struct expr_set_usage *out) {
    if(!s || s->magic!=EXPR_SET_MAGIC || !out) return EXPR_INVALID;
    *out=(struct expr_set_usage){s->reserved,s->used,sizeof(struct expr_program)+sizeof(struct expr_runtime),
                                s->count,s->programs,s->branches};
    return EXPR_OK;
}
static int expr_set_pattern(struct expr_set_walk *walk, unsigned row, const char *norm,
                           const struct raw_map *map, unsigned *remaining, struct expr_runtime_hit *out) {
    if(!walk->valid(walk->ctx,walk->set->revision)) return EXPR_SOURCE_STALE;
    expr_set_unpack(walk->set,row,walk->program);
    return expr_runtime_program(walk->program,walk->runtime,norm,map,remaining,out);
}
int lx06_expr_set_match(const struct expr_set *s, const char *text, uint64_t revision,
                       expr_set_valid_fn valid, void *ctx, struct lx06_match_result *out,
                       int *branch, unsigned budget) {
    if(!s || s->magic!=EXPR_SET_MAGIC || !text || !valid || !out || !branch ||
       !budget || budget>EXPR_MATCH_STEPS) return EXPR_INVALID;
    if(revision!=s->revision || !valid(ctx,revision)) return EXPR_SOURCE_STALE;
    size_t n=expr_runtime_strlen(text,513);
    if(n>512) return EXPR_CAPACITY;
    char copy[513]; memcpy(copy,text,n); copy[n]=0;
    if(!expr_valid_utf8(copy,n)) { expr_set_clear(copy,sizeof(copy)); return EXPR_INVALID; }
    struct expr_set_walk walk={.set=s,.valid=valid,.ctx=ctx};
    walk.program=calloc(1,sizeof(*walk.program)); walk.runtime=calloc(1,sizeof(*walk.runtime));
    if(!walk.program || !walk.runtime) {
        free(walk.program); free(walk.runtime); expr_set_clear(copy,sizeof(copy)); return EXPR_CAPACITY;
    }
    struct lx06_match_result next; int selected=-1;
    int rc=expr_match_inner(copy,s->candidates,(int)s->count,&next,&selected,&budget,s->exact,&walk);
    if(!rc && !valid(ctx,revision)) rc=EXPR_SOURCE_STALE;
    if(!rc) { *out=next; *branch=selected; }
    expr_set_clear(&next,sizeof(next)); expr_set_clear(copy,sizeof(copy));
    expr_set_clear(walk.program,sizeof(*walk.program)); expr_set_clear(walk.runtime,sizeof(*walk.runtime));
    free(walk.program); free(walk.runtime); return rc;
}
void lx06_expr_set_free(struct expr_set *s) {
    if(!s) return;
    size_t n=s->reserved; expr_set_clear(s,n); free(s);
}
