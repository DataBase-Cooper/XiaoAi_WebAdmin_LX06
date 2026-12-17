/* Exercise the original extension/store and bounded preparation composition.
 * Only synthetic host source/caps/window I/O; no business dispatch authority. */
#include "app-extension.h"
#include <fcntl.h>
#include "app-extension-options.h"
#ifdef LX06_ROSTER_SELECTION_FIXTURE
#include "parameter-preparation.inc"
#include "parameter-reply.inc"
#include "parameter-projection.inc"
static struct rs_source source;
static struct pp_request prepared;
static struct wt1_dispatch original_hit;
static char output[RS_BYTES+1];
static struct rs_target scoped_target;
int a09_source_open(const char*path) {return rs_open(&source,path,"members_binding","names");}
int a09_scalar_source_open(const char*path) {return rs_open(&source,path,"scalar_binding","");}
void a09_source_close(void) {rs_close(&source);pp_dispose(&prepared);}
int a09_source_current(void) {return ext_settings_current(&source.saved);}
int a09_select(const char*names) {struct rs_values v={0};int rc=rs_select(&source,names,&v);output[0]=0;if(!rc)rs_json(&v,output);else if(rc==RS_UNKNOWN)strcpy(output,v.unknown);return rc;}
int a09_answer(const char*text) {struct rs_values v={0};int rc=rs_answer(&source,text,&v);output[0]=0;if(!rc)rs_json(&v,output);return rc;}
const char*a09_output(void) {return output;}
int a09_state(void) {return prepared.state;}
int a09_view(void) {struct rs_values v={0};int rc=pp_rows_view(&prepared,&v);output[0]=0;if(!rc)rs_json(&v,output);return rc;}
void a09_cancel(void) {pp_cancel(&prepared);}
const char*a09_notice(void) {return prepared.row_notice;}
static int a09_current(void*ctx,const struct wt1_dispatch*d,int branch) {
    struct rs_source*s=ctx;
    return !ext_settings_current(&s->saved)||memcmp(d,&original_hit,sizeof(*d))||branch!=(d->match.kind==LX06_MATCH_EXACT?-1:0);
}
/* Synthetic local scalar contract only. Never certifies an online array. */
static int a09_validate(void*ctx,const struct pp_plan*p,const struct pp_values*v,int complete) {
    struct rs_source*s=ctx;
    if(!ext_settings_current(&s->saved)||strcmp(p->app,"example")||strcmp(p->op,"inspect")||strcmp(v->app,p->app)||strcmp(v->op,p->op))return -1;
    if(complete&&(v->missing_fields||v->missing_args))return -1;
    for(size_t i=0;i<v->count;i++)if(strlen(v->params[i].value)>64)return -1;
    return 0;
}
int a09_prepare(const char*path,const char*text,const char*user_detail,int array) {
    pp_dispose(&prepared);struct pp_plan p={0};struct lx06_match_result hit;int branch;
    if(rs_pattern(&source,*user_detail?"给{names*}检查资料{detail}":"给{names*}检查",text,&hit,&branch))return -1;
    memset(&original_hit,0,sizeof(original_hit));original_hit.owner=7;original_hit.epoch=11;
    original_hit.match=hit;original_hit.match.index=0;original_hit.line=0;
    strcpy(original_hit.script,source.saved.name);strcpy(original_hit.source,"local");strcpy(original_hit.text,text);
    strcpy(p.script,source.saved.name);strcpy(p.app,"example");strcpy(p.op,"inspect");p.index=0;p.line=0;p.branch=0;
    p.fields=3;strcpy(p.field[0].name,"names");p.field[0].captured=1;p.field[0].completion=1;
    strcpy(p.field[1].name,"detail");p.field[1].completion=1;
    p.field[1].captured=!!*user_detail;
    strcpy(p.field[2].name,"name");p.field[2].completion=1;
    if(array>0) {p.args=1;strcpy(p.arg[0].key,"members");p.arg[0].field=0;p.arg[0].required=1;}
    else {p.args=2;strcpy(p.arg[0].key,"name");p.arg[0].field=2;strcpy(p.arg[1].key,"detail");p.arg[1].field=1;}
    if(array<0){p.arg[0].field=-1;strcpy(p.arg[0].constant,"示例显式常量");}
    int rc=scoped_target.kind[0]?pp_start_rows_target(&prepared,&p,&original_hit,0,a09_current,a09_validate,&source,path,"members_binding","names",&scoped_target):
        pp_start_rows(&prepared,&p,&original_hit,0,a09_current,a09_validate,&source,path,"members_binding","names");
    if(rc)return rc;struct rs_values rows;if(pp_rows_view(&prepared,&rows))return -1;
    rs_json(&rows,output);return prepared.state;
}
int a09_prepare_scoped(const char*path,const char*text,const char*kind,const char*flow,const char*step,int array) {
    if(strlen(kind)>=sizeof(scoped_target.kind)||strlen(flow)>=sizeof(scoped_target.flow)||strlen(step)>=sizeof(scoped_target.step))return -1;
    memset(&scoped_target,0,sizeof(scoped_target));strcpy(scoped_target.kind,kind);strcpy(scoped_target.flow,flow);strcpy(scoped_target.step,step);
    int rc=a09_prepare(path,text,"",array);memset(&scoped_target,0,sizeof(scoped_target));return rc;
}
int a09_export(void) {struct pp_values v;struct wt1_dispatch d=original_hit;d.consumed=1;return pp_export(&prepared,&d,&v);}
int a09_scalar_prepare(const char*path,const char*text,int captured) {
    pp_dispose(&prepared);struct pp_plan p={0};struct lx06_match_result hit;int branch;
    if(rs_pattern(&source,captured?"检查资料{detail}":"检查",text,&hit,&branch))return -1;
    memset(&original_hit,0,sizeof(original_hit));original_hit.owner=7;original_hit.epoch=11;original_hit.match=hit;
    original_hit.match.index=0;strcpy(original_hit.script,source.saved.name);strcpy(original_hit.source,"local");
    strcpy(p.script,source.saved.name);strcpy(p.app,"example");strcpy(p.op,"inspect");p.branch=branch;
    p.fields=p.args=1;strcpy(p.field[0].name,"detail");p.field[0].captured=captured;p.field[0].completion=1;
    strcpy(p.arg[0].key,"detail");p.arg[0].field=0;p.arg[0].required=1;
    int rc=pp_start_rows(&prepared,&p,&original_hit,branch,a09_current,a09_validate,&source,path,"scalar_binding","");
    return rc?rc:prepared.state;
}
const char*a09_params(void) {
    size_t used=0;output[0]=0;ext_buf(output,sizeof(output),&used,"{",1);
    for(size_t i=0;i<prepared.values.count;i++) {
        if(i)ext_buf(output,sizeof(output),&used,",",1);
        ext_quote(output,sizeof(output),&used,prepared.values.params[i].key);ext_buf(output,sizeof(output),&used,":",1);
        ext_quote(output,sizeof(output),&used,prepared.values.params[i].value);
    }ext_buf(output,sizeof(output),&used,"}",1);return output;
}
static struct rec_record a09_record;
static const struct rec_record*a09_resolve(void*ctx,const struct pp_request*r,int*scope) {
    struct rs_source*s=ctx;if(r!=&prepared||!ext_settings_current(&s->saved))return NULL;
    *scope=DECL_LOCAL;return &a09_record;
}
static int a09_readers;
static const char*a09_final;
static int a09_asr_open(void*ctx){(void)ctx;if(a09_readers)return -1;a09_readers=1;return 0;}
static void a09_asr_close(void*ctx){(void)ctx;a09_readers=0;}
static int a09_asr_count(void*ctx){(void)ctx;return a09_readers;}
static int a09_asr_poll(void*ctx,char*out,size_t n,uint64_t at){(void)ctx;(void)at;
    if(!a09_final)return 0;if(strlen(a09_final)>=n)return -1;strcpy(out,a09_final);a09_final=NULL;return 1;}
