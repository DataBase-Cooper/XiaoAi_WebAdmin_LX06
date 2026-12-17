/* A-05 HOST ONLY. Copy an original writer's synchronous declaration loan.
 * Include after generated-settings-review.inc. No parser/lock/permission
 * owner. Caller must retain the ORIGINAL source/dependency lease separately.
 * This copy does not prove that its source is current or authorize a write. */
#ifndef LX06_DECLARATION_SNAPSHOT_REVIEW_FIXTURE
#error "declaration snapshot review is fixture-only"
#endif
struct gdr_snapshot {
    struct cfg cfg;
    struct decl_table table;
    struct ctl_map overrides;
};
struct gdr_source { const struct cfg *cfg; const struct decl_table *table; };
size_t gdr_size(void) { return sizeof(struct gdr_snapshot); }
void gdr_close(struct gdr_snapshot *s) {
    if(s) { rki_wipe(s,sizeof(*s));free(s); }
}
/* cfg/table are already validated native objects from the SAME declaration
 * visitor. Record is its locked retained record, not a caller's replacement.
 * Reuse the existing reserved-map parser solely for public override markers.
 * No declaration parse/compile or model callback. Output unchanged on error. */
int gdr_copy(const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t bytes,struct gdr_snapshot **out) {
    if(!cfg||!table||table->source!=cfg||!record||!out||bytes>CFG_BYTES||
       strnlen(record,bytes+1)!=bytes) return CFG_INVALID;
    struct gdr_snapshot *s=calloc(1,sizeof(*s));
    if(!s) return CFG_CAPACITY;
    int rc=CFG_INVALID;
    if(ctl_stored_map(record,&s->overrides)) goto done;
    memcpy(&s->cfg,cfg,sizeof(s->cfg));memcpy(&s->table,table,sizeof(s->table));
    s->table.source=&s->cfg;
    *out=s;s=NULL;rc=CFG_OK;
done:
    gdr_close(s);return rc;
}
int gdr_source(const struct gdr_snapshot *s,struct gdr_source *out) {
    if(!s||!out||s->table.source!=&s->cfg) return CFG_INVALID;
    *out=(struct gdr_source){&s->cfg,&s->table};return CFG_OK;
}
/* SAME original two-pass public serializer as gsv_render, with no fabricated
 * rec_effective modes/paths. Public bytes own no source pointers. */
int gdr_render(const struct gdr_snapshot *s,size_t budget,struct gsv_json *out) {
    if(!s||s->table.source!=&s->cfg||!out||out->data||out->bytes||budget>GSV_BYTES)
        return CFG_INVALID;
    struct gsv_buf count={.capacity=budget};
    if(gsv_public(&s->cfg,&s->overrides,&count)) return count.error?count.error:CFG_INVALID;
    char *data=malloc(count.used+1);
    if(!data) return CFG_CAPACITY;
    struct gsv_buf write={.data=data,.capacity=count.used};
    int rc=gsv_public(&s->cfg,&s->overrides,&write);
    if(rc||write.used!=count.used) {
        rki_wipe(data,count.used+1);free(data);return write.error?write.error:CFG_INVALID;
    }
    *out=(struct gsv_json){data,count.used};return CFG_OK;
}
