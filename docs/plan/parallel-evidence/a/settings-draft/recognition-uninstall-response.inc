/* A-05/A-06 HOST ONLY. Consume the existing joint owner observations after
 * cleanup, while its original connection borrow is still held. No product
 * route/schema, mutation, retry, persistence or delivery receipt. */
#if !defined(LX06_RECOGNITION_UNINSTALL_RESPONSE_FIXTURE) || !defined(LX06_RECOGNITION_UNINSTALL_BINDING_HTTP_FIXTURE) || !defined(LX06_UNINSTALL_REPORT_FIXTURE)
#error "joint uninstall response is fixture-only"
#endif
struct rec_uninstall_response {
    int attempted,withheld;
};
/* No caller text, names, errno, paths, credentials or raw binding bytes. The
 * original report remains the authority for owner completion and cleanup.
 * A requirement is known only after the final (sixth) wake review. */
static int rec_uninstall_response_json(char *out,size_t size,int rc,
        const struct web_uninstall_http_observation *o,
        const struct rec_uninstall_binding_receipt *b,
        const struct uninstall_report_trace *trace) {
    if(!out||!size||!o||!b||!trace||!o->owner_called||
       rc==CTL_REQUEST_CONTROL||rc==CTL_REQUEST_USED||uninstall_report_active)
        return -1;
    struct uninstall_report_summary s=uninstall_report_describe(trace);
    int complete=s.complete&&o->handler_returned&&!rc&&!o->settings_sync_failed&&
        b->snapshots==6&&!b->release_failed&&
        (!b->required||(b->attempted&&b->renamed&&!b->binding_result&&!b->sync_result));
    int uncertain=s.sync_uncertain||o->settings_sync_failed||
        (b->renamed&&(b->binding_result||b->sync_result));
    int warning=s.cleanup_warning||o->marker_release_refused||b->release_failed;
    int reread=!complete||uncertain||warning;
    int n=snprintf(out,size,
        "{\"fixture_only\":true,\"operation\":\"uninstall_binding\","
        "\"complete\":%s,\"changed\":%s,\"sync_uncertain\":%s,"
        "\"cleanup_warning\":%s,\"needs_reread\":%s,"
        "\"cleanup_attempted\":%s,\"cleanup_result\":%d,"
        "\"request_result\":%d,\"handler_returned\":%s,"
        "\"settings_removed\":%s,\"settings_sync_failed\":%s,"
        "\"binding_snapshots\":%d,\"binding_required\":%s,"
        "\"binding_attempted\":%s,\"binding_renamed\":%s,"
        "\"binding_result\":%d,\"binding_sync_result\":%d,\"binding_release_failed\":%s}",
        complete?"true":"false",(s.changed||b->renamed)?"true":"false",
        uncertain?"true":"false",warning?"true":"false",reread?"true":"false",
        trace->cleanup_attempted?"true":"false",trace->cleanup_result,rc,
        o->handler_returned?"true":"false",o->settings_removed?"true":"false",
        o->settings_sync_failed?"true":"false",b->snapshots,b->required?"true":"false",
        b->attempted?"true":"false",b->renamed?"true":"false",
        b->binding_result,b->sync_result,b->release_failed?"true":"false");
    return n>0&&(size_t)n<size?complete:-1;
}
/* disclosure is a separately owned read-only response scope; NEVER call a
 * finished ctl_http_request's callbacks. Revocation suppresses disclosure,
 * and cannot rewrite the already observed mutation. Mark before callbacks
 * so reentry cannot send a second response. The sender has void return. */
static int rec_uninstall_response_send(int fd,int rc,
        const struct web_uninstall_http_observation *o,
        const struct rec_uninstall_binding_receipt *b,
        const struct uninstall_report_trace *trace,
        ctl_request_dependency disclosure,void *context,struct rec_uninstall_response *result) {
    if(fd<0||!o||!b||!trace||!disclosure||!result||result->attempted) return -1;
    char text[1024]={0};
    int complete=-1;
    result->attempted=1;
    result->withheld=disclosure(context)!=0;
    if(!result->withheld) {
        complete=rec_uninstall_response_json(text,sizeof(text),rc,o,b,trace);
        if(complete<0) result->withheld=1;
    }
    if(!result->withheld&&disclosure(context)) result->withheld=1;
    if(result->withheld)
        response_original_send_err(fd,503,"Service Unavailable","{\"fixture_result_unavailable\":true}");
    else if(complete)
        response_original_send_json(fd,text);
    else response_original_send_err(fd,503,"Service Unavailable",text);
    web_session_gate_erase(text,sizeof(text));
    return 0;
}
