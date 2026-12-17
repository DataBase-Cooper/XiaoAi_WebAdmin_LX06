/* T21/T24 HOST FIXTURE ONLY. Original preflight -> existing request/writer.
 * Include candidate definition before generated preflight; adapter after it.
 * No HTTP registration, complete upload owner, optional run or new parser.
 * External preflight hooks and mandatory locked review belong to the owner. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "upload adapter is fixture-only"
#endif
#ifndef WEB_UPLOAD_IMPLEMENTATION
struct web_upload_candidate {
    char name[65];
    const unsigned char *data;
    size_t length;
    int run_requested;
    unsigned run_flags,marker_flags;
    long data_free_kb;
};
struct web_upload_outcome {
    char name[65]; /* fixed preflight identity; never borrow multipart bytes */
#ifdef LX06_UPLOAD_REPORT_FIXTURE
    struct upload_report_trace report; /* observations only, not credentials */
#endif
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    struct web_upload_commit commit;
#endif
    int start_status,writer_status,managed_result;
    int run_requested;
    unsigned run_flags,marker_flags;
    long data_free_kb;
    size_t uploaded_length;
};
#ifdef LX06_UPLOAD_PLAN_FIXTURE
/* Private, request-bound original plan. Defined by ctl-web-upload-plan.inc;
 * no plan exists when the explicit host experiment is disabled. */
static int web_upload_plan_begin(const struct web_upload_candidate *,const unsigned char *);
static void web_upload_plan_end(void);
#endif
#else
static int upload_preparing;
/* 0 = preflight accepted and existing request adapter called. Read all three
 * outcome statuses independently; no product success response is generated.
 * -1 = invalid/preflight/copy refusal, output and request-start untouched.
 * Original 400/409/507 diagnostics are emitted only by the original preflight.
 * Begin/auth/connection lifetime remain the caller's responsibility.
 *
 * Borrowed head/body/query must remain immutable during preflight hooks.
 * Once parsed, snapshot ONLY the candidate bytes before request dependencies
 * can run. Existing writer normalizes and re-audits those exact bytes; no raw
 * span/pointer escapes. Clear the private copy before freeing, including ELF.
 * run_requested/flags are a PLAN only: no keeper/script/resident work occurs.
 * Complete original legacy/running/keeper checks must be supplied by the
 * mandatory owner review before accepting a managed replacement. */
int web_upload_request_run(struct ctl_http_request *request,int fd,
        const char *head,const char *body,size_t length,const char *query,
        web_writer_review review,void *review_ctx,struct web_upload_outcome *out) {
    if(upload_preparing||!request||!head||!body||!review||!out) return -1;
    struct web_upload_candidate candidate={0};
    struct web_upload_outcome result={.start_status=CTL_REQUEST_CONTROL,
        .writer_status=777,.managed_result=777};
    upload_preparing=1;
    int rc=-1;
    unsigned char *snapshot=NULL;
#ifdef LX06_UPLOAD_PLAN_FIXTURE
    int plan_started=0;
#endif
    if(upload_original_prepare(fd,head,body,length,query,&candidate)) goto done;
    snapshot=malloc(candidate.length);
    if(!snapshot) goto done;
    memcpy(snapshot,candidate.data,candidate.length);
    result.run_requested=candidate.run_requested;
    strcpy(result.name,candidate.name);
    result.run_flags=candidate.run_flags; result.marker_flags=candidate.marker_flags;
    result.data_free_kb=candidate.data_free_kb; result.uploaded_length=candidate.length;
#ifdef LX06_UPLOAD_PLAN_FIXTURE
    if(web_upload_plan_begin(&candidate,snapshot)) goto done;
    plan_started=1;
#endif
#ifdef LX06_UPLOAD_DIRECTORIES_FIXTURE
    result.start_status=web_upload_directories_request_run(request,1,candidate.name,snapshot,candidate.length,
#else
    result.start_status=web_writer_request_run(request,1,candidate.name,snapshot,candidate.length,
#endif
        review,review_ctx,&result.writer_status,&result.managed_result);
#ifdef LX06_UPLOAD_POSTRUN_FIXTURE
    result.commit=web_upload_last_commit;
#endif
    *out=result; rc=0;
done:
#ifdef LX06_UPLOAD_PLAN_FIXTURE
    if(plan_started) web_upload_plan_end();
#endif
    if(snapshot) {
        volatile unsigned char *p=snapshot;
        for(size_t i=0;i<candidate.length;i++) p[i]=0;
        free(snapshot);
    }
    upload_preparing=0;
    return rc;
}
#endif
