#include "extension-objects.c"
#include "object_flow.h"
#include <assert.h>
void *__real_calloc(size_t,size_t);void __real_free(void *);
static unsigned fail_next,wipes;static void *watched;static size_t watched_bytes;
void *__wrap_calloc(size_t a,size_t b){if(fail_next){fail_next=0;return NULL;}return __real_calloc(a,b);}
void __wrap_free(void *p){if(p&&p==watched){for(size_t i=0;i<watched_bytes;i++)assert(((unsigned char *)p)[i]==0);watched=NULL;wipes++;}__real_free(p);}
static void watch(struct eo_view *v){assert(!watched);watched=v;watched_bytes=v->storage_bytes;}
static void parser_boundaries(void){
    char *raw=malloc(200000);assert(raw);
    const char edges[]="{\"a\":[-9223372036854775808,-32769,-32768,32767,32768,9223372036854775807,true,false,null]}";
    const char *expected[]={"-9223372036854775808","-32769","-32768","32767","32768","9223372036854775807","true","false","null"};
    struct eo_view *edge=eo_decode(edges,sizeof(edges)-1);assert(edge&&edge->number_capacity==4);
    int child=edge->nodes[eo_get(edge,0,"a")].child;
    for(unsigned item=0;item<sizeof(expected)/sizeof(expected[0]);item++){
        char literal[32];size_t length=0;
        assert(child>=0&&br_object_scalar(edge,child,literal,sizeof literal,&length)==1);
        assert(!strcmp(literal,expected[item])&&length==strlen(expected[item]));child=edge->nodes[child].next;
    }
    assert(child==-1);eo_view_dispose(edge);
    size_t used=0;char repeated_key[61];memset(repeated_key,'k',60);repeated_key[60]=0;
    for(unsigned rows=1057;rows<=1058;rows++){
        used=6;memcpy(raw,"{\"a\":[",6);
        for(unsigned row=0;row<rows;row++)used+=(size_t)sprintf(raw+used,"%s{\"%s\":\"%s\"}",row?",":"",repeated_key,row+1==rows?"x":"");
        memcpy(raw+used,"]}",2);used+=2;edge=eo_decode(raw,used);
        if(rows==1057){assert(edge&&edge->used==1121);eo_view_dispose(edge);}
        else assert(!edge); /* Sharing cannot admit >65537 logical decoded bytes. */
    }
    /* ABI7 side classes retain every signed boundary and original B scalar. */
    const int64_t classes[]={INT64_MIN,-INT64_C(140737488355329),-INT64_C(140737488355328),
        -INT64_C(2147483649),INT32_MIN,-INT64_C(8388609),-INT64_C(8388608),-32769,
        32768,8388607,8388608,INT32_MAX,INT64_C(2147483648),INT64_C(140737488355327),
        INT64_C(140737488355328),INT64_MAX};
    for(unsigned repeat=0;repeat<2;repeat++){
        size_t count=6;memcpy(raw,"{\"a\":[",6);
        for(unsigned i=0;i<sizeof(classes)/sizeof(classes[0]);i++)
            count+=(size_t)sprintf(raw+count,"%s%lld",i?",":"",(long long)classes[repeat?15-i:i]);
        memcpy(raw+count,"]}",2);count+=2;edge=eo_decode(raw,count);assert(edge&&edge->number_capacity==16);
        int c=edge->nodes[eo_get(edge,0,"a")].child;
        for(unsigned i=0;i<16;i++){
            int64_t wanted=classes[repeat?15-i:i];char actual[32],expected[32];size_t length=0;
            assert(eo_number(edge,c)==wanted&&br_object_scalar(edge,c,actual,sizeof actual,&length)==1);
            snprintf(expected,sizeof expected,"%lld",(long long)wanted);assert(!strcmp(actual,expected));c=edge->nodes[c].next;
        }assert(c==-1);eo_view_dispose(edge);
    }
    /* The longest class still admits every original node, with no 16-bit
     * byte-offset truncation and no reduced integer or parser capacity. */
    size_t largest=6;memcpy(raw,"{\"a\":[",6);
    for(unsigned i=0;i<8189;i++)largest+=(size_t)sprintf(raw+largest,"%s9223372036854775807",i?",":"");
    memcpy(raw+largest,"]}",2);largest+=2;edge=eo_decode(raw,largest);
    assert(edge&&edge->count==8192&&edge->number_capacity==8189);
    child=edge->nodes[eo_get(edge,0,"a")].child;
    for(unsigned i=0;i<8189;i++){assert(child>=0&&eo_number(edge,child)==INT64_MAX);child=edge->nodes[child].next;}
    assert(child==-1);eo_view_dispose(edge);
    const char high[]="{\"a\":9223372036854775808}",low[]="{\"a\":-9223372036854775809}";
    assert(!eo_decode(high,sizeof(high)-1)&&!eo_decode(low,sizeof(low)-1));
    used=6;memcpy(raw,"{\"a\":[",6);
    for(unsigned item=0;item<8189;item++)used+=(size_t)sprintf(raw+used,"%s%u",item?",":"",32768+item);
    memcpy(raw+used,"]}",2);used+=2;
    edge=eo_decode(raw,used);assert(edge&&edge->count==8192&&edge->number_capacity==8189);
    child=edge->nodes[eo_get(edge,0,"a")].child;
    for(unsigned item=0;item<8189;item++){assert(child>=0&&eo_number(edge,child)==32768+item);child=edge->nodes[child].next;}
    assert(child==-1);eo_view_dispose(edge);
    memcpy(raw,"{\"a\":[",6);for(unsigned i=0;i<8189;i++){raw[6+2*i]='0';raw[7+2*i]=',';}raw[16383]=']';raw[16384]='}';
    struct eo_view *v=eo_decode(raw,16385);assert(v&&v->count==8192);eo_view_dispose(v);
    raw[16383]=',';raw[16384]='0';raw[16385]=']';raw[16386]='}';assert(!eo_decode(raw,16387));
    memcpy(raw,"{\"a\":\"",6);memset(raw+6,'x',65534);raw[65540]='"';raw[65541]='}';
    v=eo_decode(raw,65542);assert(v&&v->used==65537);eo_view_dispose(v);
    raw[65540]='x';raw[65541]='"';raw[65542]='}';assert(!eo_decode(raw,65543));
    xz_json_doc *original=calloc(1,sizeof(*original));assert(original);
    for(unsigned depth=62;depth<=66;depth++){
        memcpy(raw,"{\"a\":",5);memset(raw+5,'[',depth);raw[5+depth]='0';memset(raw+depth+6,']',depth);raw[depth*2+6]='}';
        int old=xz_json_parse(original,raw,depth*2+7)==0;
        v=eo_decode(raw,depth*2+7);assert((v!=NULL)==old);eo_view_dispose(v);
    }
    free(original);free(raw);
    fprintf(stderr,"{\"parser_boundaries\":\"PASS\",\"nodes\":8192,\"decoded_string_bytes\":65537,\"depth_matches_original\":true}\n");
}
static int nfc(void *p,const char *s){(void)p;return s&&s[0]=='f';}
int main(int argc,char **argv){
    assert(argc==2);parser_boundaries();
    FILE *f=fopen(argv[1],"rb");assert(f);assert(fseek(f,0,SEEK_END)==0);long size=ftell(f);assert(size>0&&size<=32768);rewind(f);
    char *raw=calloc((size_t)size+1,1);assert(raw&&fread(raw,1,(size_t)size,f)==(size_t)size);assert(fclose(f)==0);
    struct eo_owner *o=eo_new();assert(o);
    struct eo_origin origin={0};memset(origin.script,'a',64);memset(origin.flow,'b',64);memset(origin.settings,'c',64);origin.revision=1;
    fail_next=1;assert(eo_load(o,raw,(size_t)size,1,&origin,nfc,NULL)==-1&&!o->view);
    assert(eo_load(o,raw,(size_t)size,1,&origin,nfc,NULL)==0);
    fprintf(stderr,"{\"carrier_bytes\":%ld,\"nodes\":%u,\"strings\":%u,\"arena_bytes\":%zu}\n",size,o->view->count,o->view->used,o->view->storage_bytes);
    origin.revision=2;struct eo_view *old=o->view;fail_next=1;
    assert(eo_load(o,raw,(size_t)size,1,&origin,nfc,NULL)==-1&&o->view==old&&o->origin.revision==1);
    watch(old);assert(eo_load(o,raw,(size_t)size,1,&origin,nfc,NULL)==0);
    br_object_flow *copy=calloc(1,sizeof(*copy));assert(copy);
    for(unsigned i=0;i<16;i++){
        char name[16];snprintf(name,sizeof(name),"f%u",i);
        assert(br_object_flow_copy(copy,o,&origin,name)==1&&copy->definition.count==16);
    }
    free(copy);watch(o->view);eo_free(o);free(raw);assert(!watched&&wipes==2);
    puts("{\"dense_16_flows_by_16_steps\":true,\"typed_b_all_flows\":true,\"runtime_authorized\":false}");return 0;
}
