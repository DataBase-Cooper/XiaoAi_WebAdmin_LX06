/* Actual original helper, tokenizer, matcher, record and preparation consumer.
 * Only the unavailable external invocation/caps authority is deterministic. */
#ifndef T283_WITH_ROUTER
#include "test-recognition-record.c"
#else
static void rec_test_reset(int at){(void)at;}
static int rec_test_calls(void){return -1;}
#endif
#include "parameter-preparation.inc"
#include "recognition-model.inc"
#include <assert.h>
#include <sys/stat.h>
static struct rm_chain *tm;
static struct cfg *tc;
static struct decl_table *tt;
static struct pp_request tp;
static char tm_exported_value[257];
static struct rec_settings ts;
static struct rec_result tr;
static uint64_t tm_now;
static int tm_calls,tm_cancels,tm_nested,tm_exports,tm_valid=1,tm_fd=-1,tm_mode;
static int tm_inline_cancel;
static struct stat tm_snapshot;
static char tm_path[4096];
struct tm_answer {char raw[RM_BYTES+1];unsigned delay;int rc,action;};
static struct tm_answer tm_answers[48];
static char tm_requests[48][RM_BYTES+1],tm_prompts[48][1025],tm_ids[48][65];
static unsigned tm_timeouts[48];
static const char *tm_header="# LX06-PHONE-APPS: demo\n# 小爱通道唤醒词: 固定,播放{query}\n"
    "# LX06-LOCAL-CHANNEL: 固定|播放{query}\n# LX06-DEMO-CTL: 固定 => perform\n"
    "# LX06-DEMO-CTL: 播放{query} => perform value={query}\n";
