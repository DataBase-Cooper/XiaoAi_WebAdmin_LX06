/* A-owned HOST ONLY. Borrow the existing settings writer scope BEFORE wake.
 * Include after ctl-owner/ctl-writer and the existing wc_blob helpers.
 * This retains the original lock description; it is no public lease service.
 * Runtime authorization/caps/session remain the external owner's obligation. */
#ifndef LX06_BOUND_SOURCE_FIXTURE
#error "bound settings source is fixture-only"
#endif
struct bound_source {
    int store,lock,scripts,failed,checking;
    struct ctl_store_root *store_root,*scripts_root;
    struct ctl_revision *script;
    struct wc_blob record;
    char file[80];
    uint64_t owner,epoch;
    struct cfg effective;
};
typedef int (*bound_source_review)(const struct cfg *,void *);
static void bound_source_erase(void *data,size_t size) {
    volatile unsigned char *p=data;
    for(size_t i=0;i<size;i++) p[i]=0;
}
static void bound_source_release(struct bound_source *s) {
    if(!s) return;
    ctl_owner_release(s->script);wc_blob_release(&s->record);
    if(s->lock>=0) close(s->lock); /* no LOCK_UN on a borrowed description */
    if(s->store>=0) close(s->store);
    if(s->scripts>=0) close(s->scripts);
    ctl_store_root_release(s->store_root);ctl_store_root_release(s->scripts_root);
    bound_source_erase(s,sizeof(*s));
    free(s);
}
static int bound_source_current(struct bound_source *s,const char *name,
                                 uint64_t owner,uint64_t epoch) {
    if(!s) return -1;
    if(s->failed||s->checking||!name||strcmp(name,s->script->name)||
       owner!=s->owner||epoch!=s->epoch) { s->failed=1;return -1; }
    s->checking=1;
    int fd=-1,rc=-1;
    if(ctl_store_root_current(s->store_root,s->store)||
       ctl_store_root_current(s->scripts_root,s->scripts)||
       cfg_store_lock_valid(s->store,s->lock)||
       wc_blob_current(s->store,s->file,&s->record)) goto done;
    fd=ctl_revision_open(s->scripts,name,s->script);
    if(fd>=0) rc=0;
done:
    if(fd>=0) close(fd);
    s->checking=0;
    if(rc) s->failed=1;
    return rc;
}
typedef int (*bound_source_captured)(struct bound_source *,void *);
static struct bound_source *bound_source_acquire_impl(void *scope,int scripts,
        const char *path,const char *name,uint64_t owner,uint64_t epoch,
        bound_source_review review,void *context,cfg_list_approve approve,void *source_context,
        bound_source_captured captured,cfg_startup_approve startup) {
    if(!scope||!path||!name||!review||!settings_name(name)||!owner||!epoch||
       ctl_writer_current(scope)||!ctl_script_dir(scripts)) return NULL;
    struct bound_source *s=calloc(1,sizeof(*s));
    struct cfg *defaults=NULL;struct ctl_map *map=NULL;char current[CFG_BYTES+1]={0};
    if(!s) return NULL;
    s->store=s->lock=s->scripts=-1;s->owner=owner;s->epoch=epoch;
    s->store=fcntl(ctl_writer_store(scope),F_DUPFD_CLOEXEC,0);
    s->lock=fcntl(ctl_writer_lock(scope),F_DUPFD_CLOEXEC,0);
    s->scripts=fcntl(scripts,F_DUPFD_CLOEXEC,0);
    if(s->store<0||s->lock<0||s->scripts<0) goto bad;
    s->store_root=ctl_store_root_open(s->store);
    s->scripts_root=ctl_path_root_open(path,s->scripts);
    s->script=ctl_capture(s->scripts,name);
    snprintf(s->file,sizeof(s->file),"%s.json",name);
    if(!s->store_root||!s->scripts_root||!s->script||
       wc_blob_capture(s->store,s->file,CFG_BYTES,&s->record)) goto bad;
    if(captured&&captured(s,source_context))goto bad;
    defaults=malloc(sizeof(*defaults));map=calloc(1,sizeof(*map));
    size_t extent;
    /* Reuse the unique full-script parser and existing stored overlay.
     * No 8KiB prefix truncation, first-App inference or second header parser. */
    if(!defaults||!map||cfg_store_read(s->store,name,current)<0||
       (s->record.present&&strcmp(current,(const char *)s->record.bytes))||
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
       (
#ifdef LX06_STARTUP_LIST_FIXTURE
        startup?cfg_parse_script_startup(s->script->bytes,s->script->size,defaults,&extent,approve,source_context,startup):
#else
        startup?CFG_INVALID:
#endif
        approve?cfg_parse_script_rows(s->script->bytes,s->script->size,defaults,&extent,approve,source_context):
        cfg_parse_script(s->script->bytes,s->script->size,defaults,&extent))||
#else
       approve||startup||cfg_parse_script(s->script->bytes,s->script->size,defaults,&extent)||
#endif
       ctl_stored_map(current,map)||
       (startup?ctl_effective_startup(defaults,map,&s->effective,approve,source_context,startup):
        approve?ctl_effective_rows(defaults,map,&s->effective,approve,source_context):
        ctl_effective(defaults,map,&s->effective))||
       ctl_writer_current(scope)||bound_source_current(s,name,owner,epoch)||
       review(&s->effective,context)||ctl_writer_current(scope)||
       bound_source_current(s,name,owner,epoch)) goto bad;
    bound_source_erase(current,sizeof(current));
    bound_source_erase(defaults,sizeof(*defaults));free(defaults);
    bound_source_erase(map,sizeof(*map));free(map);return s;
bad:
    bound_source_erase(current,sizeof(current));
    if(defaults) {bound_source_erase(defaults,sizeof(*defaults));free(defaults);}
    if(map) {bound_source_erase(map,sizeof(*map));free(map);}
    bound_source_release(s);return NULL;
}
static struct bound_source *bound_source_acquire(void *scope,int scripts,
        const char *path,const char *name,uint64_t owner,uint64_t epoch,
        bound_source_review review,void *context) {
    return bound_source_acquire_impl(scope,scripts,path,name,owner,epoch,review,context,NULL,NULL,NULL,NULL);
}
#ifdef LX06_TYPED_CTL_WINDOW_FIXTURE
static struct bound_source *bound_source_acquire_rows(void *scope,int scripts,
        const char *path,const char *name,uint64_t owner,uint64_t epoch,
        bound_source_review review,void *context,cfg_list_approve approve,void *source_context,
        bound_source_captured captured) {
    return approve&&captured?bound_source_acquire_impl(scope,scripts,path,name,owner,epoch,
        review,context,approve,source_context,captured,NULL):NULL;
}
static struct bound_source *bound_source_acquire_startup(void *scope,int scripts,
        const char *path,const char *name,uint64_t owner,uint64_t epoch,
        bound_source_review review,void *context,cfg_list_approve approve,void *source_context,
        bound_source_captured captured,cfg_startup_approve startup) {
    return startup&&captured?bound_source_acquire_impl(scope,scripts,path,name,owner,epoch,
        review,context,approve,source_context,captured,startup):NULL;
}
#endif
static int bound_source_resolve(void *ctx,const char *name,uint64_t owner,
                                uint64_t epoch,const struct cfg **out) {
    struct bound_source *s=ctx;
    if(!out||bound_source_current(s,name,owner,epoch)) return -1;
    *out=&s->effective;return 0;
}
