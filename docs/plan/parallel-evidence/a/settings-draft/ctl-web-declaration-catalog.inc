/* A-owned HOST ONLY. Include after ctl-web-declaration-review.inc and the
 * extracted ORIGINAL appmeta_count/get. Borrow the existing web writer dirs
 * and settings lock; no lock reacquire, script execution or production route.
 * A flat-directory CatalogReviewProvider is not a web88 catalog. */
#if !defined(LX06_WEB_DECLARATION_CATALOG_FIXTURE) || !defined(LX06_WEB_DECLARATION_REVIEW_FIXTURE)
#error "complete web catalog is fixture-only"
#endif
#include <dirent.h>
#define WC_COUNT 32u
#define WC_BYTES (2u*1024u*1024u)
struct wc_blob { struct stat stat; size_t size; unsigned char *bytes; int present; };
struct wc_entry {
    char name[65];
    struct ctl_revision *copies[2]; /* persistent first, temporary fallback */
    struct wc_blob record;
};
struct web_declaration_catalog {
    struct web_writer_call *owner;
    struct wc_blob metadata;
    struct wc_blob target_record;
    struct wc_entry entries[WC_COUNT];
    size_t count, used;
    int own_metadata, visiting;
};
struct web_catalog_summary { size_t scripts, apps, channel_only; };
typedef int (*web_catalog_session)(const char *script,const char *app,enum cfg_session_kind *,void *);

static void wc_blob_release(struct wc_blob *b) {
    if(b->bytes) {
        volatile unsigned char *p=b->bytes;
        for(size_t i=0;i<b->size;i++) p[i]=0;
        free(b->bytes);
    }
    memset(b,0,sizeof(*b));
}
/* Missing is an explicit observation; unsafe/error is never missing. */
static int wc_blob_capture(int dir,const char *name,size_t cap,struct wc_blob *b) {
    int fd=app_open_file(dir,name,O_RDONLY);
    if(fd<0) return errno==ENOENT?0:-1;
    struct stat after; int rc=-1;
    if(fstat(fd,&b->stat)||b->stat.st_size<0||(uintmax_t)b->stat.st_size>cap) goto done;
    b->size=(size_t)b->stat.st_size;
    b->bytes=calloc(b->size+1,1);
    if(!b->bytes||ctl_pread_exact(fd,(char *)b->bytes,b->size,0)||
       fstat(fd,&after)||!ctl_same_stat(&b->stat,&after)) goto done;
    b->present=1;rc=0;
done:
    close(fd);return rc;
}
static int wc_blob_current(int dir,const char *name,const struct wc_blob *b) {
    int fd=app_open_file(dir,name,O_RDONLY);
    if(fd<0) return !b->present&&errno==ENOENT?0:-1;
    int rc=-1;struct stat st,after;unsigned char block[1024];
    if(!b->present||fstat(fd,&st)||!ctl_same_stat(&st,&b->stat)) goto done;
    for(size_t i=0;i<b->size;) {
        size_t n=b->size-i;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(fd,(char *)block,n,(off_t)i)||memcmp(block,b->bytes+i,n)) goto done;
        i+=n;
    }
    if(fstat(fd,&after)||!ctl_same_stat(&st,&after)) goto done;
    rc=0;
