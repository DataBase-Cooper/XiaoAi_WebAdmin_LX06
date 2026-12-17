/* Original host composition: only ASR/prompt/owner callbacks are synthetic.
 * The parser, source, settings, PP, reply and caps consumers are original. */
#include "caps.h"
#include "caps_json.h"
#include "parameter-preparation.inc"
#include "parameter-scalar-caps.inc"
#include "recognition-model.inc"
#include "parameter-reply.inc"
#include "parameter-projection.inc"
#define AC_NEW_GUARD_PP 1
#include <assert.h>
/* Synthetic I/O only. All retained source/lock/parser/matcher checks above
 * remain the original implementation and use real Linux files. */
static int es_active,es_opens,es_closes,es_sinks,es_reviews;
static const char *es_text;
static void uh_first_init(void) {
    assert(!mkdir(APPPERSIST,0700)||errno==EEXIST);
    assert(!mkdir(LX06_SETTINGS_DIR,0700)||errno==EEXIST);
    int lock=open(LX06_SETTINGS_DIR "/.lock",O_CREAT|O_RDWR|O_NOFOLLOW|O_CLOEXEC,0600);
    assert(lock>=0);assert(!close(lock));
}
static void uh_init(void) {assert(!es_active);}
static void es_reset(void) {es_active=es_opens=es_closes=es_sinks=es_reviews=0;es_text=NULL;}
static void es_write(const char *path,const char *raw,int flags) {
    int fd=open(path,flags|O_WRONLY|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,raw,strlen(raw))==(ssize_t)strlen(raw));assert(!close(fd));
}
static int es_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    (void)ctx;return strcmp(name,"demo.sh")||owner!=3||epoch!=4;
}
static int es_review(const struct cfg *cfg,void *ctx) {(void)ctx;es_reviews++;return !cfg;}
static int es_asr_open(void *ctx) {(void)ctx;assert(!es_active);es_active=1;es_opens++;return 0;}
static void es_asr_close(void *ctx) {(void)ctx;assert(es_active);es_active=0;es_closes++;}
static int es_asr_feed(void *ctx,const void *pcm,size_t bytes,uint64_t now) {
    (void)ctx;(void)pcm;(void)bytes;(void)now;return 0;
}
static int es_asr_poll(void *ctx,char *out,size_t cap,uint64_t now) {
    (void)ctx;(void)now;if(!es_text)return 0;if(strlen(es_text)>=cap)return -1;
    strcpy(out,es_text);es_text=NULL;return 1;
}
static int es_readers(void *ctx) {(void)ctx;return es_active;}
static int es_speech(void *ctx,uint64_t *at) {(void)ctx;(void)at;return 0;}
static int es_sink(void *ctx,const struct wt1_dispatch *d,const struct decl_expr_control *c) {
    (void)ctx;assert(d&&c);es_sinks++;return 0;
}
struct es_request {int fd;const char *path,*app,*source;};
/* Independent offline consumer. All ASR text, owner IDs and READY caps below
 * are synthetic. The original parser, matcher, retained settings, PP, WINDOW,
 * poll/take and bridge-contract validators execute unchanged from candidate.
 * No keeper, network, audio device, model invocation or operation transport. */
