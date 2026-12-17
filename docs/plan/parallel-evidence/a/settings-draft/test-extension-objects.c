/* Native minimum B-shaped consumer: only typed nodes, never JSON settings.
 * No business dispatch, fabricated caps, clock, Ledger or closure authority. */
#include "app-extension-objects.h"
#include <assert.h>
static int flow_consumer(void *ctx,const struct eo_view *v,const struct eo_origin *source) {
    struct eo_owner *owner=ctx;
    assert(v&&source&&source->revision);
    if(owner) {
        assert(eo_revoke(owner)==-1);
        assert(eo_consume(owner,source,flow_consumer,NULL)==-1);
    }
    if(!eo_count(v,v->flows,EO_ARRAY,1,16))return -1;
    int count=0;
    for(int f=v->nodes[v->flows].child;f>=0;f=v->nodes[f].next) {
        assert(eo_str(v,eo_get(v,f,"name")));
        int steps=eo_get(v,f,"steps");assert(eo_count(v,steps,EO_ARRAY,1,16));
        for(int s=v->nodes[steps].child;s>=0;s=v->nodes[s].next) {
            assert(eo_str(v,eo_get(v,s,"action")));count++;
        }
    }
    return count;
}
int eo_test_flow_consume(struct eo_owner *o,const struct eo_origin *expected) {
    return eo_consume(o,expected,flow_consumer,o);
}
static int schedule_consumer(void *ctx,const struct eo_view *v,const struct eo_origin *source) {
    (void)ctx;assert(source->revision);struct eo_task task;
    int count=0;
    while(!eo_task_at(v,(unsigned)count,&task)) {
        assert(task.calendar>=1&&task.calendar<=4);
        assert(task.first_minute<=task.last_minute&&task.last_minute<1440);
        assert(task.enabled<=1&&task.audible<=1);
        int action=eo_get(v,task.run_node,"action"),flow=eo_get(v,task.run_node,"flow");
        assert((action>=0)!=(flow>=0));count++;
    }
    return count;
}
int eo_test_schedule_consume(struct eo_owner *o,const struct eo_origin *source,const struct eo_clock *clock) {
    return eo_schedule_consume(o,source,clock,schedule_consumer,NULL);
}
#ifdef EO_NATIVE_RUNNER
static int ascii_nfc(void *ctx,const char *s) {
    (void)ctx;size_t n=strlen(s);if(!n||n>32)return 0;
    for(;*s;s++)if((unsigned char)*s>=128)return 0;
    return 1;
}
static int synthetic_closure(void *ctx,const struct eo_view *v,const struct eo_origin *source) {
    (void)ctx;(void)v;(void)source;return 1;
}
/* This test provider approves the name deliberately: C1 rejection belongs to
 * the native name validator and must not depend on an ASCII-only NFC fixture. */
static int synthetic_nfc(void *ctx,const char *s) {
    (void)ctx;(void)s;return 1;
}
int main(int argc,char **argv) {
    assert(argc==2||argc==3);int mode=argc==3?2:1;
    FILE *f=fopen(argv[1],"rb");assert(f);
    char *raw=calloc(1,65538);assert(raw);size_t n=fread(raw,1,65537,f);assert(!ferror(f));assert(!fclose(f));
    struct eo_origin source={0};memset(source.script,'a',64);memset(source.flow,'b',64);memset(source.settings,'c',64);
    for(unsigned i=1;i<=20;i++) {
        struct eo_owner *o=eo_new();assert(o);source.revision=i;
        assert(!eo_load(o,raw,n,mode,&source,ascii_nfc,NULL));
        const char *unknown_keys[2][2]={
            {"{\"version\":1,\"flows\":[],\"\":null}",
             "{\"version\":1,\"flows\":[{\"name\":\"sample\",\"steps\":[{\"id\":\"s\",\"action\":\"sample.play\",\"\":{}}]}]}"},
            {"{\"version\":1,\"items\":[],\"\":null}",
             "{\"version\":1,\"items\":[{\"id\":\"sample\",\"calendar\":{\"kind\":\"daily\"},\"time\":{\"kind\":\"fixed\",\"at\":\"09:30\"},\"run\":{\"action\":\"sample.status\",\"\":{}}}]}"}
        };
        for(unsigned k=0;k<2;k++) {
            struct eo_origin replacement=source;replacement.revision++;
            const char *bad=unknown_keys[mode-1][k];
            assert(eo_load(o,bad,strlen(bad),mode,&replacement,ascii_nfc,NULL)==-1);
            if(mode==1)assert(eo_test_flow_consume(o,&source)==256);
            else {
                struct eo_clock clock={1,1,1794660000000LL,500};
                assert(eo_test_schedule_consume(o,&source,&clock)==32);
            }
        }
        for(unsigned cp=0x80;cp<=0x9f;cp++) {
            char bad[256];struct eo_origin replacement=source;replacement.revision++;
            int z=snprintf(bad,sizeof(bad),mode==1?
                "{\"version\":1,\"flows\":[{\"name\":\"sample%c%c\",\"steps\":[{\"id\":\"s\",\"action\":\"sample.play\"}]}]}":
                "{\"version\":1,\"items\":[{\"id\":\"sample\",\"calendar\":{\"kind\":\"daily\"},\"time\":{\"kind\":\"fixed\",\"at\":\"09:30\"},\"run\":{\"flow\":\"sample%c%c\"}}]}",
                0xc2,(int)cp);
            assert(z>0&&(size_t)z<sizeof(bad));
            assert(eo_load(o,bad,(size_t)z,mode,&replacement,synthetic_nfc,NULL)==-1);
        }
        if(mode==1)assert(eo_test_flow_consume(o,&source)==256);
        else {
            struct eo_clock clock={1,1,1794660000000LL,500};
            assert(eo_test_schedule_consume(o,&source,&clock)==32);
            clock.trusted=0;assert(eo_test_schedule_consume(o,&source,&clock)==-1);
            assert(!eo_hold(o,&source));assert(eo_revoke(o)==-1);
            assert(eo_load(o,raw,n,mode,&source,ascii_nfc,NULL)==-1);
            assert(!eo_release(o,&source,synthetic_closure,NULL));
        }
        assert(eo_load(o,"{}",2,1,&source,ascii_nfc,NULL)==-1);
        if(mode==1)assert(eo_test_flow_consume(o,&source)==256);
        assert(!eo_revoke(o));assert(eo_test_flow_consume(o,&source)==-1);
        assert(eo_load(o,raw,n,1,&source,ascii_nfc,NULL)==-1);eo_free(o);
    }
    free(raw);puts(mode==1?"20 typed 16x16 borrow/revoke lifecycles; no execution":
        "20 schedule 32-task clock/retain/revoke lifecycles; synthetic closure only");return 0;
}
#endif
