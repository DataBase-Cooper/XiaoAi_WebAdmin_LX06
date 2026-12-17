/* Synthetic external owners only. No device RPC/script/bind/resident action. */
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "uninstall hooks are fixture-only"
#endif
#include <dirent.h>
#include <sys/socket.h>
#define lk_call uninstall_unused_original_lk_call
#include "keeper_client.h"
#undef lk_call
static struct lk_reply keeper_cached;
typedef void (*uninstall_test_event)(int);
static uninstall_test_event u_event;
static int u_ext_errno,u_keeper_errno,u_status_ok=1,u_jobs,u_cleanup,u_legacy;
static int u_status,u_syncs,u_fault,u_lock_errors;
static char u_response[1024];
static struct ctl_http_request u_request;
static struct ctl_http_slot u_slot;
static int u_tick(int stage) {
    /* Every EXTERNAL callback must run outside the original settings lock. */
    int d=cfg_store_open(0),f=d<0?-1:openat(d,".lock",O_WRONLY|O_CLOEXEC);
    if(f<0||flock(f,LOCK_EX|LOCK_NB)) u_lock_errors++;
    if(f>=0) close(f);
    if(d>=0) close(d);
    if(u_event) u_event(stage);
    return 0;
}
static int app_json_str(const char *body,const char *key,char *out,size_t cap) {
    /* Test shim: body is a validated name, not a product JSON parser. */
    (void)key;
    if(strlen(body)>=cap) return -1;
    strcpy(out,body); return 0;
}
static void send_json(int fd,const char *body) {
    (void)fd; u_status=200; snprintf(u_response,sizeof(u_response),"%s",body);
}
static void app_http_error(int fd,int status,const char *message) {
    (void)fd; (void)message; u_status=status; strcpy(u_response,"{}");
}
static int ext_forget(const char *name) {
    (void)name; u_tick(1); errno=u_ext_errno; return u_ext_errno?-1:0;
}
static int app_legacy(const char *name) { (void)name; u_tick(2); return u_legacy; }
static void keeper_invalidate(void) { u_tick(3); }
static int lk_call(const struct lk_request *q,struct lk_reply *r,int timeout) {
    (void)r;
    if(q->magic!=LK_MAGIC||q->action!=LK_FORGET||timeout!=500) abort();
    u_tick(4); errno=u_keeper_errno; return u_keeper_errno?-1:0;
}
static int keeper_status_read(int force) {
    if(force!=1) abort();
    u_tick(5); memset(&keeper_cached,0,sizeof(keeper_cached));
    keeper_cached.jobs=u_jobs;
    if(u_jobs) strcpy(keeper_cached.job[0].name,"uninstall.sh");
    return u_status_ok;
}
static int app_runlog_path(const char *name,char *out,size_t cap) {
    (void)name; u_tick(6); if(cap) *out=0; return 0;
}
static int app_declared_uninstall(const char *script) { (void)script; u_tick(7); return u_cleanup; }
static void ww_repair_missing_links(void) { u_tick(8); }
static void app_remove_linklog(const char *path) { (void)path; u_tick(9); }
static int resident_sync(const char *name,int on) { (void)name; (void)on; u_tick(10); return 0; }
#define LX06_OFFICIAL_BIND_PATH "/fixture/no-binding-is-ever-opened"
static int lx06_official_bind_read(char *out,size_t cap) {
    u_tick(11); snprintf(out,cap,"uninstall.sh"); return 1;
}
static int lx06_official_bind_clear_at(const char *path) { (void)path; u_tick(12); return 0; }
int __real_fsync(int);
int __wrap_fsync(int fd) {
    int rc=__real_fsync(fd);
    u_syncs++;
    if(u_event) u_event(1000+u_syncs);
    if(u_syncs==u_fault) { errno=EIO; return -1; }
    return rc;
}