done:
    close(fd);return rc;
}
static int wc_add(char names[WC_COUNT][65],size_t *count,const char *name,const char *target) {
    if(!app_name_safe(name)||!strcmp(name,target)) return 0;
    for(size_t i=0;i<*count;i++) if(!strcmp(names[i],name)) return 0;
    if(*count>=WC_COUNT-1) return -1; /* 32 logical scripts INCLUDING target */
    strcpy(names[(*count)++],name);return 0;
}
static int wc_names(struct web_writer_call *o,char names[WC_COUNT][65],size_t *count) {
    *count=0;
    /* Metadata order, then remaining persistent/temp names. Sorting each
     * remainder makes private audit ordinals independent of readdir order. */
    int n=appmeta_count();
    for(int i=0;i<n;i++) {
        char name[65];long epoch;
        if(appmeta_get(i,name,sizeof(name),&epoch)||wc_add(names,count,name,o->name)) return -1;
    }
    for(int d=1;d>=0;d--) {
        int fd=openat(o->dirs[d],".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        DIR *dir=fd<0?NULL:fdopendir(fd);if(!dir) { if(fd>=0) close(fd);return -1; }
        size_t first=*count;int rc=0;
        for(;;) {
            errno=0;struct dirent *de=readdir(dir);
            if(!de) { if(errno) rc=-1;break; }
            if(wc_add(names,count,de->d_name,o->name)) { rc=-1;break; }
        }
        closedir(dir);if(rc) return -1;
        for(size_t i=first+1;i<*count;i++) {
            char name[65];strcpy(name,names[i]);size_t j=i;
            while(j>first&&strcmp(names[j-1],name)>0) { strcpy(names[j],names[j-1]);j--; }
            strcpy(names[j],name);
        }
    }
    return 0;
}
static void web_catalog_release(struct web_declaration_catalog *c) {
    if(!c) return;
    for(size_t i=0;i<c->count;i++) {
        for(int j=0;j<2;j++) ctl_owner_release(c->entries[i].copies[j]);
        wc_blob_release(&c->entries[i].record);
    }
    wc_blob_release(&c->metadata);
    wc_blob_release(&c->target_record);
    volatile unsigned char *p=(volatile unsigned char *)c;
    for(size_t i=0;i<sizeof(*c);i++) p[i]=0;
    free(c);
}
static int web_catalog_current(const struct web_declaration_catalog *c) {
    if(!c||!web_active||c->owner!=web_active) return -1;
    struct web_writer_call *o=c->owner;
    if(c->own_metadata<0||wc_blob_current(o->dirs[2],".appmeta",&c->metadata)) return -1;
    char names[WC_COUNT][65];size_t count;
    if(wc_names(o,names,&count)||count!=c->count) return -1;
    int store=ctl_writer_store(o->scope);if(store<0) return -1;
    char target_file[80];snprintf(target_file,sizeof(target_file),"%s.json",o->name);
    if(wc_blob_current(store,target_file,&c->target_record)) return -1;
    for(size_t i=0;i<count;i++) {
        const struct wc_entry *e=&c->entries[i];
        /* Own appmeta_append may move only target ordering; peer order stays. */
        if(strcmp(e->name,names[i])) return -1;
        for(int j=0;j<2;j++) {
            int dir=o->dirs[j?0:1];
            if(e->copies[j]) {
                int fd=ctl_revision_open(dir,e->name,e->copies[j]);if(fd<0) return -1;close(fd);
            } else {
                struct stat st;
                if(!fstatat(dir,e->name,&st,AT_SYMLINK_NOFOLLOW)||errno!=ENOENT) return -1;
            }
        }
        char file[80];snprintf(file,sizeof(file),"%s.json",e->name);
        if(wc_blob_current(store,file,&e->record)) return -1;
    }
    return 0;
}
static void web_catalog_renamed(int dir,const char *name) {
    /* Only the ORIGINAL metadata writer can advance this observation. Its
     * pre-rename web_writer_current has just checked the old full snapshot. */
    struct stat a,b;
    if(web_active&&web_active->catalog&&!strcmp(name,".appmeta")&&
       !fstat(dir,&a)&&!fstat(web_active->dirs[2],&b)&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino) {
        struct web_declaration_catalog *c=web_active->catalog;
        struct wc_blob next={0};
        if(wc_blob_capture(dir,name,16382,&next)||!next.present||memchr(next.bytes,0,next.size)) {
            wc_blob_release(&next);c->own_metadata=-1;
        } else {
            wc_blob_release(&c->metadata);c->metadata=next;c->own_metadata=1;
        }
    }
}
static int wc_begin(void *scope,int operation) {
    struct web_writer_call *o=web_active;
    if(!o||o->scope!=scope||o->operation!=operation||o->catalog||o->catalog_acquiring) return -1;
    o->catalog_acquiring=1;
    struct web_declaration_catalog *c=NULL;
    if(web_writer_current()) goto bad;
    c=calloc(1,sizeof(*c));if(!c) goto bad;
#ifdef LX06_RECOGNITION_UPLOAD_FIXTURE
    /* New consumer includes the retained target BEFORE any peer capture.
     * Keep the legacy catalog entry's historical peer-only budget intact. */
    if(o->length>1024u*1024u||o->length>WC_BYTES) goto bad;
    c->used=o->length;
#endif
    c->owner=o;char names[WC_COUNT][65];int store=ctl_writer_store(scope);
    char target_file[80];snprintf(target_file,sizeof(target_file),"%s.json",o->name);
    if(store<0||wc_blob_capture(store,target_file,CFG_BYTES,&c->target_record)||
       wc_blob_capture(o->dirs[2],".appmeta",16382,&c->metadata)||
       (c->metadata.present&&memchr(c->metadata.bytes,0,c->metadata.size))||
       wc_names(o,names,&c->count)) goto bad;
    for(size_t i=0;i<c->count;i++) {
        struct wc_entry *e=&c->entries[i];strcpy(e->name,names[i]);
        for(int j=0;j<2;j++) {
            int dir=o->dirs[j?0:1];struct stat st;
            if(fstatat(dir,e->name,&st,AT_SYMLINK_NOFOLLOW)) { if(errno==ENOENT) continue;goto bad; }
            if(st.st_size<0||(uintmax_t)st.st_size>WC_BYTES-c->used) goto bad;
            e->copies[j]=ctl_capture(dir,e->name);
            if(!e->copies[j]||e->copies[j]->size>WC_BYTES-c->used) goto bad;
            c->used+=e->copies[j]->size;
        }
        /* A stale metadata row is an explicit audit failure, not a silently
         * omitted script with a purported complete catalog. */
        if(!e->copies[0]&&!e->copies[1]) goto bad;
        char file[80];snprintf(file,sizeof(file),"%s.json",e->name);
        if(wc_blob_capture(store,file,CFG_BYTES,&e->record)) goto bad;
    }
    if(web_writer_current()||web_catalog_current(c)) goto bad;
    o->catalog=c;o->catalog_acquiring=0;return 0;
bad:
    web_catalog_release(c);o->catalog_acquiring=0;return -1;
}
int web_catalog_begin(void *scope) { return wc_begin(scope,1); }
#ifdef LX06_DIRECTORY_DECLARATION_REVIEW_FIXTURE
/* Preparation only: exclude the removal target, retain its record as a
 * dependency, and visit surviving peers through the SAME original selector.
 * This is not the complete uninstall handler or permission to remove. */
static int web_catalog_begin_remaining(void *scope) { return wc_begin(scope,2); }
#endif
int web_catalog_visit(void *scope,web_catalog_session session,web_declaration_review review,
                      void *ctx,struct web_catalog_summary *out) {
    struct web_writer_call *o=web_active;
    struct web_declaration_catalog *c=o?o->catalog:NULL;
    if(!c||o->scope!=scope||c->visiting||!session||!review||!out) return -1;
    c->visiting=1;
    if(web_writer_current()) { c->visiting=0;return -1; }
    struct wc_state {
        struct cfg defaults,effective;struct ctl_map map;
        struct cfg_metadata metadata;struct cfg_bridge_app app;struct decl_table table;
        char record[CFG_BYTES+1];struct web_catalog_summary summary;
    } *s=calloc(1,sizeof(*s));if(!s) { c->visiting=0;return -1; }
    int rc=-1,store=ctl_writer_store(scope);
    for(size_t i=0;i<c->count;i++) {
        const struct wc_entry *e=&c->entries[i];
        const struct ctl_revision *r=e->copies[0]?e->copies[0]:e->copies[1];
        size_t extent=0;
        if(web_writer_current()||(r->size>=4&&!memcmp(r->bytes,"\177ELF",4))||
           cfg_parse_script(r->bytes,r->size,&s->defaults,&extent)||
           cfg_store_read(store,e->name,s->record)<0||ctl_stored_map(s->record,&s->map)||
           ctl_effective(&s->defaults,&s->map,&s->effective)||
           cfg_metadata_view(&s->effective,&s->metadata)) goto done;
        if(!s->effective.app_count) {
            if(decl_compile_channels(&s->effective,&s->table)||
               review(e->name,&s->defaults,&s->effective,&s->metadata,NULL,&s->table,ctx)||
               web_writer_current()) goto done;
            s->summary.channel_only++;
        }
        for(size_t a=0;a<s->effective.app_count;a++) {
            const char *app=cfg_bridge_app_name(&s->effective,a);
            enum cfg_session_kind kind=(enum cfg_session_kind)-1;
            if(!app||session(e->name,app,&kind,ctx)||web_writer_current()||
               cfg_bridge_app_view(&s->effective,app,kind,&s->app)||
               decl_compile(&s->effective,app,&s->table)||
               review(e->name,&s->defaults,&s->effective,&s->metadata,&s->app,&s->table,ctx)||
               web_writer_current()) goto done;
            s->summary.apps++;
        }
        s->summary.scripts++;
    }
    if(web_writer_current()) goto done;
    *out=s->summary;rc=0;
done:
    { volatile unsigned char *p=(volatile unsigned char *)s;
      for(size_t i=0;i<sizeof(*s);i++) p[i]=0; }
    free(s);c->visiting=0;return rc;
}