static int a09_prompt(void*ctx,const char*text,uint64_t*at){(void)ctx;if(a09_readers||!*text)return -1;*at=200;return 0;}
int a09_reply_with_detail(const char*path,const char*text,int mode,const char*detail) {
    pp_dispose(&prepared);struct pp_plan p={0};int budget=0;struct pr_reply reply={0};struct prp_projection*projection=NULL;int rc=-1;
    struct lx06_match_result hit;int branch;char initial[300];
    if(strlen(detail)>256)return -1;snprintf(initial,sizeof(initial),"检查%s%s",*detail?"资料":"",detail);
    if(rs_pattern(&source,*detail?"检查资料{detail}":"检查",initial,&hit,&branch))return -1;
    memset(&original_hit,0,sizeof(original_hit));original_hit.owner=7;original_hit.epoch=11;
    original_hit.match=hit;original_hit.match.index=0;strcpy(original_hit.script,source.saved.name);strcpy(original_hit.source,"local");
    strcpy(p.script,source.saved.name);strcpy(p.app,"example");strcpy(p.op,"inspect");p.branch=branch;
    p.fields=p.args=1;strcpy(p.field[0].name,"names");p.field[0].completion=1;
    strcpy(p.arg[0].key,"members");p.arg[0].field=0;p.arg[0].required=1;
    const xz_json_doc*d=&source.saved.schema->doc;int map=xz_json_object_get(d,source.binding_token,"map");
    int first=d->tokens[map].first_child,target=xz_json_object_get(d,first,"target");
    if(xz_json_object_get(d,target,"item_field")<0) {
        p.fields=3;p.args=2;
        strcpy(p.field[1].name,"name");p.field[1].completion=1;
        strcpy(p.field[2].name,"detail");p.field[2].completion=1;p.field[2].captured=!!*detail;
        strcpy(p.arg[0].key,"name");p.arg[0].field=1;p.arg[0].required=1;
        strcpy(p.arg[1].key,"detail");p.arg[1].field=2;
    }
    if(pp_start_rows(&prepared,&p,&original_hit,branch,a09_current,a09_validate,&source,path,"members_binding","names")||prepared.state!=PP_NEEDS_REPLY)goto done;
    memset(&a09_record,0,sizeof(a09_record));int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)goto done;
    int loaded=decl_read_fd(fd,&a09_record.cfg);close(fd);
    if(loaded||decl_compile_entry_channels(&a09_record.cfg,&a09_record.table))goto done;
    rec_defaults(&a09_record.settings);a09_record.settings.model_enabled=0;
    if(mode==1)a09_record.settings.regex_enabled=0;
    projection=prp_open(&prepared,NULL,0,a09_resolve,&source,NULL,NULL);if(!projection)goto done;
    struct lx06_listen_asr asr={.open=a09_asr_open,.close=a09_asr_close,.poll=a09_asr_poll,.readers=a09_asr_count};
    if(prp_begin(projection,&reply,&budget,a09_prompt,NULL,&asr,0,0,100)||budget!=1||a09_readers!=1)goto done;
    if(prp_begin(projection,&reply,&budget,a09_prompt,NULL,&asr,0,0,100)!=-1)goto done;
    a09_final=mode==2?NULL:text;rc=pr_poll(&reply,mode==2?6000:201);a09_final=NULL;
    if(rc==1){struct rs_values rows;if(pp_rows_view(&prepared,&rows)||!rs_json(&rows,output))rc=-1;}
