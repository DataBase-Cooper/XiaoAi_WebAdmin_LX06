/* Synthetic fault provider and original-code roundtrip. Not a product API. */
static int rlbt_fault,rlbt_writes;
static ssize_t rlbt_write(int,const void *,size_t);
static int rlbt_close(int);
static int rlbt_rename(int,const char *,int,const char *);
#include "extension-cache-encoding.inc"
static ssize_t rlbt_write(int fd,const void *bytes,size_t n) {
    rlbt_writes++;
    if(rlbt_fault==1||(rlbt_fault==3&&rlbt_writes==3)) {errno=ENOSPC;return -1;}
    if(rlbt_fault==2&&rlbt_writes==1&&n>1) return rlb_capture(fd,bytes,n/2);
    if(rlbt_fault==6&&rlbt_writes==1) {errno=EINTR;return -1;}
    if(rlbt_fault==7&&rlbt_writes==1) return 0;
    return rlb_capture(fd,bytes,n);
}
static int rlbt_close(int fd) {
    int rc=rlb_close(fd);
    if(rlbt_fault==4&&rlb_active) {rlb_active->sink_failed=1;errno=EIO;return -1;}
    return rc;
}
static int rlbt_rename(int from,const char *name,int to,const char *dest) {
    if(rlbt_fault==5) {errno=EIO;return -1;}
    return rlb_rename(from,name,to,dest);
}
void rlbt_config(int fault) {assert(!rlb_active);rlbt_fault=fault;rlbt_writes=0;}
int rlbt_consume(const struct rec_extension_catalog_preview *v,
        rec_extension_cache_encoding_observer observe,void *ctx,
        struct rec_extension_cache_encoding_receipt *receipt) {
    return rec_extension_cache_encoding_consume(v,observe,ctx,receipt);
}
int rlbt_current(const struct rec_extension_cache_encoding *v) {return rlb_current(v);}
int rlbt_active(void) {return !!rlb_active;}
int rlbt_attempted(void) {return rla_active?rla_active->encoding_attempted:-1;}
int rlbt_size(void) {return sizeof(struct rlb_work);}
int rlbt_capacity(void) {return EXT_OPTIONS_CACHE_CAP;}
/* Independently use the real ORIGINAL writer and loader on a private test
 * directory. Encoder itself has no disk/file-FD operations. No caller supplies
 * a pathname; this helper owns exactly one test leaf and removes it on return. */
int rlbt_roundtrip(const struct rec_extension_cache_encoding *v) {
    if(rlb_current(v)||!rec_extension_handoff_active) return -1;
    const struct ext_schema *source=&rec_extension_handoff_active->retained;
    struct ext_schema *copy=calloc(1,sizeof(*copy));if(!copy) return -1;
    char path[]="/tmp/lx06-cache-encoding-XXXXXX";
    int dir=-1,fd=-1,rc=-1,created=0;char block[512];struct stat st;
    if(!mkdtemp(path)) goto done;
    created=1;
    dir=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(dir<0||ext_cache_commit(source,dir,v->catalog->options,v->catalog->values)) goto done;
    fd=openat(dir,"dynamic.json",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0||fstat(fd,&st)||st.st_size!=(off_t)v->length) goto done;
    for(size_t offset=0;offset<v->length;) {
        size_t n=v->length-offset;if(n>sizeof(block)) n=sizeof(block);
        if(ctl_pread_exact(fd,block,n,(off_t)offset)||memcmp(block,v->bytes+offset,n)) goto done;
        offset+=n;
    }
    memcpy(copy,source,sizeof(*copy));copy->doc.source=copy->json;
    memset(copy->options_json,0,sizeof(copy->options_json));
    memset(copy->current_json,0,sizeof(copy->current_json));
    memset(&copy->options_doc,0,sizeof(copy->options_doc));
    memset(copy->current,0,sizeof(copy->current));copy->current_mask=0;
    if(ext_cache_load(copy,dir)<0||strcmp(copy->options_json,v->catalog->options)||
       strcmp(copy->current_json,v->catalog->values)||rlb_current(v)) goto done;
    rc=0;
done:
    rec_owner_wipe(block,sizeof(block));rec_owner_wipe(copy,sizeof(*copy));free(copy);
    if(fd>=0&&close(fd)) rc=-1;
    if(dir>=0) {if(unlinkat(dir,"dynamic.json",0)&&errno!=ENOENT) rc=-1;if(close(dir)) rc=-1;}
    if(created&&rmdir(path)) rc=-1;
    return rc;
}
#ifdef RKZ_NATIVE
static int rlb_native_callback(const struct rec_extension_cache_encoding *v,void *ctx) {
    (void)ctx;
    assert(!v->current(v)&&v->length&&v->length<=EXT_OPTIONS_CACHE_CAP);
    assert(!rlbt_roundtrip(v)&&!rkp_audit()&&rkp_pending->captured);
    puts("cache_encoding_cycles=1 original_serializer=1 original_load_roundtrip=1 cache_published=0 inert_job=1");
    return 0;
}
void rlb_native_observe(const struct rec_extension_catalog_preview *v) {
    struct rec_extension_cache_encoding_receipt receipt={0};rlbt_config(0);
    assert(!rec_extension_cache_encoding_consume(v,rlb_native_callback,NULL,&receipt));
    assert(receipt.attempted&&receipt.encoded&&receipt.entered);
    assert(!receipt.observer_result&&!receipt.current_failed&&!rlb_active);
    printf("cache_encoding_rpc_used=%lld\n",(long long)rxb_value(2));
}
#endif
