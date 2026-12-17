/* T21/T24 HOST FIXTURE ONLY. Include after original connections, borrowing
 * and upload preflight/request adapter. No production route registration. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "upload HTTP adapter is fixture-only"
#endif
typedef void (*web_upload_http_result)(int,int,const struct web_upload_outcome *,void *);
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
#include "ctl-web-upload-postrun.inc"
#endif
/* The callback observes the layered result AFTER original writer cleanup and
 * BEFORE retiring head/body/socket. It supplies host policy only; the upload
 * adapter never invents a product success response or starts optional run.
 * On refusal, out remains unchanged. Preflight diagnostics may already have
 * attempted a send: a sink must not treat failed delivery as no attempt.
 * This synchronous caller borrows immutable head/body/query through preflight.
 * Every successful borrow is finished, even when preflight never starts. */
static int web_conn_upload_run(conn_t *c,struct ctl_http_request *request,
        const struct timespec *deadline,ctl_request_clock clock,void *clock_ctx,
        ctl_request_dependency dependency,void *dependency_ctx,
        const char *head,const char *body,size_t length,const char *query,
        web_writer_review review,void *review_ctx,struct web_upload_outcome *out,
        web_upload_http_result result,void *result_ctx) {
    if(upload_preparing||web_active||!c||!request||!head||!body||!review||!out)
        return CTL_REQUEST_CONTROL;
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    if(upload_post_receipt) return CTL_REQUEST_CONTROL;
#endif
#ifdef LX06_UPLOAD_REPORT_FIXTURE
    if(upload_report_active) return CTL_REQUEST_CONTROL;
#endif
    int rc=web_conn_borrow_begin(c,request,deadline,clock,clock_ctx,dependency,dependency_ctx);
    if(rc) return rc;
#ifdef LX06_UPLOAD_REPORT_FIXTURE
    struct upload_report_scope report={.phase=-1};
    upload_report_active=&report;
    upload_marker_last_release_refused=0;
#endif
    rc=web_upload_request_run(request,c->fd,head,body,length,query,review,review_ctx,out);
#ifdef LX06_UPLOAD_REPORT_FIXTURE
    /* Freeze even partial state, then stop observing before any sink/lease
     * callback. An unsuccessful preflight must still leave out untouched. */
    report.trace.marker_refused=upload_marker_last_release_refused;
    upload_report_active=NULL;
    if(!rc) out->report=report.trace;
#endif
    /* Preflight rejection leaves begin active. Finish before the sink, while
     * preserving the connection borrow until its last actual socket send. */
    ctl_http_request_finish(request);
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    /* Freeze before any sink/event can mutate its public observation. Even
     * an earlier successful borrow cannot supply this borrow's receipt. */
    struct upload_post_receipt receipt={.connection=c,.request=request,.source=out};
    if(!rc) { receipt.saved=*out;upload_post_receipt=&receipt; }
#endif
    if(result) { int saved=errno;result(c->fd,rc,rc?NULL:out,result_ctx);errno=saved; }
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    upload_post_receipt=NULL;
#endif
    web_conn_borrow_end(c,request);
    return rc;
}
