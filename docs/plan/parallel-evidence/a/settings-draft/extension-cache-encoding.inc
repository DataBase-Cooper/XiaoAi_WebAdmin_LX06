/* HOST ONLY. Encode a complete candidate with ORIGINAL ext_cache_commit.
 * Its file operations are private bounded memory sinks, never OS operations.
 * No terminal proof, publication, persistent receipt or lifetime extension. */
#ifndef LX06_EXTENSION_CACHE_ENCODING_FIXTURE
#error "cache encoding is fixture-only"
#endif
struct rec_extension_cache_encoding {
    const struct rec_extension_catalog_preview *catalog;
    const char *bytes;
    size_t length;
    int (*current)(const struct rec_extension_cache_encoding *);
};
struct rec_extension_cache_encoding_receipt {
    int attempted,encoded,entered,observer_result,current_failed;
};
typedef int (*rec_extension_cache_encoding_observer)(const struct rec_extension_cache_encoding *,void *);
struct rlb_work {
    struct rec_extension_cache_encoding view;
    struct rec_extension_cache_encoding_receipt receipt;
    struct rla_work *catalog;
    char bytes[EXT_OPTIONS_CACHE_CAP+1],canonical[EXT_OPTIONS_CACHE_CAP+1];
    size_t length;
    int phase,checking,failed,sink_failed;
};
static struct rlb_work *rlb_active;
static int rlb_current(const struct rec_extension_cache_encoding *);
/* Strict dry-run syscall sinks. Sentinel descriptors are never passed to libc.
 * Source drift is rejected before extraction, not accommodated by these sinks. */
enum {RLB_DIR=701,RLB_FD=702};
static int rlb_unlink(int dir,const char *name,int flags) {
    struct rlb_work *w=rlb_active;
    if(!w||dir!=RLB_DIR||strcmp(name,"dynamic.new")||flags) return -1;
    if(!w->phase) {w->phase=1;return 0;}
    /* Original writer's failure cleanup discards only the memory candidate. */
    if(w->phase>=2&&w->phase<=3) return 0;
    w->sink_failed=1;return -1;
}
static int rlb_open(int dir,const char *name,int flags,...) {
    struct rlb_work *w=rlb_active;
    if(!w||w->phase!=1||dir!=RLB_DIR||strcmp(name,"dynamic.new")||
       flags!=(O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC)) {
        if(w) w->sink_failed=1;
        return -1;
    }
    w->phase=2;return RLB_FD;
}
static ssize_t rlb_capture(int fd,const void *bytes,size_t n) {
    struct rlb_work *w=rlb_active;
    if(!w||w->phase!=2||fd!=RLB_FD||n>EXT_OPTIONS_CACHE_CAP-w->length) {
        if(w) w->sink_failed=1;
        errno=E2BIG;return -1;
    }
    memcpy(w->bytes+w->length,bytes,n);w->length+=n;w->bytes[w->length]=0;
    return (ssize_t)n;
}
static int rlb_close(int fd) {
    struct rlb_work *w=rlb_active;
    if(!w||w->phase!=2||fd!=RLB_FD) {if(w) w->sink_failed=1;return -1;}
    w->phase=3;return 0;
}
static int rlb_rename(int from,const char *name,int to,const char *dest) {
    struct rlb_work *w=rlb_active;
    if(!w||w->phase!=3||from!=RLB_DIR||to!=from||strcmp(name,"dynamic.new")||
       strcmp(dest,"dynamic.json")) {if(w) w->sink_failed=1;return -1;}
    w->phase=4;return 0;
}
#include "cache-encoding-original.generated.h"
static void rlb_fail(struct rlb_work *w) {
    w->failed=1;w->receipt.current_failed=1;rla_fail(w->catalog);errno=ECANCELED;
}
static int rlb_view(struct rlb_work *w) {
    return w->view.catalog!=&w->catalog->view||w->view.bytes!=w->bytes||
        w->view.length!=w->length||w->view.current!=rlb_current||
        memcmp(w->bytes,w->canonical,sizeof(w->bytes));
}
static int rlb_current(const struct rec_extension_cache_encoding *view) {
    struct rlb_work *w=rlb_active;
    if(!w||view!=&w->view||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=rlb_view(w)||w->phase!=4||w->sink_failed||w->catalog!=rla_active||
        rla_current(&w->catalog->view)||rlb_view(w);
    w->checking=0;if(bad) rlb_fail(w);return bad?-1:0;
}
static int rec_extension_cache_encoding_consume(const struct rec_extension_catalog_preview *catalog,
        rec_extension_cache_encoding_observer observe,void *ctx,
        struct rec_extension_cache_encoding_receipt *receipt) {
    struct rla_work *a=rla_active;
    if(rlb_active||!a||catalog!=&a->view||a->checking||a->failed||
       a->encoding_attempted||!observe||!receipt) return -1;
    struct rlb_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    a->encoding_attempted=1;w->catalog=a;w->receipt.attempted=1;
    w->receipt.observer_result=-1;w->checking=1;rlb_active=w;int rc=-1;
    if(rla_current(catalog)||!rec_extension_handoff_active) goto done;
    const struct ext_schema *source=&rec_extension_handoff_active->retained;
    /* Empty/no-dynamic originals do not emit a file; never invent a fetched
     * catalogue or treat the original writer's no-op as encoded success. */
    if(!ext_has_dynamic(source)||(!catalog->options_length&&!catalog->values_length)||
       rlb_original_commit(source,RLB_DIR,catalog->options,catalog->values)||
       w->sink_failed||w->phase!=4||!w->length||rla_current(catalog)) goto done;
    w->receipt.encoded=1;memcpy(w->canonical,w->bytes,sizeof(w->bytes));
    w->view=(struct rec_extension_cache_encoding){catalog,w->bytes,w->length,rlb_current};
    w->checking=0;
    if(rlb_current(&w->view)) goto done;
    w->receipt.entered=1;w->receipt.observer_result=observe(&w->view,ctx);
    int current=rlb_current(&w->view);rc=w->receipt.observer_result||current?-1:0;
done:
    if(rc) rlb_fail(w);
    *receipt=w->receipt;rlb_active=NULL;rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
