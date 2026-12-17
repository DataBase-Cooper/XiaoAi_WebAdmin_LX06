/* Opt-in HOST FIXTURE observations, never an execution credential or journal.
 * Included before generated writers. No extra I/O, allocation or callbacks.
 * Record only the return of the original operation, preserving rc and errno.
 * This single synchronous scope must end before the result sink runs. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_REPORT_FIXTURE)
#error "upload report is fixture-only"
#endif
enum upload_report_phase { UR_TAKE,UR_TMP,UR_PERSIST,UR_META,UR_REMOVE,UR_RELEASE,UR_PHASES };
struct upload_report_step {
    int entered,returned,result,error;
    int published,removed,absent;
    int file_sync,parent_sync,sync_error,scratch_error;
};
struct upload_report_trace {
    struct upload_report_step steps[UR_PHASES];
    int marker_refused;
};
struct upload_report_scope { struct upload_report_trace trace; int phase; };
static struct upload_report_scope *upload_report_active;
static int web_guarded_renameat(int,const char *,int,const char *);
static int web_guarded_unlinkat(int,const char *,int);
static struct upload_report_step *upload_report_step(void) {
    return upload_report_active&&upload_report_active->phase>=0&&upload_report_active->phase<UR_PHASES?
        &upload_report_active->trace.steps[upload_report_active->phase]:NULL;
}
static void upload_report_enter(int phase) {
    if(!upload_report_active) return;
    if(upload_report_active->phase!=-1||phase<0||phase>=UR_PHASES) abort();
    upload_report_active->phase=phase;
    upload_report_step()->entered++;
}
static int upload_report_leave(int rc) {
    int saved=errno;
    struct upload_report_step *s=upload_report_step();
    if(s) { s->returned++;s->result=rc;s->error=rc?saved:0;upload_report_active->phase=-1; }
    errno=saved;return rc;
}
static int upload_report_sync(int fd,int parent) {
    int rc=fsync(fd),saved=errno;
    struct upload_report_step *s=upload_report_step();
    if(s) {
        if(!rc) { if(parent) s->parent_sync++;else s->file_sync++; }
        else if(!s->sync_error) s->sync_error=saved;
    }
    errno=saved;return rc;
}
static int upload_report_rename(int a,const char *from,int b,const char *to) {
    int rc=web_guarded_renameat(a,from,b,to),saved=errno;
    struct upload_report_step *s=upload_report_step();
    if(s&&!rc) s->published++;
    errno=saved;return rc;
}
static int upload_report_unlink(int dir,const char *name,int flags,int guarded,int scratch) {
    int rc=guarded?web_guarded_unlinkat(dir,name,flags):unlinkat(dir,name,flags),saved=errno;
    struct upload_report_step *s=upload_report_step();
    if(s) {
        if(scratch) { if(rc&&saved!=ENOENT&&!s->scratch_error) s->scratch_error=saved; }
        else if(!rc) s->removed++;
        else if(saved==ENOENT) s->absent++;
    }
    errno=saved;return rc;
}
