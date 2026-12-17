/* Test-only C -> JS projection; no HTTP registration or product JSON. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UNINSTALL_REPORT_FIXTURE)
#error "uninstall view serialization is fixture-only"
#endif
const char *delete_view_report_json(void) {
    static char text[512];
    if(!response_observation.owner_called||uninstall_report_active) return NULL;
    struct uninstall_report_summary s=uninstall_report_describe(&uninstall_report_last);
    int n=snprintf(text,sizeof(text),
        "{\"fixture_only\":true,\"operation\":\"uninstall\","
        "\"complete\":%s,\"changed\":%s,\"sync_uncertain\":%s,"
        "\"cleanup_warning\":%s,\"needs_reread\":%s,"
        "\"cleanup_attempted\":%s,\"cleanup_result\":%d}",
        s.complete?"true":"false",s.changed?"true":"false",
        s.sync_uncertain?"true":"false",s.cleanup_warning?"true":"false",
        s.needs_reread?"true":"false",
        uninstall_report_last.cleanup_attempted?"true":"false",uninstall_report_last.cleanup_result);
    return n>0&&(size_t)n<sizeof(text)?text:NULL;
}
#ifndef WEB_UNINSTALL_VIEW_NO_MAIN
int main(void) {
    uc_first_init();if(u_write(SESSFILE,"offline-session-a\n",0600)) return 1;
    int before=u_fdcount(),cases=0;
    for(int round=0;round<20;round++) {
        int maximum=0,ignored=0;
        for(int mode=0;mode<10;mode++) {
            int rc=guarded_cycle(mode,0,mode?&ignored:&maximum);if(rc) return rc;
            const char *json=delete_view_report_json();
            if(!json||strlen(json)>=512||!strstr(json,"\"operation\":\"uninstall\"")||
               !strstr(json,uninstall_report_last.owner_complete?"\"complete\":true":"\"complete\":false")||
               uninstall_report_active||u_fdcount()!=before) return 71;
            cases++;
        }
        for(int fault=1;fault<=maximum;fault++) {
            int rc=guarded_cycle(0,fault,&ignored);if(rc) return rc;
            const char *json=delete_view_report_json();
            struct uninstall_report_summary s=uninstall_report_describe(&uninstall_report_last);
            if(!json||!strstr(json,s.sync_uncertain?"\"sync_uncertain\":true":"\"sync_uncertain\":false")||
               !strstr(json,s.needs_reread?"\"needs_reread\":true":"\"needs_reread\":false")||
               uninstall_report_active||u_fdcount()!=before) return 72;
            cases++;
        }
        response_init();
        if(delete_view_report_json()||u_fdcount()!=before) return 73;
    }
    printf("uninstall view rounds=20 cases=%d fd_stable=1\n",cases);return 0;
}
#endif
