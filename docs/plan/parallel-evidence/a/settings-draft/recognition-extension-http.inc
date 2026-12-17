/* HOST ONLY extension consumer. Included by the existing HTTP fixture.
 * The original route and original action validation run on the borrowed body.
 * Only the explicitly adapted pre-keeper seam enters the SAME native owner.
 * Never execute arbitrary action scripts, helpers or keeper jobs here. */
#ifndef LX06_RECOGNITION_EXTENSION_HTTP_FIXTURE
#error "extension HTTP is fixture-only"
#endif
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wmisleading-indentation"
#include "app-extension.h"
#pragma GCC diagnostic pop
#define lk_now_ms ea_unused_keeper_now
#include "keeper_client.h"
#undef lk_now_ms
#define APPPERSIST "/fixture-unavailable"
#define APP_RUN_ROOT 1
#ifdef LX06_TOKEN_ENTRY_FIXTURE
/* The original schema response's copy flag; fixture has no script markers. */
#define APP_COPY_CODES (1U << 22)
#endif
static int ea_script=-1,ea_status,ea_calls,ea_validations,ea_backend;
static int ea_allowed=1,ea_busy,ea_running;
static int ea_guard_active;
static char ea_name[65];
static char *ea_output;
static size_t ea_capacity;
static struct lk_reply keeper_cached;
static int ea_no_backend(void) {ea_backend++;abort();}
static int lx06_scripts_allowed(void) {return ea_allowed;}
static int deploy_lock_active(char *holder,size_t n) {(void)holder;(void)n;return ea_busy;}
static int ext_running(const char *name) {(void)name;return ea_running;}
static int ext_schema_load(const char *name,struct ext_schema *s) {
    return ea_script<0||strcmp(name,ea_name)?0:ext_read(ea_script,s);
}
static int ext_dir_open(const char *name,int create,char *path,size_t n) {
    (void)name;(void)path;(void)n;if(create) {ea_backend++;abort();}return -1;
}
static void ea_capture_error(int fd,int code,const char *title,const char *body) {
    (void)fd;(void)title;(void)body;
    if(ea_status) {ea_backend++;abort();}
    ea_status=code;
    snprintf(ea_output,ea_capacity,"{\"fixture_validation_refused\":true}");
}
static void ea_capture_json(int fd,const char *body) {
#ifdef LX06_TOKEN_ENTRY_FIXTURE
    (void)fd;
    size_t n=strlen(body);
    if(ea_status||n>=ea_capacity) {ea_backend++;abort();}
    memcpy(ea_output,body,n+1);ea_status=200;
#else
    (void)fd;(void)body;ea_backend++;abort();
#endif
}
static void ea_capture_app_error(int fd,int code,const char *message) {
    ea_capture_error(fd,code,"",message);
}
static void ea_validated_save(int fd,const char *name,const char *action,const char *body) {
    ea_validations++;
    if(strcmp(name,ea_name)||
#ifdef LX06_TOKEN_ENTRY_FIXTURE
       (strcmp(action,"save")&&strcmp(action,"entry_load")&&strcmp(action,"entry_review")&&
        strcmp(action,"entry_readback")&&strcmp(action,"entry_adopt")&&strcmp(action,"entry_encode"))
#else
       strcmp(action,"fixture_save")
#endif
       ) {
        ea_capture_app_error(fd,403,"");return;
    }
    ea_guard_active=1;
    if(ctl_http_request_gate(jh_request)) return;
    ea_calls++;
    if(!jh_service(2,body,strlen(body),ea_output,ea_capacity,NULL)) ea_status=200;
}
#ifdef LX06_INTERACTIVE_FLOW_FIXTURE
/* Same original authenticated HTTP borrow, now handed to the saved-object
 * consumer. It may not start a keeper job or accept client proof fields. */