static uint64_t tm_clock(void *ctx){(void)ctx;return tm_now;}
static int tm_current(void *ctx,uint64_t epoch,uint64_t revision) {
    (void)ctx;struct stat st;
    return !tm_valid||epoch!=4||revision!=9||stat(tm_path,&st)||
        st.st_ino!=tm_snapshot.st_ino||st.st_dev!=tm_snapshot.st_dev||st.st_size!=tm_snapshot.st_size||
        st.st_mtim.tv_sec!=tm_snapshot.st_mtim.tv_sec||st.st_mtim.tv_nsec!=tm_snapshot.st_mtim.tv_nsec;
}
static int tm_available(void *ctx,const struct rm_connection *c) {
    (void)ctx;return c->type!=RM_LOCAL||(!tm_mode&&!strcmp(c->script,"example-model.sh"));
}
static void tm_cancel_call(void *ctx,const char *id){(void)ctx;assert(id&&*id);tm_cancels++;}
static int tm_invoke(void *ctx,const struct rm_connection *c,const char *request,const char *prompt,
                     unsigned timeout,uint64_t deadline,char response[RM_BYTES+1],size_t *size) {
    (void)ctx;assert(tm_calls<48&&deadline==tm_now+timeout&&timeout);
    int i=tm_calls++;struct tm_answer *a=&tm_answers[i];
    strcpy(tm_requests[i],request);strcpy(tm_prompts[i],prompt);strcpy(tm_ids[i],c->id);tm_timeouts[i]=timeout;
    xz_json_doc d;char id[96];assert(rm_json(&d,request)&&ext_text(&d,0,"request_id",id,sizeof(id),1));
    if(a->action==1)rm_cancel(tm);
    if(a->action==2)tm_valid=0;
    if(a->action==3)assert(write(tm_fd,"changed",7)==7);
    if(a->action==4) {struct rec_result nested;tm_nested=rec_match(tt,&ts,rm_ready,tm,DECL_CTL,"demo.sh","模型 示例",&nested);}
    if(a->action==6)tm_now=1; /* a regressing monotonic source fails closed */
#ifdef T283_WITH_ROUTER
    if(a->action==5)es_write(APPPERSIST "/demo.sh","# changed during invocation\n",O_APPEND);
    if(a->action==7) {rec_router_cancel(rr);tm_inline_cancel=tm_cancels;}
#endif
    const char *tag=strstr(a->raw,"@ID@");size_t n=strlen(a->raw);
    if(tag) {
        size_t before=(size_t)(tag-a->raw);n=n-4+strlen(id);assert(n<=RM_BYTES);
        memcpy(response,a->raw,before);strcpy(response+before,id);strcpy(response+before+strlen(id),tag+4);
    } else memcpy(response,a->raw,n+1);
    *size=n;tm_now+=a->delay;return a->rc;
}
static int tm_pp_current(void *ctx,const struct wt1_dispatch *d,int branch) {
    (void)ctx;(void)branch;
#ifdef T283_WITH_ROUTER
    if(!rr||rec_router_check(rr))return -1;
#endif
    return d->epoch!=4||tm_current(NULL,4,9);
}
static int tm_pp_validate(void *ctx,const struct pp_plan *p,const struct pp_values *v,int complete) {
    (void)ctx;(void)complete;
    if(!tm_valid||tm_mode==9||strcmp(p->app,"demo")||strcmp(p->op,"perform"))return -1;
    for(size_t i=0;i<v->count;i++)if(strcmp(v->params[i].key,"value")||!strcmp(v->params[i].value,"INVALID"))return -1;
    return 0;
}
void tm_close(void) {
    if(tm){rm_cancel(tm);memset(tm,0,sizeof(*tm));free(tm);tm=NULL;}
    free(tc);free(tt);tc=NULL;tt=NULL;pp_dispose(&tp);
    if(tm_fd>=0)close(tm_fd);
    tm_fd=-1;
}
int tm_init(const char *config,const char *declaration,int mask,const char *path,int count,int defaults) {
    tm_exported_value[0]=0;
    tm_close();tm_calls=tm_cancels=tm_exports=tm_mode=tm_inline_cancel=0;tm_nested=123;tm_now=100;tm_valid=1;
    memset(tm_answers,0,sizeof(tm_answers));memset(tm_requests,0,sizeof(tm_requests));
    tm=calloc(1,sizeof(*tm));tc=calloc(1,sizeof(*tc));tt=calloc(1,sizeof(*tt));assert(tm&&tc&&tt);
    assert(strlen(path)<sizeof(tm_path));strcpy(tm_path,path);
    tm_fd=open(path,O_RDWR|O_APPEND);assert(tm_fd>=0&&!fstat(tm_fd,&tm_snapshot));
    struct rm_binding b[2]={0};assert(count==1||count==2);
    for(int i=0;i<count;i++) {
        b[i].intent=i?"demo.other":"demo.perform";b[i].scopes=(1u<<DECL_CTL)|(1u<<DECL_LOCAL)|(1u<<DECL_OFFICIAL);
        struct pp_plan *p=&b[i].plan;strcpy(p->script,"demo.sh");strcpy(p->app,"demo");strcpy(p->op,"perform");
        p->index=1;p->line=1;p->branch=0;p->fields=p->args=1;
        strcpy(p->field[0].name,"query");p->field[0].completion=p->field[0].required=1;
        if(defaults){p->field[0].has_default=1;strcpy(p->field[0].default_value,"PRIVATE_LOCAL_DEFAULT");}
        strcpy(p->arg[0].key,"value");p->arg[0].required=1;p->arg[0].field=0;
        b[i].prompt_override="intent override";
    }
    struct rm_io io={tm_clock,tm_current,tm_available,tm_invoke,tm_cancel_call,NULL,NULL,NULL};
    int rc=rm_load(tm,config,declaration,b,count,&io,4,9);if(rc)return rc;
    assert(!cfg_parse(tm_header,strlen(tm_header),tc)&&!decl_compile(tc,"demo",tt));
    rec_defaults(&ts);ts.channels_present=1;ts.fixed_enabled=!!(mask&1);ts.regex_enabled=!!(mask&2);ts.model_enabled=!!(mask&4);
    tm->text_id=1;return 0;
}
void tm_answer(int i,const char *raw,unsigned delay,int rc,int action) {
    assert(i>=0&&i<48&&strlen(raw)<=RM_BYTES);strcpy(tm_answers[i].raw,raw);
    tm_answers[i].delay=delay;tm_answers[i].rc=rc;tm_answers[i].action=action;
}
int tm_final(const char *text,int scope,int channel) {
    memset(&tr,0,sizeof(tr));rec_test_reset(0);
    if(channel){ts.local.mode=REC_MODEL;ts.local.connection_id=tm->connections[0].id;ts.local.prompt="channel override";}
    return rec_match(tt,&ts,rm_ready,tm,scope,"demo.sh",text,&tr);
}
int tm_prepare(const char *text) {return rm_prepare(tm,&tp,text,"local",3,tm_pp_current,tm_pp_validate,NULL);}
int tm_export(void) {
    struct pp_values out;struct wt1_dispatch d=tp.hit;d.consumed=1;
    int rc=pp_export(&tp,&d,&out);if(!rc)tm_exports++;
    if(!rc&&out.count==1)strcpy(tm_exported_value,out.params[0].value);
    return rc;
}
int tm_reply(const char *text) {
    /* This fixture represents the original once-only reply owner. The original
     * WINDOW/prompt lifecycle is covered separately by parameter_reply tests. */
    tp.reply_started=1;tm->text_id++;
    return rm_reply(tm,&tp,DECL_CTL,text,NULL,1);
}
int tm_stat(int key) {
    int state=tp.state;
#ifdef T283_WITH_ROUTER
    if(rr&&rr->model.observed)state=rr->model.preparation.state;
#endif
    int values[]={tm_calls,tm_cancels,tm_nested,tm_exports,tr.status,state,
        tm?tm->result.intent:-1,rec_test_calls(),tm?tm->canceled:0,tm_inline_cancel};
    return key>=0&&key<10?values[key]:-999;
}
const char *tm_request(int i){return tm_requests[i];}
const char *tm_prompt(int i){return tm_prompts[i];}
const char *tm_connection(int i){return tm_ids[i];}
const char *tm_value(void){return tp.field_values[0];}
const char *tm_export_value(void){return tm_exported_value;}
const char *tm_discarded(void){return tm->result.discarded;}
unsigned tm_timeout(int i){return tm_timeouts[i];}
void tm_option(int mode){tm_mode=mode;}
void tm_tamper_reply(void){strcpy(tp.plan.op,"changed");}
int tm_repeat(void){return rm_recognize(tm,DECL_CTL,"demo.sh","模型 示例",NULL);}
int tm_new_final_without_reply(void){tm->text_id++;return tm_repeat();}
size_t tm_bytes(void){return sizeof(struct rm_chain);}
#ifdef T283_WITH_ROUTER
static int tm_route_typed_sink(void *,const struct wt1_dispatch *,const struct pp_values *);
static int tm_route_capture(void *scope,void *ctx) {
    struct rr_request *q=ctx;struct rec_route_input input={"demo.sh",tm};
    rr=rec_router_open(scope,q->fd,q->path,&input,1,3,4,es_review,NULL,
        rr_gate,rr_script_current,NULL,rw_resolve_prompt,rm_ready,"fixture_rec");
    return !rr?-1:rec_router_bind_model(rr,tm_pp_current,tm_pp_validate,tm_route_typed_sink,NULL);
}
int tm_route_start(const char *path) {
    if(rr)return -1;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;if(fd<0)return -1;
    struct rr_request q={fd,path,NULL,1};
    int rc=ctl_writer_run(tm_route_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
static int tm_route_prepare(void *ctx,const struct wt1_dispatch *d,int branch) {
    (void)ctx;(void)branch;
    if(rr&&rr->model.observed)return rr->model.preparation.state==PP_READY?0:-1;
    if(rm_prepare(tm,&tp,d->text,d->source,d->owner,tm_pp_current,tm_pp_validate,NULL))return -1;
    return tp.state==PP_READY?0:-1;
}
static int tm_route_typed_sink(void *ctx,const struct wt1_dispatch *d,const struct pp_values *out) {
    (void)ctx;assert(d->consumed);
    assert(!strcmp(out->app,"demo")&&!strcmp(out->op,"perform")&&out->count==1);
    assert(!strcmp(out->params[0].key,"value"));
    strcpy(tm_exported_value,out->params[0].value);tm_exports++;return 0;
}
static int tm_route_sink(void *ctx,const struct wt1_dispatch *d) {
    (void)ctx;return rec_router_export_model(rr,d);
}
int tm_route_event(const char *raw,size_t n) {
    return oi_instruction_run(rr,raw,n,oi_current,tm_route_prepare,tm_route_sink,NULL,&oi_call);
}
#endif
#ifdef T283_RUNNER
#include <sys/resource.h>
static void t295_integer_case(const char *config,const char *declaration,const char *path,
                              const char *text,int value,int accepted) {
    /* Exact-sized input makes both text ends visible to the sanitizer. */
    char *input=strdup(text),answer[RM_BYTES+1],literal[32];assert(input);
    assert(!tm_init(config,declaration,4,path,1,0));
    snprintf(literal,sizeof(literal),"%d",value);
    snprintf(answer,sizeof(answer),"{\"version\":1,\"request_id\":\"@ID@\","
        "\"scores\":[{\"intent\":\"demo.perform\",\"score\":0.95}],\"intent\":\"demo.perform\","
        "\"confidence\":0.95,\"fields\":{\"query\":%s}}",literal);
    tm_answer(0,answer,1,0,0);assert(!tm_final(input,DECL_CTL,0));
    assert(tm_stat(0)==1&&tm_stat(4)==(accepted?REC_MODEL_RESULT:REC_UNRECOGNIZED));
    if(accepted) {
        assert(!tm_prepare(input)&&!strcmp(tm_value(),literal));
        assert(!tm_export()&&!strcmp(tm_export_value(),literal));
        assert(tm_export()<0&&tm_stat(3)==1);
    } else {
        assert(tm_prepare(input)<0&&tm_export()<0&&tm_stat(3)==0);
        assert(!tm_export_value()[0]);
    }
    free(input);
}
static void t295_contextual_integer_boundaries(const char *config,const char *path) {
    const char *decl="{\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":true,"
        "\"examples\":[\"example\"],\"fields\":{\"query\":{\"type\":\"int\",\"min\":-100,\"max\":100,\"required\":true}},"
        "\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"value\":{\"slot\":\"query\"}}}}]}";
    unsigned cases=0;char text[513];
    const char *words[]={"value","valux","size","sizx","TYPE","TYPX","e","x","E","X"};
    for(size_t i=0;i<sizeof(words)/sizeof(words[0]);i++) {
        snprintf(text,sizeof(text),"%s12",words[i]);
        t295_integer_case(config,decl,path,text,12,1);cases++;
        snprintf(text,sizeof(text),"%s+12",words[i]);
        t295_integer_case(config,decl,path,text,12,1);cases++;
        snprintf(text,sizeof(text),"%s-12",words[i]);
        t295_integer_case(config,decl,path,text,-12,1);cases++;
    }
    const struct {const char *text;int value,accepted;} boundaries[]={
        {"12",12,1},{"+12",12,1},{"-12",-12,1},{"value 12",12,1},
        {"12examples",12,1},{"12xamples",12,1},{"12e apples",12,1},{"12x apples",12,1},
        {"12e",12,1},{"12x",12,1},{"12E",12,1},{"12X",12,1},{"12e+",12,1},{"12x+",12,1},
        {"12e-",12,1},{"12x-",12,1},{"12e.3",12,1},{"12x.3",12,1},
        {"e",12,0},{"e+",12,0},{"12e +3",12,1},{"12e -3",12,1},
        {"12e\t3",12,1},{"1 e12",12,1},{"1 e+12",12,1},{"1 e-12",-12,1},
        {"1. e12",12,1},{"1. e+12",12,1},{".e12",12,1},{".e+12",12,1},{".E-12",-12,1},
        {"1e12",12,0},{"1e12",1,0},{"1e+12",12,0},{"12e3",12,0},{"12e3",3,0},
        {"3e-12",-12,0},{"3e-12",12,0},{"3e+12",12,0},{"3e+12",3,0},
        {"-12E-3",-12,0},{"-12E-3",-3,0},{"+12E+3",12,0},{"+12E+3",3,0},
        {".5e12",12,0},{"5.e12",12,0},{"5.e+12",12,0},{"5.e-12",-12,0},
        {"-0.5E+12",12,0},{"value1e12examples",12,0},
        {"-12",12,0},{"112",12,0},{"012",12,0},{"120",12,0},
        {"12.0",12,0},{"0.12",12,0},{".12",12,0},{"12.",12,0},
        {"-12.0",-12,0},{"1-12",-12,0},{"12-3",12,1},{"12+3",12,1},
        {"12e3; value12",12,1},{"value12; 12e3",12,1},
        {"3e-12; value-12",-12,1},{"value-12; 3e-12",-12,1}};
    for(size_t i=0;i<sizeof(boundaries)/sizeof(boundaries[0]);i++) {
        t295_integer_case(config,decl,path,boundaries[i].text,boundaries[i].value,boundaries[i].accepted);cases++;
        if(!boundaries[i].accepted) {
            snprintf(text,sizeof(text),"%s; value%d",boundaries[i].text,boundaries[i].value);
            t295_integer_case(config,decl,path,text,boundaries[i].value,1);cases++;
        }
    }
    /* Literal/exponent at the original delivery cap, with no spare terminator bytes. */
    const char *tails[]={"value12","12examples","1e+12","5.e-12"};
    for(size_t i=0;i<sizeof(tails)/sizeof(tails[0]);i++) {
        size_t n=strlen(tails[i]);memset(text,' ',512-n);strcpy(text+512-n,tails[i]);
        t295_integer_case(config,decl,path,text,i==3?-12:12,i<2);cases++;
    }
    printf("A08 contextual integer native cases=%u passed\n",cases);
}
static void t293_scalar_boundaries(const char *config,const char *declaration,const char *path) {
    const char *integer_decl="{\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":true,"
        "\"examples\":[\"example\"],\"fields\":{\"query\":{\"type\":\"int\",\"min\":-100,\"max\":100,\"required\":true}},"
        "\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"value\":{\"slot\":\"query\"}}}}]}";
    const struct {const char *text;int value;} numbers[]={
        {"1e3",1},{"1e3",3},{"3e-12",3},{"3e-12",-12},{"3e-12",12},
        {"3e+12",3},{"3e+12",12},{"3E+12",12},{"-3E-12",-3},{"-3E-12",-12}};
    unsigned cases=0;
    char answer[RM_BYTES+1],text[128],value[32];
    for(size_t i=0;i<sizeof(numbers)/sizeof(numbers[0]);i++)for(int separate=0;separate<2;separate++) {
        assert(!tm_init(config,integer_decl,4,path,1,0));
        snprintf(value,sizeof(value),"%d",numbers[i].value);
        snprintf(answer,sizeof(answer),"{\"version\":1,\"request_id\":\"@ID@\","
            "\"scores\":[{\"intent\":\"demo.perform\",\"score\":0.95}],\"intent\":\"demo.perform\","
            "\"confidence\":0.95,\"fields\":{\"query\":%s}}",value);
        snprintf(text,sizeof(text),"model %s%s%s",numbers[i].text,separate?" separately ":"",separate?value:"");
        tm_answer(0,answer,1,0,0);assert(!tm_final(text,DECL_CTL,0));
        assert(tm_stat(4)==(separate?REC_MODEL_RESULT:REC_UNRECOGNIZED));
        if(separate) {
            assert(!tm_prepare(text)&&!strcmp(tm_value(),value));
            assert(!tm_export()&&tm_export()<0&&tm_stat(3)==1);
        } else assert(tm_prepare(text)<0&&tm_export()<0&&tm_stat(3)==0);
        cases++;
    }
    const char *prefix="{\"version\":1,\"request_id\":\"@ID@\","
        "\"scores\":[{\"intent\":\"demo.perform\",\"score\":0.95}],\"intent\":\"demo.perform\","
        "\"confidence\":0.95,\"fields\":{\"query\":\"example\",";
    const char *keys[]={"\\b\\f\\u0001\\u001f", "query\\u0000suffix", "\\u0000", "\\\"\\\\/"};
    for(size_t i=0;i<sizeof(keys)/sizeof(keys[0]);i++) {
        assert(!tm_init(config,declaration,4,path,1,0));
        snprintf(answer,sizeof(answer),"%s\"%s\":\"DISCARDED_VALUE\"}}",prefix,keys[i]);
        tm_answer(0,answer,1,0,0);assert(!tm_final("model example",DECL_CTL,0));
        assert(tm_stat(4)==REC_MODEL_RESULT&&!strstr(tm_discarded(),"DISCARDED_VALUE"));
        assert(strlen(tm_discarded())<=strlen(answer));
        assert(!tm_prepare("model example")&&!tm_export());cases++;
    }
    assert(!tm_init(config,declaration,4,path,1,0));
    strcpy(answer,prefix);strcat(answer,"\"");
    size_t used=strlen(answer);
    for(int i=0;i<3600;i++){answer[used++]='\\';answer[used++]='n';}
    strcpy(answer+used,"\":\"DISCARDED_VALUE\"}}");
    tm_answer(0,answer,1,0,0);assert(!tm_final("model example",DECL_CTL,0));
    assert(tm_stat(4)==REC_MODEL_RESULT&&strlen(tm_discarded())==7204);
    assert(!tm_prepare("model example")&&!tm_export());cases++;
    const char *duplicates[]={"\"\\n\":1,\"\\u000a\":2", "\"\\u0000x\":1,\"\\u0000\\u0078\":2",
        "\"nested\":{\"\\b\":1,\"\\u0008\":2}"};
    for(size_t i=0;i<sizeof(duplicates)/sizeof(duplicates[0]);i++) {
        assert(!tm_init(config,declaration,4,path,1,0));
        snprintf(answer,sizeof(answer),"%s%s}}",prefix,duplicates[i]);
        tm_answer(0,answer,1,0,0);assert(!tm_final("model example",DECL_CTL,0));
        assert(tm_stat(4)==REC_UNRECOGNIZED&&!tm_discarded()[0]);
        assert(tm_prepare("model example")<0&&tm_export()<0&&tm_stat(3)==0);cases++;
    }
    /* Native schema checks also exercise the unchanged shared tokenizer. */
    xz_json_doc *doc=malloc(sizeof(*doc));assert(doc);
    const char *schema[]={"{\"\":1}","{\"version||request_id\":1}","{\"version\":1,\"\":2}",
        "{\"version\":1,\"\\u0076ersion\":1}"};
    for(size_t i=0;i<sizeof(schema)/sizeof(schema[0]);i++) {
        assert(!xz_json_parse(doc,schema[i],strlen(schema[i])));
        assert(!rm_keys(doc,0,"|version||request_id|"));cases++;
    }
    const char *valid="{\"version\":1,\"request_id\":\"example\"}";
    assert(rm_json(doc,valid)&&rm_keys(doc,0,"|version||request_id|"));cases++;
    free(doc);
    printf("A08 independent scalar native cases=%u passed (ordinary and ASan/UBSan runners)\n",cases);
}
int main(int argc,char **argv) {
    assert(argc==4);
    FILE *f=fopen(argv[2],"rb");assert(f);char config[RM_BYTES+1]={0};assert(fread(config,1,RM_BYTES,f)>0);fclose(f);
    f=fopen(argv[3],"rb");assert(f);char declaration[RM_BYTES+1]={0};assert(fread(declaration,1,RM_BYTES,f)>0);fclose(f);
    const char *answer="{\"version\":1,\"request_id\":\"@ID@\",\"scores\":[{\"intent\":\"demo.perform\",\"score\":0.95}],"
        "\"intent\":\"demo.perform\",\"confidence\":0.95,\"fields\":{\"query\":\"example\"}}";
    for(int i=0;i<60;i++) {
        assert(!tm_init(config,declaration,4,argv[1],1,0));
        tm_answer(0,answer,1,0,0);assert(!tm_final("model example",DECL_CTL,0)&&tm_stat(4)==REC_MODEL_RESULT);
        assert(!tm_prepare("model example")&&!tm_export()&&tm_export()<0&&tm_repeat()<0);
        assert(!tm_init(config,declaration,4,argv[1],1,0));
        tm_answer(0,answer,1,0,1);assert(tm_final("model example",DECL_CTL,0)<0&&tm_stat(1)==1&&tm_export()<0);
        assert(!tm_init(config,declaration,4,argv[1],1,0));
        char unknown[RM_BYTES+1];const char *fields=strstr(answer,"\"fields\":{");assert(fields);
        size_t prefix=(size_t)(fields-answer)+strlen("\"fields\":{");
        memcpy(unknown,answer,prefix);strcpy(unknown+prefix,"\"\":1,\"unknown|key\":{\"nested|key\":true},");
        strcat(unknown,answer+prefix);
        tm_answer(0,unknown,1,0,0);assert(!tm_final("model example",DECL_CTL,0)&&tm_stat(4)==REC_MODEL_RESULT);
        assert(!strcmp(tm_discarded(),"[\"\",\"unknown|key\"]"));
        assert(!tm_prepare("model example")&&!tm_export());
        assert(!tm_init(config,declaration,4,argv[1],1,0));
        memcpy(unknown,answer,prefix);strcpy(unknown+prefix,"\"unknown\":{\"x\":1,\"\\u0078\":2},");
        strcat(unknown,answer+prefix);
        tm_answer(0,unknown,1,0,0);assert(!tm_final("model example",DECL_CTL,0)&&tm_stat(4)==REC_UNRECOGNIZED);
        assert(tm_prepare("model example")<0&&tm_export()<0);
    }
    t293_scalar_boundaries(config,declaration,argv[1]);
    t295_contextual_integer_boundaries(config,argv[1]);
    tm_close();struct rusage usage;assert(!getrusage(RUSAGE_SELF,&usage));
    printf("A08 original C cycles=240 passed chain_bytes=%zu maxrss_kib=%ld\n",sizeof(struct rm_chain),usage.ru_maxrss);
    return 0;
}
#endif
