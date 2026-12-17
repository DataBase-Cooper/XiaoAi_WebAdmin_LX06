/* Private original preparation -> caps consumer adapter. No transport,
 * parser, protocol field or permission model is introduced. The original
 * ext writer quotes strings and the original B parser checks raw scalars.
 * Callers serialize use and supply disjoint plan/value/scratch/output storage.
 * These JSON helpers prepare data only; current live caps admit execution. */
#ifndef LX06_PARAMETER_SCALAR_CAPS_DRAFT_INC
#define LX06_PARAMETER_SCALAR_CAPS_DRAFT_INC
#include "caps.h"
#include "parameter-preparation.h"
static int pp_scalar_json(const struct pp_values *v,int envelope,char *out,size_t cap,br_json *scratch) {
    if(scratch)memset(scratch,0,sizeof(*scratch));
    if(!v||!out||!scratch||!cap||cap>LX06_BRIDGE_PAYLOAD_MAX+1||v->count>PP_ARGS||
       (envelope&&(!pp_text(v->app,sizeof(v->app),0)||!pp_text(v->op,sizeof(v->op),0)||
        v->missing_fields||v->missing_args)))return -1;
    char *tmp=calloc(1,cap);if(!tmp)return -1;size_t used=0;int rc=-1;
    if(envelope&&(!ext_buf(tmp,cap,&used,"{\"app\":",7)||!ext_quote(tmp,cap,&used,v->app)||
       !ext_buf(tmp,cap,&used,",\"op\":",6)||!ext_quote(tmp,cap,&used,v->op)||
       !ext_buf(tmp,cap,&used,",\"params\":",10)))goto done;
    if(!ext_buf(tmp,cap,&used,"{",1))goto done;
    for(size_t i=0;i<v->count;i++) {
        const struct decl_expr_param *p=&v->params[i];int type=v->scalar_types[i];
        if(!pp_text(p->key,sizeof(p->key),0)||!pp_text(p->value,sizeof(p->value),0)||
           type<PP_SCALAR_UNDECLARED||type>PP_SCALAR_BOOL)goto done;
        for(size_t j=0;j<i;j++)if(!strcmp(p->key,v->params[j].key))goto done;
        if((i&&!ext_buf(tmp,cap,&used,",",1))||!ext_quote(tmp,cap,&used,p->key)||
           !ext_buf(tmp,cap,&used,":",1))goto done;
        if(type==PP_SCALAR_UNDECLARED||type==PP_SCALAR_STRING) {
            if(!ext_quote(tmp,cap,&used,p->value))goto done;
        } else {
            if(br_json_parse(scratch,p->value,strlen(p->value))!=1)goto done;
            int kind=br_json_kind(scratch,1);
            if(type==PP_SCALAR_INT?kind!=BR_J_INT:(kind!=BR_J_TRUE&&kind!=BR_J_FALSE))goto done;
            if(!ext_buf(tmp,cap,&used,p->value,strlen(p->value)))goto done;
        }
    }
    if(!ext_buf(tmp,cap,&used,envelope?"}}":"}",envelope?2:1))goto done;
    memcpy(out,tmp,used+1);rc=0;
done:memset(scratch,0,sizeof(*scratch));memset(tmp,0,cap);free(tmp);return rc;
}
static int pp_scalar_params_json(const struct pp_values *v,char *out,size_t cap,br_json *scratch) {
    return pp_scalar_json(v,0,out,cap,scratch);
}
static int pp_scalar_operation_json(const struct pp_values *v,char *out,size_t cap,br_json *scratch) {
    return pp_scalar_json(v,1,out,cap,scratch);
}
/* Original prepared sink calls this only after pp_export's source/epoch/once
 * checks. The original live caps API remains the sole typed OP admission.
 * Output and plan remain untouched on failure; scratch is always erased. */