static const char *ac_fixed="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_regex="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect {query} => perform value={query} detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_capture="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect {detail} => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_no_default="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_unknown_source="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.unknown\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_unknown_target="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"unknown\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_ambiguous="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"second_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_wrong_type="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"number\",\"default\":\"3\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *ac_record_saved="{\"fixture_rec\":\"{\\\"recognition\\\":{\\\"fixed_enabled\\\":true,\\\"regex_enabled\\\":true},\\\"model_understanding\\\":{\\\"enabled\\\":false,\\\"connections\\\":[],\\\"intent_connections\\\":[],\\\"extract_connections\\\":[]},\\\"channels\\\":{\\\"local\\\":{\\\"mode\\\":\\\"off\\\"},\\\"official\\\":{\\\"mode\\\":\\\"off\\\"}}}\",\"detail\":\"saved-detail\"}";
static const char *ac_record_default="{\"fixture_rec\":\"{\\\"recognition\\\":{\\\"fixed_enabled\\\":true,\\\"regex_enabled\\\":true},\\\"model_understanding\\\":{\\\"enabled\\\":false,\\\"connections\\\":[],\\\"intent_connections\\\":[],\\\"extract_connections\\\":[]},\\\"channels\\\":{\\\"local\\\":{\\\"mode\\\":\\\"off\\\"},\\\"official\\\":{\\\"mode\\\":\\\"off\\\"}}}\"}";

static struct rec_source *ac_source;
static struct rm_chain *ac_chain;
static br_caps ac_caps;
static br_json ac_snapshot,ac_scratch;
static int ac_sinks,ac_invokes,ac_validates,au_caps_checks,au_no_snapshot;
/* 1 current, 2 validation, 3 sink, 4 ASR close, 5 owner-current.
 * Actions: 1 recursive poll/take; 2 cancel; 3 close (revoke while active). */
static int ac_hook,ac_action,ac_hook_calls,ac_inner_calls;
static struct pp_values ac_values;
static struct wt1_dispatch ac_delivered;
static void ac_callback(int site){
    if(!ac_source||ac_hook!=site)return;ac_hook=0;ac_hook_calls++;
    if(ac_action==1){
        struct lx06_listen_outcome out;int before=ac_sinks;
        assert(rec_source_poll(ac_source,11,&out)<0);
        assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0);
        assert(ac_sinks==before);ac_inner_calls++;
    }else if(ac_action==2)rec_source_cancel(ac_source,11);
    else if(ac_action==3)rec_source_close(ac_source);
}
static void ac_asr_close(void *ctx){ac_callback(4);es_asr_close(ctx);}
static int ac_owner_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch){
    ac_callback(5);return es_current(ctx,name,owner,epoch);
}
static const char *ac_caps_json="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\",\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"output\",\"ring\":\"none\"},\"ops\":[{\"name\":\"perform\",\"params\":{\"detail\":{\"type\":\"string\",\"optional\":false,\"min\":1,\"max\":64},\"value\":{\"type\":\"string\",\"optional\":true,\"min\":1,\"max\":64}},\"timeout_ms\":5000}]}]}";
static uint64_t ac_now(void *ctx){(void)ctx;return 100;}
static int ac_io_current(void *ctx,uint64_t epoch,uint64_t revision){(void)ctx;return epoch!=4||revision!=9;}
static int ac_available(void *ctx,const struct rm_connection *c){(void)ctx;(void)c;return 0;}
static int ac_invoke(void *ctx,const struct rm_connection *c,const char *id,const char *prompt,
    unsigned wait,uint64_t deadline,char out[RM_BYTES+1],size_t *n){
    (void)ctx;(void)c;(void)id;(void)prompt;(void)wait;(void)deadline;(void)out;(void)n;ac_invokes++;return -1;
}
static void ac_cancel_io(void *ctx,const char *id){(void)ctx;(void)id;}
/* The schema is the declared string subset, validated by the original B
 * validator; no permissive caps callback or inferred parameter is used. */
