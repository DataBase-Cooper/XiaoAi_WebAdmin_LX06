/* Read-only host composition after generated-settings.inc. The same original
 * public projection is emitted twice, without reparsing the declaration or
 * serializing private records/defaults to disk. No production HTTP ABI. */
#ifndef LX06_GENERATED_SETTINGS_VIEW_FIXTURE
#error "generated settings view is fixture-only"
#endif
/* Payload ceiling for this host slice, NOT a new approved product limit.
 * Terminator is additional. Whole settings records remain <=8192 bytes. */
#define GSV_BYTES (512u*1024u)
struct gsv_buf { char *data;size_t used,capacity;int error; };
static int gsv_bytes(struct gsv_buf *b,const char *s,size_t n) {
    if(b->error) return -1;
    if(b->used>b->capacity||n>b->capacity-b->used) {
        b->error=CFG_CAPACITY;return -1;
    }
    if(b->data) {
        memcpy(b->data+b->used,s,n);
        b->data[b->used+n]=0;
    }
    b->used+=n;return 0;
}
#include "generated-settings-view.generated.h"
struct gsv_snapshot {
    struct gs_object *object;
    struct ctl_map overrides;
};
struct gsv_json { char *data;size_t bytes; };
static void gsv_json_close(struct gsv_json *j) {
    if(!j) return;
    if(j->data) {rki_wipe(j->data,j->bytes+1);free(j->data);}
    memset(j,0,sizeof(*j));
}
static void gsv_close(struct gsv_snapshot *s) {
    if(!s) return;
    gs_close(s->object);rki_wipe(s,sizeof(*s));free(s);
}
/* Inputs are borrowed and immutable for this synchronous call. Original
 * resolver/ready stubs retain their original trust/ownership requirements.
 * Returned snapshot owns its cfg/table/overlay; neither fd nor input arrays
 * nor record strings are borrowed after return. No current-path guarantee. */
static int gsv_open(int fd,const char *record,size_t bytes,const char *field,
        const struct gs_expected *expected,rec_resolve_prompt resolve,
        rec_model_ready ready,void *ctx,struct gsv_snapshot **out) {
    if(!out) return CFG_INVALID;
    struct gsv_snapshot *s=calloc(1,sizeof(*s));
    if(!s) return CFG_CAPACITY;
    int rc=gs_open(fd,record,bytes,field,expected,resolve,ready,ctx,&s->object);
    if(!rc&&ctl_stored_map(record,&s->overrides)) rc=CFG_INVALID;
    if(!rc) {*out=s;s=NULL;}
    gsv_close(s);return rc;
}
/* out must be empty. Publish once, after exact byte measurement and complete
 * emission; on every error leave *out untouched. No callbacks between passes.
 * The caller retains the immutable snapshot until this call returns. No IO,
 * model invocation, matcher invocation, running capability or secret output. */
static int gsv_render(const struct gsv_snapshot *s,size_t budget,struct gsv_json *out) {
    if(!s||!s->object||!s->object->effective||!out||out->data||out->bytes||budget>GSV_BYTES)
        return CFG_INVALID;
    const struct cfg *c=&s->object->effective->cfg;
    struct gsv_buf count={.capacity=budget};
    if(gsv_public(c,&s->overrides,&count)) return count.error?count.error:CFG_INVALID;
    char *data=malloc(count.used+1);
    if(!data) return CFG_CAPACITY;
    struct gsv_buf write={.data=data,.capacity=count.used};
    int rc=gsv_public(c,&s->overrides,&write);
    if(rc||write.used!=count.used) {
        rki_wipe(data,count.used+1);free(data);return write.error?write.error:CFG_INVALID;
    }
    *out=(struct gsv_json){data,count.used};return CFG_OK;
}