static int pp_scalar_caps_operation(const br_caps *live,uint64_t epoch,const struct pp_values *v,
        char *out,size_t cap,br_json *scratch,br_caps_plan *plan) {
    if(scratch)memset(scratch,0,sizeof(*scratch));
    if(!live||!v||!out||!scratch||!plan||!cap||cap>LX06_BRIDGE_PAYLOAD_MAX+1)return -1;
    char *tmp=calloc(1,cap);if(!tmp)return -1;int rc=-1;
    if(!pp_scalar_operation_json(v,tmp,cap,scratch)&&
       br_caps_operation(live,epoch,tmp,strlen(tmp),scratch,plan)==BR_CAPS_OK) {
        memcpy(out,tmp,strlen(tmp)+1);rc=0;
    }
    memset(scratch,0,sizeof(*scratch));memset(tmp,0,cap);free(tmp);return rc;
}
/* Validate one declared default against its exact mapped target. The other
 * already mapped arguments borrow this SAME snapshot's original declarations
 * only to satisfy save_bindings' required-coverage contract. This proves the
 * concrete default value, never the script's whole mapped schema or runtime
 * authority. The original owner must still perform its full-plan review. */
static int pp_scalar_caps_default(const br_json *snapshot,const struct pp_plan *p,size_t argument,
        const char *raw,int type) {
    if(!snapshot||!p||argument>=p->args||p->args>PP_ARGS||!raw||
       !pp_text(p->app,sizeof(p->app),0)||!pp_text(p->op,sizeof(p->op),0))return -1;
    int required;
    if(br_caps_save_required(snapshot,p->app,p->op,p->arg[argument].key,&required)!=BR_CAPS_OK)return -1;
    unsigned apps=br_json_field(snapshot,1,"apps"),app=0,op=0;
    for(unsigned a=br_json_child(snapshot,apps);a&&a<br_json_next(snapshot,apps);a=br_json_next(snapshot,a))
        if(br_json_is(snapshot,br_json_field(snapshot,a,"app"),p->app)){app=a;break;}
    unsigned ops=br_json_field(snapshot,app,"ops");
    for(unsigned o=br_json_child(snapshot,ops);o&&o<br_json_next(snapshot,ops);o=br_json_next(snapshot,o))
        if(br_json_is(snapshot,br_json_field(snapshot,o,"name"),p->op)){op=o;break;}
    unsigned declarations=br_json_field(snapshot,op,"params");if(!declarations)return -1;
    br_json *scratch=calloc(1,sizeof(*scratch));struct pp_values *value=calloc(1,sizeof(*value));
    char *params=calloc(1,LX06_BRIDGE_PAYLOAD_MAX+1),*json=calloc(1,LX06_BRIDGE_PAYLOAD_MAX+1);
    int rc=-1;size_t used=0;const size_t cap=LX06_BRIDGE_PAYLOAD_MAX+1;
    if(!scratch||!value||!params||!json||!pp_text(raw,sizeof(value->params[0].value),0))goto done;
    value->count=1;value->scalar_types[0]=type;
    if(!pp_text(p->arg[argument].key,sizeof(value->params[0].key),0))goto done;
    strcpy(value->params[0].key,p->arg[argument].key);strcpy(value->params[0].value,raw);
    if(pp_scalar_params_json(value,params,cap,scratch)||
       !ext_buf(json,cap,&used,"{\"app\":",7)||!ext_quote(json,cap,&used,p->app)||
       !ext_buf(json,cap,&used,",\"op\":",6)||!ext_quote(json,cap,&used,p->op)||
       !ext_buf(json,cap,&used,",\"params\":",10)||!ext_buf(json,cap,&used,params,strlen(params))||
       !ext_buf(json,cap,&used,",\"schema\":{",11))goto done;
    size_t count=0;
    for(size_t a=0;a<p->args;a++)if(a!=argument) {
        if(!pp_text(p->arg[a].key,sizeof(p->arg[a].key),0))goto done;
        unsigned declaration=br_json_field(snapshot,declarations,p->arg[a].key);
        if(br_json_kind(snapshot,declaration)!=BR_J_OBJECT)goto done;
        br_text schema=br_json_text(snapshot,declaration);
        if((count++&&!ext_buf(json,cap,&used,",",1))||!ext_quote(json,cap,&used,p->arg[a].key)||
           !ext_buf(json,cap,&used,":",1)||!ext_buf(json,cap,&used,(const char *)schema.data,schema.length))goto done;
    }
    if(!ext_buf(json,cap,&used,"}}",2))goto done;
    rc=br_caps_save_bindings(snapshot,json,used,scratch)==BR_CAPS_OK?0:-1;
done:
    if(scratch){memset(scratch,0,sizeof(*scratch));free(scratch);}
    if(value){memset(value,0,sizeof(*value));free(value);}
    if(params){memset(params,0,cap);free(params);}if(json){memset(json,0,cap);free(json);}return rc;
}

#endif