done:pr_dispose(&reply);prp_close(projection);if(a09_readers)rc=-1;return rc;
}
int a09_reply(const char*path,const char*text,int mode) {return a09_reply_with_detail(path,text,mode,"");}
#endif

int a09_read(const char *path) {
    struct ext_schema *s=calloc(1,sizeof(*s));
    if(!s)return -2;
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    int rc=fd<0?-2:ext_read(fd,s);
    if(fd>=0)close(fd);
    free(s);return rc;
}
int a09_request(const char *path,const char *request) {
    struct ext_schema *s=calloc(1,sizeof(*s));char action[33];
    if(!s)return -2;
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    int rc=fd<0?-2:ext_read(fd,s);
    if(fd>=0)close(fd);
    if(rc==1){int dir=settings_dir(0);char raw[SETTINGS_CAP+1];const char*name=strrchr(path,'/');name=name?name+1:path;
        rc=ext_settings_load(s,dir,name,raw)<0?-1:ext_request(s,request,action);if(dir>=0)close(dir);}
    free(s);return rc;
}
#ifdef A09_ROSTER_SANITIZER
int main(int argc,char**argv) {
    if(argc!=2||a09_source_open(argv[1]))return 2;
    int ok=a09_select("示例成员甲")==RS_READY&&a09_select("示例成员甲,")==RS_INVALID&&
        a09_prepare(argv[1],"给示例成员乙和示例成员甲检查","",1)==PP_READY&&a09_export()==-1&&
        a09_prepare(argv[1],"给示例未知甲和示例未知乙检查","",1)==-1&&a09_state()==PP_FAILED;
    a09_source_close();if(!ok)return 1;
    puts("original roster/store/preparation sanitizer checks passed");return 0;
}
#endif