static void uf_validated_action(int fd,const char *name,const char *action,const char *body) {
    ea_validations++;
    if(strcmp(name,ea_name)||strncmp(action,"flow_",5)){ea_capture_app_error(fd,403,"");return;}
    ea_guard_active=1;if(ctl_http_request_gate(jh_request))return;
    ea_calls++;
    if(!jh_service(2,body,strlen(body),ea_output,ea_capacity,NULL))ea_status=200;
}
#endif
/* Legacy backend is retained for source comparison, but every operation is
 * unavailable. Reaching it fails the test; there is no second saving writer. */
#define ext_cache_load(...) 0
#define ext_reap_idle(...) (ea_backend++,abort())
#define ext_job(...) (ea_backend++,abort())
#define app_atomic(...) (-1)
#define ext_save_state(...) (-1)
#define app_file_marker_flags(...) 0
#define lk_call(...) ea_no_backend()
#define keeper_status_read(...) 0
#define ext_cache_handoff(...) (-1)
#define app_open_file(...) (-1)
#define keeper_invalidate(...) (ea_backend++,abort())
#define app_http_error ea_capture_app_error
#define send_json ea_capture_json
#include "extension-action.generated.h"
#undef app_http_error
#undef send_json
#undef ext_cache_load
#undef ext_reap_idle
#undef ext_job
#undef app_atomic
#undef ext_save_state
#undef app_file_marker_flags
#undef lk_call
#undef keeper_status_read
#undef ext_cache_handoff
#undef app_open_file
#undef keeper_invalidate
static void http_unavailable(void) {ea_capture_app_error(0,503,"");}
#define send_err ea_capture_error
#define send_json ea_capture_json
#define WEB_EXTENSION_HTTP_ROUTE
#include "web-joint-http.generated.h"
#undef WEB_EXTENSION_HTTP_ROUTE
#undef send_json
#undef send_err
static int ea_transport_service(int operation,const char *body,size_t length,
        char *output,size_t capacity,void *context) {
    ea_status=0;ea_guard_active=0;ea_output=output;ea_capacity=capacity;
    if(operation!=2) {
        int rc=jh_service(operation,body,length,output,capacity,context);
        ea_output=NULL;ea_capacity=0;return rc;
    }
    if(!capacity||!body||memchr(body,0,length)) {
        ea_output=NULL;ea_capacity=0;return -1;
    }
    http_original_route(jh_connection);
    /* Original route's log context points into its own stack. No late log
     * borrows those locals or any private Cookie/body after it returns. */
    req_ctx_ip=req_ctx_method=req_ctx_path=NULL;
    /* Keep runtime facts gated through joint_http_run's final disclosure
     * check. The owning route retires this flag after the borrow returns. */
    ea_output=NULL;ea_capacity=0;
    return ea_status&&output[0]?0:-1;
}
static void ea_send_projection(int fd,const char *body) {
    if(ea_status&&ea_status!=200)
        response_original_send_err(fd,ea_status,"Fixture Validation Refused",body);
    else response_original_send_json(fd,body);
}
int ea_configure(int fd,const char *name) {
    if(web_conn_dispatching||fd<0||!name||!app_name_safe(name)) return -1;
    struct stat st;
    if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_nlink!=1) return -1;
    int held=fcntl(fd,F_DUPFD_CLOEXEC,3);if(held<0)return -1;
    if(ea_script>=0) close(ea_script);
    ea_script=held;strcpy(ea_name,name);
    ea_status=ea_calls=ea_validations=ea_backend=ea_busy=ea_running=ea_guard_active=0;ea_allowed=1;return 0;
}
void ea_end(void) {
    if(web_conn_dispatching) return;
    if(ea_script>=0) close(ea_script);
    ea_script=-1;memset(ea_name,0,sizeof(ea_name));
}
void ea_flags(int allowed,int busy,int running) {ea_allowed=allowed;ea_busy=busy;ea_running=running;}
int ea_value(int key) {
    switch(key) {case 0:return ea_calls;case 1:return ea_validations;
    case 2:return ea_backend;default:return ea_status;}
}
