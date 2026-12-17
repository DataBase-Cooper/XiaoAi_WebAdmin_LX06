/* HOST ONLY. Original HTTP review bundle consumes the SAME rkw/rkm borrow.
 * No route registration, parser, execution or recovery authority. */
#ifndef LX06_EXTENSION_WEB_HTTP_FIXTURE
#error "extension web HTTP composition is fixture-only"
#endif
/* Invoked THROUGH the existing rkm guard, including the original settings
 * writer's file-fsync -> rename boundary. Never recurse into writer/current
 * from here. The existing bundle rejects recursive lease callbacks itself. */
static int rku_dependencies_current(void) {
    if(!web_active) return 0; /* Original preparation has not opened dirs yet. */
    for(size_t i=0;i<3;i++)
        if(ctl_store_root_current(web_active->roots[i],web_active->dirs[i])) return -1;
    return web_review_bundle_current()||
        (web_active->catalog&&web_catalog_current(web_active->catalog))?-1:0;
}
/* Only the original audit phase, BEFORE the catalog captures effective
 * records, may intentionally advance the target record. Later writes would
 * invalidate already reviewed projections. Reject before IO and poison the
 * shared borrow even if a containing callback ignores the refusal. */
static int rku_save(const char *next,size_t length,struct rka_receipt *receipt) {
    if(!rkw_active||!rkw_active->view||!web_active||!web_bundle||
       web_bundle->writer!=web_active||!web_bundle->lease||web_bundle->acquiring||
       web_bundle->checking||web_bundle->ending||web_bundle->failed||
       web_bundle->original_done||web_active->catalog||web_active->catalog_acquiring||
       web_writer_current()) {
        if(rkm_active) rkm_active->failed=1;
        return -1;
    }
    int rc=rkw_save(next,length,receipt);
    /* Preserve original receipt facts on a committed save followed by lease
     * loss. Do not roll back, retry or relabel it as an untouched record. */
    if(!rc&&web_writer_current()) {
        if(rkm_active) rkm_active->failed=1;
        return -1;
    }
    return rc;
}
