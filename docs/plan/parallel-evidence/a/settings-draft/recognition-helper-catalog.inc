/* A-05 HOST ONLY. Borrow the ORIGINAL dynamic-cache reader, never an action,
 * cache writer, catalogue parser or runtime capability grant. Include before
 * the helper save/show borrowers. All callbacks are synchronous/serialized. */
#ifndef LX06_RECOGNITION_HELPER_SAVE_FIXTURE
#error "recognition helper catalogue is fixture-only"
#endif
struct rec_helper_catalog {
    int dir,loaded,failed,result;
    struct ctl_store_root *root;
    struct wc_blob snapshot,reset;
    char path[4096];
    ctl_owner_gate gate;
    void *gate_ctx;
};
static void rec_helper_catalog_release(struct rec_helper_catalog *c) {
    wc_blob_release(&c->snapshot);wc_blob_release(&c->reset);
    ctl_store_root_release(c->root);
    if(c->dir>=0) close(c->dir);
    rec_owner_wipe(c,sizeof(*c));c->dir=-1;
}
static int rec_helper_catalog_current(struct rec_helper_catalog *c) {
    if(c->failed) return -1;
    if(!c->loaded) return 0;
    const char *path=getenv("LX06_EXTENSION_DIR");
    if(!path||strcmp(path,c->path)||ctl_store_root_current(c->root,c->dir)||
       wc_blob_current(c->dir,"dynamic.json",&c->snapshot)||
       wc_blob_current(c->dir,"dynamic.reset",&c->reset)) {
        c->failed=1;return -1;
    }
    return 0;
}
static int rec_helper_catalog_gate(void *ctx) {
    struct rec_helper_catalog *c=ctx;
    /* Check AFTER an external callback too; it can replace/remove the cache,
     * change identity or revoke the trusted environment during this call. */
    if(c->gate(c->gate_ctx)) {c->failed=1;return -1;}
    return rec_helper_catalog_current(c);
}
static int rec_helper_catalog_load(struct rec_helper_catalog *c) {
    if(!ext_has_dynamic(&schema)) return 0;
    if(!c||c->loaded||c->failed) return -1;
    const char *path=getenv("LX06_EXTENSION_DIR");
    if(!path||!*path||strlen(path)>=sizeof(c->path)) goto bad;
    strcpy(c->path,path);
    /* The managed-runner environment is the only path authority. Retain the
     * existing root validation and pin EVERY ancestor with the existing owner. */
    c->dir=ext_cache_environment();
    if(c->dir<0||!(c->root=ctl_path_root_open(c->path,c->dir))||
       wc_blob_capture(c->dir,"dynamic.json",EXT_OPTIONS_CACHE_CAP,&c->snapshot)||
       wc_blob_capture(c->dir,"dynamic.reset",0,&c->reset)||
       ext_cache_reset_requested(c->dir)!=0) goto bad;
    c->loaded=1;
    /* Missing/stale is the original seed/stored-ID path, not a successful
     * fetched catalogue. Corrupt/unsafe cache explicitly refuses this slice. */
    c->result=ext_cache_load(&schema,c->dir);
    if(c->result<0||rec_helper_catalog_current(c)) goto bad;
    return 0;
bad:
    c->failed=1;return -1;
}
