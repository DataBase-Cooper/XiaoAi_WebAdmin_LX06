/* Opt-in synchronous HOST FIXTURE. Reuse original marker operations and the
 * uninstall identity guards mechanically, without another deployment lock.
 * Include after generated original writers, before ctl-web-writer.inc. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UPLOAD_MARKER_FIXTURE)
#error "upload marker is fixture-only"
#endif
struct upload_marker_state { int marker; struct stat marker_stat; };
struct upload_marker_call {
    const char *name,*paths[3];
    int dirs[3];
    struct ctl_store_root *roots[3];
    struct upload_marker_state *paths_state;
    ctl_owner_gate gate;
    void *gate_ctx;
};
/* Generated source renames only marker fields; anchor keeps directory names. */
static struct upload_marker_call *upload_marker_active;
static int upload_marker_last_release_refused;
static int upload_marker_checkpoint(void);
#include "web-upload-marker.generated.h"
static int upload_marker_checkpoint(void) {
    struct upload_marker_call *c=upload_marker_active;
    if(!c) { errno=ESTALE;return -1; }
    for(unsigned pass=0;pass<2;pass++) {
        if(ctl_store_root_current(c->roots[2],c->dirs[2])||
           (c->paths_state->marker>=0&&(upload_marker_marker_current(c)||upload_marker_marker_text(c)))) {
            errno=ESTALE;return -1;
        }
        if(!pass&&c->gate&&c->gate(c->gate_ctx)) { errno=ECANCELED;return -1; }
    }
    return 0;
}
static int upload_marker_gate(void *ctx) {
    return ctx!=upload_marker_active?-1:upload_marker_checkpoint();
}
static int upload_marker_create(int dir,const char *name,int flags,mode_t mode) {
    struct upload_marker_call *c=upload_marker_active;
    if(!c||upload_marker_checkpoint()) return -1;
    /* Original take may have created metadata. Revalidate the preexisting
     * ancestor, then pin this complete configured path before O_EXCL. */
    struct ctl_store_root *root=ctl_path_root_open(WEB_META_DIR,dir);
    int fd=root?fcntl(dir,F_DUPFD_CLOEXEC,0):-1;
    if(!root||fd<0||upload_marker_checkpoint()) {
        ctl_path_root_release(root);if(fd>=0) close(fd);return -1;
    }
    ctl_path_root_release(c->roots[2]);close(c->dirs[2]);
    c->roots[2]=root;c->dirs[2]=fd;
    return upload_marker_original_create(dir,name,flags,mode);
}
static int upload_marker_begin(struct upload_marker_call *c,struct upload_marker_state *state,
        const char *name,ctl_owner_gate gate,void *ctx) {
    if(upload_marker_active) return -1;
    *c=(struct upload_marker_call){.name=name,.paths={NULL,NULL,WEB_META_DIR},
        .dirs={-1,-1,-1},.paths_state=state,.gate=gate,.gate_ctx=ctx};
    *state=(struct upload_marker_state){.marker=-1};
    upload_marker_last_release_refused=0;upload_marker_active=c;
    return upload_marker_anchor(c,2)||upload_marker_checkpoint()?-1:0;
}
static void upload_marker_end(struct upload_marker_call *c) {
    int saved=errno;
    ctl_path_root_release(c->roots[2]);
    if(c->dirs[2]>=0) close(c->dirs[2]);
    if(c->paths_state->marker>=0) close(c->paths_state->marker);
    upload_marker_active=NULL;errno=saved;
}
