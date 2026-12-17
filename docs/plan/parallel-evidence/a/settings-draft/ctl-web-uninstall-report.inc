/* Private synchronous observations of the original uninstall owner. No I/O,
 * allocation, lease, journal, retry or product response. Preserve errno.
 * Include before generated writers; opt-in requires existing path guards. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UNINSTALL_REPORT_FIXTURE) || !defined(LX06_UNINSTALL_PATHS_FIXTURE)
#error "uninstall report is fixture-only and requires path guards"
#endif
enum uninstall_report_phase {
    DR_TAKE,DR_TMP,DR_PERSIST,DR_LOG,DR_OLDLOG,DR_STATUS,DR_TREE,
    DR_SETTINGS,DR_META,DR_RELEASE,DR_CLEANUP,DR_PHASES
};
struct uninstall_report_step {
    int entered,returned,failed,error;
    int removed,absent,published,file_sync,parent_sync,sync_error,scratch_error;
};
struct uninstall_report_trace {
    struct uninstall_report_step steps[DR_PHASES];
    int owner_entered,owner_complete,request_result,marker_refused;
    int cleanup_attempted,cleanup_result;
};
struct uninstall_report_scope { struct uninstall_report_trace trace; int phase; };
static struct uninstall_report_scope *uninstall_report_active;
static struct uninstall_report_trace uninstall_report_last;
static struct uninstall_report_step *uninstall_report_step(void) {
    return uninstall_report_active&&uninstall_report_active->phase>=0&&uninstall_report_active->phase<DR_PHASES?
        &uninstall_report_active->trace.steps[uninstall_report_active->phase]:NULL;
}
static int uninstall_report_enter(int phase) {
    if(!uninstall_report_active) return -1;
    if(phase<0||phase>=DR_PHASES) abort();
    int previous=uninstall_report_active->phase;
    uninstall_report_active->phase=phase;uninstall_report_step()->entered++;
    return previous;
}
static int uninstall_report_leave(int previous,int rc) {
    int saved=errno;
    struct uninstall_report_step *s=uninstall_report_step();
    if(s) {
        s->returned++;
        if(rc) { s->failed++;if(!s->error) s->error=saved; }
        uninstall_report_active->phase=previous;
    }
    errno=saved;return rc;
}
static int uninstall_report_sync(int fd,int parent) {
    int rc=fsync(fd),saved=errno;
    struct uninstall_report_step *s=uninstall_report_step();
    if(s) {
        if(!rc) { if(parent) s->parent_sync++;else s->file_sync++; }
        else if(!s->sync_error) s->sync_error=saved;
    }
    errno=saved;return rc;
}
/* Called AFTER the exact original/guarded syscall, never instead of a guard. */
static int uninstall_report_unlinked(int rc,int scratch) {
    int saved=errno;
    struct uninstall_report_step *s=uninstall_report_step();
    if(s) {
        if(scratch) { if(rc&&saved!=ENOENT&&!s->scratch_error) s->scratch_error=saved; }
        else if(!rc) s->removed++;
        else if(saved==ENOENT) s->absent++;
    }
    errno=saved;return rc;
}
static int uninstall_report_renamed(int rc) {
    int saved=errno;
    struct uninstall_report_step *s=uninstall_report_step();
    if(s&&!rc) s->published++;
    errno=saved;return rc;
}
/* Pure private presentation. Original success and evidence uncertainty remain
 * separate. Tree parent directories and external hooks have no durability
 * receipt; root fsync alone cannot prove recursive durable absence. */
struct uninstall_report_summary {
    int complete,changed,sync_uncertain,cleanup_warning,needs_reread;
};
static struct uninstall_report_summary uninstall_report_describe(const struct uninstall_report_trace *t) {
    struct uninstall_report_summary s={.complete=t->owner_complete};
    for(int i=0;i<DR_PHASES;i++) {
        const struct uninstall_report_step *p=&t->steps[i];
        if(i!=DR_TAKE&&i!=DR_RELEASE&&(p->removed||p->published)) s.changed=1;
        if(p->sync_error) s.sync_uncertain=1;
        if(p->scratch_error) s.cleanup_warning=1;
    }
    if(t->steps[DR_TREE].removed) s.sync_uncertain=1;
    if(t->marker_refused||t->steps[DR_RELEASE].sync_error||
       t->steps[DR_TAKE].sync_error||
       (t->cleanup_attempted&&t->cleanup_result<0)) s.cleanup_warning=1;
    /* External callbacks may already have changed state even if no managed
     * file mutation was observed. Zero is never an assertion of no effects. */
    s.needs_reread=!s.complete||s.sync_uncertain||s.cleanup_warning;
    return s;
}
