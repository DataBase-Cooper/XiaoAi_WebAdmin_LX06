/* Host fixture only: consume ORIGINAL sess_ok at existing request gates.
 * This scope owns only a private cookie snapshot, never a second session DB.
 * Include after original session helpers and ctl-request.h. */
#ifndef LX06_CTL_WEB_SESSION_DRAFT_INC
#define LX06_CTL_WEB_SESSION_DRAFT_INC
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "web session gate is fixture-only"
#endif
#include <errno.h>
struct web_session_gate {
    char cookie[133]; /* original got[128], plus "webd=" */
    ctl_request_dependency dependency;
    void *context;
    int active, checking, refused;
};
static void web_session_gate_erase(char *text,size_t size) {
    volatile char *p=text;
    for(size_t i=0;i<size;i++) p[i]=0;
}
static void web_session_gate_clear(struct web_session_gate *s) {
    web_session_gate_erase(s->cookie,sizeof(s->cookie));
    s->dependency=NULL;s->context=NULL;s->active=0;
}
static void web_session_gate_end(struct web_session_gate *s) {
    if(!s) return;
    /* Keep checking set during a callback: end/begin cannot reuse this scope
     * before that callback has unwound. Object memory must stay alive. */
    web_session_gate_clear(s);s->refused=1;
}
static int web_session_gate_authenticated(const struct web_session_gate *s) {
    /* Read-only dependency observation must not replace an original writer's
     * errno, including when the existing session file has disappeared. */
    int saved=errno,valid=sess_ok(s->cookie);errno=saved;return valid;
}
static int web_session_gate_begin(struct web_session_gate *s,const char *cookie,
        ctl_request_dependency dependency,void *context) {
    if(!s||s->active||s->checking) return -1;
    web_session_gate_clear(s);s->refused=1;
    /* Reuse the exact original parser, including its original capacity.
     * Do not broaden or repair cookie syntax in this adapter. */
    if(sess_token_from_cookie(cookie,s->cookie+5,128)) {
        web_session_gate_clear(s);return -1;
    }
    memcpy(s->cookie,"webd=",5);
    if(!web_session_gate_authenticated(s)) { web_session_gate_clear(s);return -1; }
    s->dependency=dependency;s->context=context;s->refused=0;s->active=1;
    return 0;
}
static int web_session_gate_current(void *context) {
    struct web_session_gate *s=context;
    if(!s) return -1;
    if(!s->active||s->refused||s->checking) {
        s->refused=1;return -1;
    }
    s->checking=1;
    int rc=web_session_gate_authenticated(s)?0:-1;
    if(!rc&&s->dependency) rc=s->dependency(s->context);
    /* A dependency may revoke the session, retire this scope, or recurse.
     * Original request_gate separately rechecks cancellation/deadline/fd. */
    if(!s->active||s->refused||!web_session_gate_authenticated(s)) rc=-1;
    s->checking=0;
    if(rc) { web_session_gate_end(s);return -1; }
    return 0;
}
#endif
