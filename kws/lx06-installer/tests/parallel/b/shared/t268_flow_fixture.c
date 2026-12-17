/* LX06_TEST_FIXTURE_ONLY: actual A parser -> B definition -> original flow. */
#include "flow_fixture.c"
#include "../../../../runtime/dialogue-core/bridge/object_flow.h"
typedef struct { fixture f;br_object_flow object;struct eo_owner *owner;struct eo_origin source; } object_fixture;
size_t consumer_size(void){return sizeof(object_fixture);}
int consumer_init(object_fixture *c){
    memset(c,0,sizeof(*c));fixture_init(&c->f);c->owner=eo_new();
    memset(c->source.script,'a',64);memset(c->source.flow,'b',64);memset(c->source.settings,'c',64);
    return c->owner?1:-1;
}
static int nfc(void *p,const char *s){(void)p;(void)s;return 1;}
int consumer_load(object_fixture *c,const char *data,size_t n,uint64_t revision){
    struct eo_origin next=c->source;next.revision=revision;
    int rc=eo_load(c->owner,data,n,1,&next,nfc,NULL);if(!rc)c->source=next;return rc;
}
int consumer_copy(object_fixture *c,const char *name,int wrong_origin){
    struct eo_origin expected=c->source;if(wrong_origin)expected.settings[0]='d';
    return br_object_flow_copy(&c->object,c->owner,&expected,name);
}
int consumer_begin(object_fixture *c){
    return br_flow_begin(&c->f.flow,1,100,&c->object.definition,NULL,0,"fixture","local","word",&c->f.scratch);
}
int consumer_revoke(object_fixture *c){return eo_revoke(c->owner);}
void consumer_close(object_fixture *c){eo_free(c->owner);}
int consumer_zero(object_fixture *c){
    const unsigned char *p=(void *)&c->object;
    for(size_t i=0;i<sizeof(c->object);i++)if(p[i])return 0;
    return 1;
}
#ifdef OBJECT_NATIVE_MAIN
#include <assert.h>
int main(int argc,char **argv){
    assert(argc==2);FILE *file=fopen(argv[1],"rb");assert(file);
    char raw[32769];size_t n=fread(raw,1,sizeof(raw),file);assert(!ferror(file)&&!fclose(file));
    for(unsigned i=0;i<20;i++){
        object_fixture *c=calloc(1,sizeof(*c));assert(c&&consumer_init(c)==1);
        assert(!consumer_load(c,raw,n,1));assert(consumer_copy(c,"sample",0)==1);
        assert(!consumer_revoke(c));assert(consumer_begin(c)==1);
        assert(fixture_poll(&c->f,1,101,1)==BR_FLOW_CANCELLED);
        assert(fixture_clear(&c->f)==1);consumer_close(c);free(c);
    }
    puts("actual A-to-B flow lifecycle: pass");return 0;
}
#endif