static int ac_validate_plan(const struct pp_plan *p,const struct pp_values *v,int complete){
    if(strcmp(p->script,"demo.sh")||strcmp(p->app,"demo")||strcmp(p->op,"perform")||!p->args)return -1;
    struct rm_writer w={0};
    rm_lit(&w,"{\"app\":\"demo\",\"op\":\"perform\",\"params\":{");
    size_t count=0;
    if(v)for(size_t i=0;i<v->count;i++){
        if(count++)rm_lit(&w,",");rm_quote(&w,v->params[i].key);rm_lit(&w,":");rm_quote(&w,v->params[i].value);
    }
    if(!v)for(size_t i=0;i<p->args;i++)if(p->arg[i].field<0){
        if(count++)rm_lit(&w,",");rm_quote(&w,p->arg[i].key);rm_lit(&w,":");rm_quote(&w,p->arg[i].constant);
    }
    rm_lit(&w,"},\"schema\":{");count=0;
    for(size_t i=0;i<p->args;i++){
        const struct pp_arg *a=&p->arg[i];int supplied=0;
        if(!v&&a->field<0)continue;
        if(v)for(size_t j=0;j<v->count;j++)if(!strcmp(a->key,v->params[j].key))supplied=1;
        if(supplied)continue;
        if(a->field<0||(size_t)a->field>=p->fields)return -1;
        if(count++)rm_lit(&w,",");rm_quote(&w,a->key);rm_lit(&w,":{\"type\":\"string\",\"optional\":");
        rm_lit(&w,a->required?"false":"true");rm_lit(&w,",\"min\":1,\"max\":64}");
    }
    rm_lit(&w,"}}");if(w.bad)return -1;const char *json=w.text;
    int rc=br_caps_save_bindings(&ac_snapshot,json,strlen(json),&ac_scratch);
    if(rc!=BR_CAPS_OK){fprintf(stderr,"caps binding rc=%d json=%s\n",rc,json);return -1;}
    if(complete&&(!v||v->missing_args||v->missing_fields))return -1;
    return 0;
}
static int ac_plan(void *ctx,const struct ext_settings_view *s,const struct pp_plan *p){
    (void)ctx;if(!s||!s->schema||!ext_settings_current((struct ext_settings_view *)s))return -1;
    return ac_validate_plan(p,NULL,0);
}
static int ac_current(void *ctx,const struct wt1_dispatch *d,int branch){
    (void)ctx;
    ac_callback(1);
    return !ac_source||d->owner!=3||d->epoch!=4||strcmp(d->script,"demo.sh")||
        (d->match.kind==LX06_MATCH_EXACT?branch!=-1:branch!=0)||
        rec_source_current(ac_source,"demo.sh",3,4)||!ext_settings_current(&ac_source->typed_source->saved);
}
static int ac_validate(void *ctx,const struct pp_plan *p,const struct pp_values *v,int complete){
    (void)ctx;ac_validates++;ac_callback(2);return ac_validate_plan(p,v,complete);
}
static int ac_sink(void *ctx,const struct wt1_dispatch *d,const struct pp_values *v){
    (void)ctx;
    br_caps_plan plan;char json[LX06_BRIDGE_PAYLOAD_MAX+1];
    au_caps_checks++;
    if(pp_scalar_caps_operation(&ac_caps,4,v,json,sizeof(json),&ac_scratch,&plan))return -1;
    assert(d->consumed==1&&!es_active);ac_sinks++;ac_values=*v;ac_delivered=*d;ac_callback(3);return 0;
}
static int ac_capture_source(void *scope,void *ctx){
    struct es_request *q=ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,ac_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    ac_source=rec_source_open_rows(scope,q->fd,q->path,q->app,"demo.sh",q->source,"wake",3,4,
        es_review,NULL,ac_owner_current,NULL,rm_effective_prompt,rm_ready,ac_chain,"fixture_rec",&asr,0);
    if(!ac_source){fprintf(stderr,"rec_source_open_rows NULL; chain canceled=%d effective=%zu reviews=%d opens=%d\n",ac_chain->canceled,ac_chain->effective_count,es_reviews,es_opens);return -1;}
    int other=open(LX06_SETTINGS_DIR "/.lock",O_RDWR|O_CLOEXEC);assert(other>=0);
    assert(flock(other,LOCK_EX|LOCK_NB)<0&&errno==EWOULDBLOCK);close(other);
    return rec_source_bind_preparation(ac_source,ac_current,ac_validate,ac_sink,NULL);
}
static int ac_load(const char *script,const char *record){
    uh_init();es_reset();ac_sinks=ac_invokes=ac_validates=au_caps_checks=0;ac_hook=ac_action=ac_hook_calls=ac_inner_calls=0;memset(&ac_values,0,sizeof(ac_values));
    es_write(APPPERSIST "/demo.sh",script,O_CREAT|O_TRUNC);assert(!chmod(APPPERSIST "/demo.sh",0700));
    es_write(LX06_SETTINGS_DIR "/demo.sh.json",record,O_CREAT|O_TRUNC);
    ac_chain=calloc(1,sizeof(*ac_chain));assert(ac_chain);
    struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_CTL,.validate=ac_plan,
        .caps_snapshot=au_no_snapshot?NULL:&ac_snapshot};
    struct rm_io io={ac_now,ac_io_current,ac_available,ac_invoke,ac_cancel_io,NULL,NULL,NULL};
    return rm_effective_load(ac_chain,&spec,1,&io,4,9);
}
static int ac_open(const char *source){
    int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;assert(fd>=0);
    struct es_request q={fd,APPPERSIST,"demo",source};int rc=ctl_writer_run(ac_capture_source,&q,NULL,NULL,&result);close(fd);
    return rc?rc:result;
}
static void ac_release(void){
    rec_source_close(ac_source);ac_source=NULL;if(ac_chain){rm_cancel(ac_chain);free(ac_chain);ac_chain=NULL;}
    assert(!es_active&&es_opens==es_closes&&!ac_invokes);
    int fd=open(LX06_SETTINGS_DIR "/.lock",O_RDWR|O_CLOEXEC);assert(fd>=0);assert(!flock(fd,LOCK_EX|LOCK_NB));close(fd);
}
static int ac_poll(const char *text){struct lx06_listen_outcome out;es_text=text;int rc=rec_source_poll(ac_source,10,&out);es_text=NULL;
    fprintf(stderr,"poll rc=%d status=%d source=%d prep=%d\n",rc,out.status,ac_source->status,ac_source->model.preparation.state);return rc;}
