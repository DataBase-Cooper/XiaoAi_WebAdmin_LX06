/* Synthetic diagnostics only; no public registration or lifetime extension. */
#include "extension-catalog-preview.inc"
int rlat_consume(const struct rec_extension_state_snapshot *s,
        rec_extension_catalog_preview_observer observe,void *ctx,
        struct rec_extension_catalog_preview_receipt *receipt) {
    return rec_extension_catalog_preview_consume(s,observe,ctx,receipt);
}
int rlat_current(const struct rec_extension_catalog_preview *v) {return rla_current(v);}
int rlat_active(void) {return !!rla_active;}
int rlat_attempted(void) {return rkz_active?rkz_active->catalog_preview_attempted:-1;}
int rlat_size(void) {return sizeof(struct rla_work);}
int rlat_schema_size(void) {return sizeof(struct ext_schema);}
#ifdef RKZ_NATIVE
static int rla_native_callback(const struct rec_extension_catalog_preview *v,void *ctx) {
    (void)ctx;
    assert(!v->current(v)&&v->options_length==strlen(v->options)&&v->values_length==strlen(v->values));
    assert(v->options_length&&strstr(v->options,"candidate")&&!strstr(v->options,"fixture_private"));
    assert(v->values_length&&strstr(v->values,"candidate"));
    assert(!rkp_audit()&&rkp_pending->captured);
    puts("catalog_preview_cycles=1 original_merge=1 cache_published=0 settings_written=0 inert_job=1");return 0;
}
void rla_native_observe(const struct rec_extension_state_snapshot *v) {
    struct rec_extension_catalog_preview_receipt receipt={0};
    assert(!rec_extension_catalog_preview_consume(v,rla_native_callback,NULL,&receipt));
    assert(receipt.attempted&&receipt.merged&&receipt.validated&&receipt.entered);
    assert(!receipt.observer_result&&!receipt.current_failed&&!rla_active);
    printf("catalog_preview_rpc_used=%lld\n",(long long)rxb_value(2));
}
#endif
