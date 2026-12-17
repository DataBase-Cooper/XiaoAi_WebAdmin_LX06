/* A-05/A-06: synchronous HOST FIXTURE ONLY, no product route or schema.
 * Include after original HTTP helpers/response sender and connection adapter.
 * The host supplies an exclusively borrowed editor session gate, operation,
 * service callback and absolute deadline. No parser/store/retry lives here.
 * Keep connection, session, callback and editor alive until return. */
#ifndef LX06_RECOGNITION_JOINT_HTTP_FIXTURE
#error "recognition joint HTTP is fixture-only"
#endif
/* Existing consumers retain 32KiB. A complete-target HOST consumer may opt in
 * to a larger projection loan; request/record limits and product routes do not
 * change. capacity excludes the one separately allocated NUL byte. */
#ifndef JOINT_HTTP_OUTPUT
#define JOINT_HTTP_OUTPUT 32768
#endif
#if JOINT_HTTP_OUTPUT < 1 || JOINT_HTTP_OUTPUT > 524288
#error "host HTTP projection budget outside 1..512KiB"
#endif
typedef int (*joint_http_service)(int,const char *,size_t,char *,size_t,void *);
struct joint_http_result {
    int entered,service_result,projection_withheld,response_attempted;
};
/* An isolated original-handler consumer may retain its captured status.
 * Default extraction/behavior is unchanged. This is not a product response API. */
#ifndef JOINT_HTTP_SEND_PROJECTION
#define JOINT_HTTP_SEND_PROJECTION(fd,output) response_original_send_json(fd,output)
#endif
static int joint_http_run(conn_t *c,struct ctl_http_request *request,
        struct web_session_gate *editor,const struct timespec *deadline,
        ctl_request_clock clock,void *clock_ctx,int operation,
        joint_http_service service,void *context,struct joint_http_result *result) {
    if(!c||!request||!editor||!deadline||!service||!result||operation<0||operation>4||
       !c->buf||!c->have_head||c->bodywant<0||c->bodywant>8192||
       c->head_end>c->buflen||(size_t)c->bodywant>c->buflen-c->head_end)
        return CTL_REQUEST_CONTROL;
    /* Use exactly the original Cookie parser and original session DB. An
     * independently valid login cannot borrow another editor's handles. */
    char cookie[512],token[128];
    const char *header=hdr_get(c->buf,"Cookie",cookie,sizeof(cookie));
    int authenticated=editor->active&&!editor->refused&&
        !sess_token_from_cookie(header,token,sizeof(token))&&
        !strcmp(editor->cookie+5,token)&&sess_ok(header);
    web_session_gate_erase(cookie,sizeof(cookie));
    web_session_gate_erase(token,sizeof(token));
    if(!authenticated) return CTL_REQUEST_DEPENDENCY;
    char *output=calloc(1,JOINT_HTTP_OUTPUT+1);
    if(!output) return CTL_REQUEST_CONTROL;
    int rc=web_conn_borrow_begin(c,request,deadline,clock,clock_ctx,
                                web_session_gate_current,editor);
    if(rc) { free(output);return rc; }
    *result=(struct joint_http_result){0,-1,0,0};
    rc=ctl_http_request_start(request);
    if(!rc) rc=ctl_http_request_gate(request);
    if(!rc) {
        result->entered=1;
        result->service_result=service(operation,c->buf+c->head_end,(size_t)c->bodywant,
                                       output,JOINT_HTTP_OUTPUT,context);
        /* This last gate controls disclosure ONLY. A committed native result
         * is never rewritten as a refusal/rollback by cancellation afterward.
         * Failed/lost responses confer no replay permission. */
        result->projection_withheld=ctl_http_request_gate(request)!=0;
    }
    ctl_http_request_finish(request);
    result->response_attempted=1;
    if(result->entered&&!result->service_result&&!result->projection_withheld&&
       output[0]&&strnlen(output,JOINT_HTTP_OUTPUT+1)<=JOINT_HTTP_OUTPUT)
        JOINT_HTTP_SEND_PROJECTION(c->fd,output);
    else
        response_original_send_err(c->fd,503,"Service Unavailable",
                                   "{\"fixture_result_unavailable\":true}");
    /* Sender has no reliable delivery receipt. Never send a second response,
     * retry an edit, repair a binding, or infer adoption from socket writes. */
    web_session_gate_erase(output,JOINT_HTTP_OUTPUT+1);free(output);
    web_conn_borrow_end(c,request);
    return rc;
}
