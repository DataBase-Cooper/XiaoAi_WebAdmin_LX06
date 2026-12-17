/* HOST ONLY. One event folded into an in-memory catalogue candidate using
 * ORIGINAL runner/cache functions. No cache publication, settings or receipt.
 * Serialize callers; every view is borrowed inside the original snapshot. */
#ifndef LX06_EXTENSION_CATALOG_PREVIEW_FIXTURE
#error "catalogue preview is fixture-only"
#endif
struct rec_extension_catalog_preview {
    const struct rec_extension_state_snapshot *snapshot;
    const char *options,*values;
    size_t options_length,values_length;
    int (*current)(const struct rec_extension_catalog_preview *);
};
struct rec_extension_catalog_preview_receipt {
    int attempted,merged,validated,entered,observer_result,current_failed;
};
typedef int (*rec_extension_catalog_preview_observer)(const struct rec_extension_catalog_preview *,void *);
struct rla_work {
    struct rec_extension_catalog_preview view;
    struct rec_extension_catalog_preview_receipt receipt;
    struct rkz_work *snapshot;
    char options[EXT_EVENT_CAP+1],values[EXT_EVENT_CAP+1];
    char canonical_options[EXT_EVENT_CAP+1],canonical_values[EXT_EVENT_CAP+1];
    size_t options_length,values_length;
    int checking,failed;
};
static struct rla_work *rla_active;
static int rla_current(const struct rec_extension_catalog_preview *);
static void rla_fail(struct rla_work *w) {
    w->failed=1;w->receipt.current_failed=1;rkz_fail(w->snapshot);errno=ECANCELED;
}
static int rla_view(struct rla_work *w) {
    return w->view.snapshot!=&w->snapshot->view||w->view.options!=w->options||
        w->view.values!=w->values||w->view.options_length!=w->options_length||
        w->view.values_length!=w->values_length||w->view.current!=rla_current||
        memcmp(w->options,w->canonical_options,sizeof(w->options))||
        memcmp(w->values,w->canonical_values,sizeof(w->values));
}
static int rla_current(const struct rec_extension_catalog_preview *view) {
    struct rla_work *w=rla_active;
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=rla_view(w)||w->snapshot!=rkz_active||
        rkz_current(&w->snapshot->view)||rla_view(w);
    w->checking=0;if(bad) rla_fail(w);return bad?-1:0;
}
static int rec_extension_catalog_preview_consume(const struct rec_extension_state_snapshot *snapshot,
        rec_extension_catalog_preview_observer observe,void *ctx,
        struct rec_extension_catalog_preview_receipt *receipt) {
    struct rkz_work *z=rkz_active;
    /* Authenticate the pointer BEFORE following caller members. No attempt or
     * output mutation on an invalid/expired/reentrant call. */
    if(rla_active||!z||snapshot!=&z->view||z->checking||z->failed||
       z->catalog_preview_attempted||!observe||!receipt) return -1;
    struct rla_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    struct ext_schema *s=calloc(1,sizeof(*s));
    if(!s) {rec_owner_wipe(w,sizeof(*w));free(w);return -1;}
    z->catalog_preview_attempted=1;w->snapshot=z;rla_active=w;w->checking=1;
    w->receipt.attempted=1;w->receipt.observer_result=-1;int rc=-1;
    if(rkz_current(snapshot)||!rec_extension_handoff_active) goto done;
    const struct ext_schema *source=&rec_extension_handoff_active->retained;
    if(source->doc.source!=source->json||
       (source->options_doc.source&&source->options_doc.source!=source->options_json)) goto done;
    memcpy(s,source,sizeof(*s));s->doc.source=s->json;
    if(source->options_doc.source) s->options_doc.source=s->options_json;
    /* Same per-event merge as webd_extension_main. This is NOT its accumulated
     * output history: an unobserved earlier event must never be invented. */
    if(ext_has_dynamic(source)) {
        if(ext_event_has(snapshot->event,"options")&&
           ext_cache_merge(source,"options",source->options_json,snapshot->event,w->options)) goto done;
        if(ext_event_has(snapshot->event,"values")&&
           ext_cache_merge(source,"values",source->current_json,snapshot->event,w->values)) goto done;
    }
    if(!w->options[0]) strcpy(w->options,source->options_json);
    if(!w->values[0]) strcpy(w->values,source->current_json);
    w->receipt.merged=1;
    /* Install the whole candidate catalogue into a PRIVATE copy first. Reuse
     * original public-schema, tokenizer and ext_cache_current/ext_value.
     * Original retained schema/tokenizer pointers are never rebased in place. */
    strcpy(s->options_json,w->options);strcpy(s->current_json,w->values);
    if((s->options_json[0]&&(!ext_public_schema(s->options_json,s)||
        !ext_event_has(s->options_json,"options")||
        xz_json_parse(&s->options_doc,s->options_json,strlen(s->options_json))))||
       (s->current_json[0]&&(!ext_public_schema(s->current_json,s)||
        ext_cache_current(s,s->current_json)))) goto done;
    /* A report cannot mint its own "previously accepted current" exception.
     * Request admissibility uses ONLY the original source's saved-current
     * exception, seeds/default and this candidate's explicit options. This
     * preview does not change the original runner's report/commit semantics. */
    unsigned reported=s->current_mask;s->current_mask=source->current_mask;
    for(int f=0;f<s->nf;f++) if(s->fields[f].dynamic&&(reported&(1U<<f))) {
        char candidate[EXT_OPTION_VALUE+1];memcpy(candidate,s->current[f],sizeof(candidate));
        memcpy(s->current[f],source->current[f],sizeof(s->current[f]));
        int allowed=ext_dynamic_allowed(s,f,candidate);rec_owner_wipe(candidate,sizeof(candidate));
        if(!allowed) goto done;
    }
    if(rkz_current(snapshot)) goto done;
    w->receipt.validated=1;
    w->options_length=strlen(w->options);w->values_length=strlen(w->values);
    memcpy(w->canonical_options,w->options,sizeof(w->options));
    memcpy(w->canonical_values,w->values,sizeof(w->values));
    /* The large parser/schema temporary is gone before the external borrow. */
    rec_owner_wipe(s,sizeof(*s));free(s);s=NULL;
    w->view=(struct rec_extension_catalog_preview){snapshot,w->options,w->values,
        w->options_length,w->values_length,rla_current};w->checking=0;
    if(rla_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rla_current(&w->view);rc=w->receipt.observer_result||current?-1:0;
done:
    if(s) {rec_owner_wipe(s,sizeof(*s));free(s);}
    if(rc) rla_fail(w);
    *receipt=w->receipt;rla_active=NULL;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
