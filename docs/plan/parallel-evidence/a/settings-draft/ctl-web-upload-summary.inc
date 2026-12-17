/* Private display policy only; no product HTTP schema or retry/execution.
 * Include after the existing upload and postrun types. No filesystem reread:
 * existence/stat cannot establish whether this request published a file. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_REPORT_FIXTURE)
#error "upload summary is fixture-only"
#endif
enum upload_report_run { UR_NO_RUN,UR_UNOBSERVED,UR_REFUSED,UR_SKIPPED,UR_FAILED,UR_PID_OBSERVED };
struct upload_report_view {
    int saved,changed,sync_uncertain,cleanup_needs_check,needs_reread,run_state;
    long pid;
    int run_status,run_refused,resident_attempted,resident_result;
    const char *message,*run_error;
};
static struct upload_report_view web_upload_report_view(const struct web_upload_outcome *out,
        const struct upload_post_result *post) {
    struct upload_report_view v={0};
    if(!out) { v.needs_reread=1;v.message="上传结果未取得，请核对当前状态";return v; }
    v.saved=!out->start_status&&!out->writer_status&&!out->managed_result;
    const struct upload_report_trace *t=&out->report;
    for(int i=UR_TMP;i<=UR_REMOVE;i++) {
        const struct upload_report_step *s=&t->steps[i];
        if(s->published||s->removed) v.changed=1;
        if((s->published||s->removed)&&(!s->parent_sync||s->sync_error)) v.sync_uncertain=1;
        if(s->scratch_error) v.cleanup_needs_check=1;
    }
    const struct upload_report_step *release=&t->steps[UR_RELEASE];
    const struct upload_report_step *take=&t->steps[UR_TAKE];
    if(t->steps[UR_REMOVE].returned&&t->steps[UR_REMOVE].result) v.cleanup_needs_check=1;
    /* Failed original take may unlink its just-created marker without a
     * subsequent parent sync. Do not describe that cleanup as durable. */
    if(take->result&&take->removed) v.cleanup_needs_check=1;
    v.cleanup_needs_check|=t->marker_refused||
        (take->returned&&!take->result&&
         (!release->removed||!release->parent_sync||release->sync_error));
    v.needs_reread=!v.saved||v.sync_uncertain||v.cleanup_needs_check;
    if(!v.saved) v.message=v.changed?"上传未完成；已发生文件变更，请核对当前状态":"上传未完成；尚未观察到受管文件提交";
    else if(v.cleanup_needs_check) v.message="保存已完成；清理结果待核对";
    else v.message="保存已完成";
    v.run_state=out->run_requested?UR_UNOBSERVED:UR_NO_RUN;
    if(out->run_requested&&post) {
        v.run_status=post->status;v.run_refused=post->refused;v.run_error=post->error;
        v.pid=post->pid;v.resident_attempted=post->resident_attempted;v.resident_result=post->resident_result;
        /* An observed pid survives cancellation/resident failure. It is not
         * proof of readiness, audio, resident registration or delivery. */
        if(post->pid>0) v.run_state=UR_PID_OBSERVED;
        else if(post->refused) v.run_state=UR_REFUSED;
        else if(post->status) v.run_state=UR_FAILED;
        else v.run_state=UR_SKIPPED;
    }
    return v;
}
