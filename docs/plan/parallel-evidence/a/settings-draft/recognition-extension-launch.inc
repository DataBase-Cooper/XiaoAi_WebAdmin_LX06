/* A-05 HOST ONLY. Borrowed, unsubmitted original keeper START request.
 * Include after recognition-extension-state.inc. No keeper RPC, UID handoff,
 * input publication or execution. Serialize callers; do not retain views. */
#ifndef LX06_RECOGNITION_EXTENSION_LAUNCH_FIXTURE
#error "extension launch preparation is fixture-only"
#endif
#include "extension-launch.generated.h"
struct rec_extension_launch {
    const struct rec_extension_state *state;
    const struct lk_request *request;
    int (*current)(const struct rec_extension_launch *);
};
typedef int (*rec_extension_launch_observer)(const struct rec_extension_launch *,void *);
struct rec_extension_launch_receipt {
    int prepared,entered,observer_result,current_failed,close_failed;
};
struct rec_extension_launch_call {
    rec_extension_launch_observer observe;
    void *ctx;
    struct rec_extension_launch_receipt *receipt;
};
struct rxl_work {
    struct rec_extension_launch view;
    struct rec_extension_launch_receipt receipt;
    struct lk_request canonical,exposed;
    struct stat script_stat;
    unsigned char header[8192];
    char runner[512],directory[4096],script[256],path[128];
    size_t header_length;
    int script_fd,checking,failed;
    int identity_attempted; /* synchronous evidence rehearsal, never retry this launch */
};
static struct rxl_work *rxl_active;
static int rxl_current(const struct rec_extension_launch *);
static int rxl_arguments(const char *runner,const char *path,const char *script,
        const char *name,const char *action) {
    /* Original local arrays: runner[512] readlink(...,511) rejects n>=511;
     * path[128], script[256], name[65], action[33]. No truncated argv is valid. */
    const char *strings[]={runner,path,script,name,action};
    const size_t limits[]={511,128,256,65,33};
    for(unsigned i=0;i<5;i++) {
        if(!strings[i]||!strings[i][0]||strnlen(strings[i],limits[i])>=limits[i]||
           (i<3&&strings[i][0]!='/')) return -1;
    }
    return 0;
}
static int rxl_link(const char *path,char *out,size_t capacity) {
    ssize_t n=readlink(path,out,capacity-1);
    if(n<=0||(size_t)n>=capacity-1) return -1;
    out[n]=0;return out[0]=='/'?0:-1;
}
static int rxl_directory(int fd,char *out,size_t capacity) {
    char proc[80];snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
    return rxl_link(proc,out,capacity);
}
static int rxl_paths(struct rxl_work *w) {
    char directory[4096],runner[512];struct stat st;
    const struct rec_extension_handoff *request=w->view.state->input->request;
    int bad=rxl_directory(request->scripts,directory,sizeof(directory))||
        strcmp(directory,w->directory)||rxl_link("/proc/self/exe",runner,sizeof(runner))||
        strcmp(runner,w->runner)||strcmp(rxi_active->path,w->path)||
        fstat(w->script_fd,&st)||!ctl_same_stat(&st,&w->script_stat)||
        fstatat(request->scripts,request->name,&st,AT_SYMLINK_NOFOLLOW)||
        !ctl_same_stat(&st,&w->script_stat)||
        lstat(w->script,&st)||!ctl_same_stat(&st,&w->script_stat);
    rec_owner_wipe(directory,sizeof(directory));rec_owner_wipe(runner,sizeof(runner));
    return bad?-1:0;
}
static int rxl_guard(struct rxl_work *w) {
    if(w!=rxl_active||w->checking||w->failed) return -1;
    w->checking=1;
    int bad=!rxs_active||w->view.state!=&rxs_active->view||
        rxs_current(w->view.state)||w->view.request!=&w->exposed||
        w->view.current!=rxl_current||rxl_paths(w)||
        (w->receipt.prepared&&memcmp(&w->canonical,&w->exposed,sizeof(w->canonical)));
    w->checking=0;
    if(bad) {w->failed=1;w->receipt.current_failed=1;errno=ECANCELED;}
    return bad?-1:0;
}
static int rxl_current(const struct rec_extension_launch *view) {
    return !rxl_active||view!=&rxl_active->view?-1:rxl_guard(rxl_active);
}
static int rec_extension_launch_consume(const struct rec_extension_state *state,void *ctx) {
    struct rec_extension_launch_call *call=ctx;
    /* Compare active identities before following any untrusted view pointers. */
    if(rxl_active||!call||!call->observe||!call->receipt||!rxs_active||
       state!=&rxs_active->view||rxs_current(state)) return -1;
    struct rxl_work *w=calloc(1,sizeof(*w));if(!w) return -1;
    w->script_fd=-1;w->receipt.observer_result=-1;
    w->view=(struct rec_extension_launch){state,&w->exposed,rxl_current};
    const struct rec_extension_handoff *request=state->input->request;
    int rc=-1;char job[40];
    /* Keep the original h_extension_action buffer limits. Refuse, never truncate.
     * Select the SAME retained source directory instead of reopening APPPERSIST. */
    if(strlen(rxi_active->path)>=sizeof(w->path)||
       rxl_directory(request->scripts,w->directory,sizeof(w->directory))||
       rxl_link("/proc/self/exe",w->runner,sizeof(w->runner))) goto done;
    strcpy(w->path,rxi_active->path);
    int length=snprintf(w->script,sizeof(w->script),"%s/%s",w->directory,request->name);
    if(length<0||(size_t)length>=sizeof(w->script)) goto done;
    w->script_fd=ctl_script_open(request->scripts,request->name,&w->script_stat);
    if(w->script_fd<0) goto done;
    w->header_length=(uintmax_t)w->script_stat.st_size>sizeof(w->header)?
        sizeof(w->header):(size_t)w->script_stat.st_size;
    rxl_active=w;
    if(rxl_guard(w)||ctl_pread_exact(w->script_fd,(char *)w->header,w->header_length,0)||
       rxl_guard(w)) goto done;
    unsigned markers=rxl_original_markers(w->header,w->header_length);
    rec_owner_wipe(w->header,sizeof(w->header));
    ext_job(request->name,job);
    if(rxl_arguments(w->runner,w->path,w->script,request->name,request->action)) goto done;
    rxl_original_request(request->name,job,w->runner,w->path,w->script,
        request->action,markers,&w->canonical);
    memcpy(&w->exposed,&w->canonical,sizeof(w->exposed));w->receipt.prepared=1;
    if(rxl_guard(w)) goto done;
    w->receipt.entered=1;
    w->receipt.observer_result=call->observe(&w->view,call->ctx);
    int current=rxl_guard(w);
    rc=w->receipt.observer_result||current?-1:0;
done:
    if(w->script_fd>=0&&close(w->script_fd)) {w->receipt.close_failed=1;rc=-1;}
    rxl_active=NULL;*call->receipt=w->receipt;
    rec_owner_wipe(job,sizeof(job));rec_owner_wipe(w,sizeof(*w));free(w);return rc;
}
