/* Private preparation -> original OPEN consumer adapter. The caller invokes
 * this only from the original once-only, current-source PP sink. It supplies
 * its live bridge owner, command identity and requested audio policy. This
 * helper neither starts a transport nor registers production permission. */
#ifndef LX06_PARAMETER_OPEN_DRAFT_INC
#define LX06_PARAMETER_OPEN_DRAFT_INC
#include "parameter-scalar-caps.inc"
#include "operation.h"
static int pp_scalar_open_prepare(br_operation *operation,uint64_t epoch,uint64_t now,
        const struct wt1_dispatch *delivery,const struct pp_values *values,
        const char *command,unsigned audio,br_json *scratch,void *wire,size_t capacity,size_t *written) {
    if(!operation||!delivery||!values||!command||!scratch||!wire||!written||
       delivery->consumed!=1||!delivery->owner||!delivery->epoch||audio>7||
       !pp_text(delivery->script,sizeof(delivery->script),0)||
       !pp_text(delivery->source,sizeof(delivery->source),0)||
       (strcmp(delivery->source,"local")&&strcmp(delivery->source,"official"))||
       !pp_text(delivery->text,sizeof(delivery->text),0)||
       !pp_text(values->app,sizeof(values->app),0)||!pp_text(values->op,sizeof(values->op),0)||
       values->missing_fields||values->missing_args||strnlen(command,38)!=36)return -1;
    char *request=calloc(1,LX06_BRIDGE_PAYLOAD_MAX+1),*params=calloc(1,LX06_BRIDGE_PAYLOAD_MAX+1);
    if(!request||!params){free(request);free(params);return -1;}
    int rc=-1;size_t used=0;const size_t limit=LX06_BRIDGE_PAYLOAD_MAX+1;
    char action[sizeof(values->app)+sizeof(values->op)],number[32];
    int n=snprintf(action,sizeof(action),"%s.%s",values->app,values->op);
    if(n<0||(size_t)n>=sizeof(action)||pp_scalar_params_json(values,params,limit,scratch))goto done;
    n=snprintf(number,sizeof(number),"%llu",(unsigned long long)epoch);
    if(n<0||(size_t)n>=sizeof(number))goto done;
    if(!ext_buf(request,limit,&used,"{\"action\":",10)||!ext_quote(request,limit,&used,action)||
       !ext_buf(request,limit,&used,",\"epoch\":",9)||!ext_buf(request,limit,&used,number,(size_t)n)||
       !ext_buf(request,limit,&used,",\"command_id\":",14)||!ext_quote(request,limit,&used,command)||
       !ext_buf(request,limit,&used,",\"script_id\":",13)||!ext_quote(request,limit,&used,delivery->script)||
       !ext_buf(request,limit,&used,",\"wake_source\":",15)||!ext_quote(request,limit,&used,delivery->source)||
       !ext_buf(request,limit,&used,",\"wake_text\":",13)||!ext_quote(request,limit,&used,delivery->text)||
       !ext_buf(request,limit,&used,",\"params\":",10)||!ext_buf(request,limit,&used,params,strlen(params))||
       !ext_buf(request,limit,&used,",\"set\":{},\"audio\":{",19))goto done;
    static const char *const keys[]={"mic","speaker","ring"};
    for(unsigned i=0;i<3;i++)if((i&&!ext_buf(request,limit,&used,",",1))||
        !ext_quote(request,limit,&used,keys[i])||!ext_buf(request,limit,&used,":",1)||
        !ext_quote(request,limit,&used,audio&(1u<<i)?"open":"close"))goto done;
    if(!ext_buf(request,limit,&used,"}}",2))goto done;
    rc=br_operation_prepare(operation,epoch,now,request,used,wire,capacity,written)==BR_OP_PREPARED?0:-1;
done:
    memset(request,0,limit);memset(params,0,limit);free(request);free(params);return rc;
}
#endif