static const char *ac_value(const char *key){for(size_t i=0;i<ac_values.count;i++)if(!strcmp(key,ac_values.params[i].key))return ac_values.params[i].value;return "";}
static struct decl_table ac_guard_table;
static int ac_guard_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch){
    (void)ctx;return strcmp(name,"demo.sh")||owner!=3||epoch!=4||!ext_settings_current(&ac_chain->effective_sources[0]->saved);
}
static int ac_guard_resolve(void *ctx,const char *name,uint64_t owner,uint64_t epoch,const struct cfg **out){
    if(ac_guard_current(ctx,name,owner,epoch))return -1;*out=&ac_chain->effective_sources[0]->effective;return 0;
}
static int ac_guard_match(void *ctx,const char *text,struct lx06_match_result *out,int *branch){
    (void)ctx;return decl_expr_match(&ac_guard_table,DECL_CTL,"demo.sh",text,out,branch);
}
static int ac_bypass_capture(void *scope,void *ctx){
    (void)ctx;struct rm_effective_source *e=ac_chain->effective_sources[0];
    assert(!ext_settings_bind_owner(&e->saved,ctl_writer_store(scope),ctl_writer_lock(scope)));
    assert(!decl_compile_rows(&e->effective,"demo",&ac_guard_table,rm_effective_list_approve,&e->saved));
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    struct decl_expr_guard *g=decl_expr_guard_open_rec_rows(ac_guard_resolve,NULL,"demo","demo.sh","local","wake",3,4,
        ac_guard_current,NULL,&asr,0,ac_guard_match,NULL,rm_effective_list_approve,&e->saved);assert(g);
    struct lx06_listen_outcome out;es_text="inspect";assert(decl_expr_guard_poll(g,10,&out)==1&&out.status==LX06_LISTEN_HIT);es_text=NULL;
    struct wt1_dispatch hit;struct decl_expr_control control;assert(!decl_expr_guard_preparation(g,&hit,&control));
    assert(hit.match.kind==LX06_MATCH_EXACT&&!hit.match.var_count&&control.missing);
    assert(decl_expr_guard_take(g,3,4,es_sink,NULL)<0&&!es_sinks);
#ifdef AC_NEW_GUARD_PP
    struct pp_request empty={0};empty.hit=hit;
    assert(decl_expr_guard_take_prepared(g,3,4,&empty,ac_sink,NULL)<0&&!ac_sinks&&!es_sinks);
    puts("PASS copied original hit with PP_EMPTY cannot reach a prepared sink");
#else
    int rc=decl_expr_guard_take_prepared(g,3,4,&hit,es_sink,NULL);
    assert(!rc&&es_sinks==1);
    puts("GAP reproduced: copied genuine hit reaches arbitrary raw sink without PP_READY or pp_export");
#endif
    decl_expr_guard_close(g);return 0;
}

/* The legacy entry consumes the existing file. Callers may write a generator
 * artifact directly to APPPERSIST/demo.sh before this helper; no header is
 * reconstructed or copied by the helper. The original caps snapshot is the
 * same ac_snapshot produced by br_caps_validate in the caller. */
static int al_expected_branch=-1;
static int al_current(void *ctx,const struct wt1_dispatch *d,int branch){
    (void)ctx;ac_callback(1);
    return !ac_source||d->owner!=3||d->epoch!=4||strcmp(d->script,"demo.sh")||
        branch!=al_expected_branch||rec_source_current(ac_source,"demo.sh",3,4);
}
static int al_capture_source(void *scope,void *ctx){
    struct es_request *q=ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,ac_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    ac_source=rec_source_open_prepared(scope,q->fd,q->path,q->app,"demo.sh",q->source,"wake",3,4,
        es_review,NULL,ac_owner_current,NULL,"fixture_rec",&ac_snapshot,&asr,0);
    if(!ac_source)return -1;
    int other=open(LX06_SETTINGS_DIR "/.lock",O_RDWR|O_CLOEXEC);assert(other>=0);
    assert(flock(other,LOCK_EX|LOCK_NB)<0&&errno==EWOULDBLOCK);close(other);
    return rec_source_bind_preparation(ac_source,al_current,ac_validate,ac_sink,NULL);
}
static int al_open_existing(const char *record,const char *source){
    assert(!ac_source&&!ac_chain);uh_first_init();uh_init();es_reset();
    ac_sinks=ac_invokes=ac_validates=au_caps_checks=0;ac_hook=ac_action=ac_hook_calls=ac_inner_calls=0;
    memset(&ac_values,0,sizeof(ac_values));
    es_write(LX06_SETTINGS_DIR "/demo.sh.json",record,O_CREAT|O_TRUNC);
    int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;assert(fd>=0);
    struct es_request q={fd,APPPERSIST,"demo",source};int rc=ctl_writer_run(al_capture_source,&q,NULL,NULL,&result);
    close(fd);return rc?rc:result;
}
static int al_open(const char *script,const char *record,const char *source){
    uh_first_init();es_write(APPPERSIST "/demo.sh",script,O_CREAT|O_TRUNC);
    assert(!chmod(APPPERSIST "/demo.sh",0700));return al_open_existing(record,source);
}
