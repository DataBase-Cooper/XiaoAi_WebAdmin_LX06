/* HOST ONLY. Full selected-script and named-root borrow around the ORIGINAL
 * helper. Same owner, same settings lock, no parser/writer/retirement service.
 * The caller still proves complete catalog and ALL live/unrecorded duties. */
#ifndef LX06_EXTENSION_HELPER_SOURCE_FIXTURE
#error "helper source integration is fixture-only"
#endif
#include "source-reader.generated.h"
struct rhd_dependencies {
    /* Trusted containing owner supplies canonical absolute paths, never HTTP
     * or script-declared paths. The selected script must be a direct child. */
    const char *scripts,*wake;
};
struct rhd_work {
    int dirs[3],failed,checking;
    struct ctl_store_root *roots[3];
    struct ctl_revision *script,*wake[3];
    char name[65];
    rhf_owner_check owner;
    void *ctx;
};
static const char *const rhd_wake_names[]={"wakeword.conf","official_xiaoai","official_bind"};
static const size_t rhd_wake_caps[]={8192,8192,79};
static struct rhd_work *rhd_active;
static int rhd_owner(int,int,const char *,void *);
static int rhd_revision(int dir,const char *name,const struct ctl_revision *r) {
    if(!r) {
        struct stat st;
        return fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT?0:-1;
    }
    int fd=ctl_revision_open(dir,name,r);if(fd<0) return -1;
    struct stat st;int bad=fstat(fd,&st)||st.st_gid!=r->stat.st_gid;
    if(close(fd)) bad=1;
    return bad?-1:0;
}
static int rhd_current(struct rhd_work *w,int dir,int lock,const char *name) {
    if(!w||w!=rhd_active||w->failed||!name||strcmp(name,w->name)||
       rhf_owner!=rhd_owner||rhf_owner_ctx!=w) return -1;
    for(int i=0;i<3;i++) if(ctl_store_root_current(w->roots[i],w->dirs[i])) return -1;
    struct stat held,borrowed;
    if(fstat(w->dirs[0],&held)||fstat(dir,&borrowed)||!ctl_store_identity(&held,&borrowed)||
       cfg_store_lock_valid(dir,lock)||rhd_revision(w->dirs[1],w->name,w->script)) return -1;
    for(int i=0;i<3;i++) if(rhd_revision(w->dirs[2],rhd_wake_names[i],w->wake[i])) return -1;
    return 0;
}
static int rhd_owner(int dir,int lock,const char *name,void *ctx) {
    struct rhd_work *w=rhd_active;
    if(!w||ctx!=w||w->checking||w->failed) {
        if(w) w->failed=1;
        return -1;
    }
    w->checking=1;
    int bad=rhd_current(w,dir,lock,name)||w->owner(dir,lock,name,w->ctx)||
            rhd_current(w,dir,lock,name)||w->failed;
    w->checking=0;
    if(bad) w->failed=1;
    return bad?-1:0;
}
static int rhd_mutating(int argc,char **argv) {
    if(argc<3||!argv||!argv[1]||!argv[2]) return 0;
    return !strcmp(argv[1],"save")||!strcmp(argv[1],"forget")||
        !strcmp(argv[1],"forget-options")||(!strcmp(argv[1],"run")&&argc>=4)||
        !strcmp(argv[1],"ctl-save")||!strcmp(argv[1],"ctl-restore");
}
/* Exact result of the original call: no post-commit check, retry or promotion
 * of uncertainty. Roots/snapshots are erased on every return. Exec retains
 * CLOEXEC on all borrowed readers. A failed borrow does not call the helper. */
static int rhd_call(int argc,char **argv,const struct rhd_dependencies *deps,
        int (*original)(int,char **),rhf_owner_check owner,void *ctx) {
    if(rhd_active) {rhd_active->failed=1;return 2;}
    if(!deps||!deps->scripts||!deps->wake||!original||!owner||
       owner==rhd_owner||!rhd_mutating(argc,argv)) return 2;
    size_t n=strlen(deps->scripts);
    const char *path=argv[2];
    if(!n||n>=4095||strncmp(path,deps->scripts,n)||path[n]!='/'||
       !settings_name(path+n+1)||strchr(path+n+1,'/')) return 2;
    struct rhd_work *w=calloc(1,sizeof(*w));if(!w) return 2;
    for(int i=0;i<3;i++) w->dirs[i]=-1;
    strcpy(w->name,path+n+1);w->owner=owner;w->ctx=ctx;
    rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
    int rc=2;
    /* Before original parsing, capture the whole executable, not its 8KiB
     * declaration prefix. No mkdir, lock creation, writer or invocation. */
    w->dirs[0]=cfg_store_open(0);
    w->dirs[1]=open(deps->scripts,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    w->dirs[2]=open(deps->wake,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    for(int i=0;i<3;i++) if(w->dirs[i]<0) goto done;
    w->roots[0]=ctl_store_root_open(w->dirs[0]);
    w->roots[1]=ctl_path_root_open(deps->scripts,w->dirs[1]);
    w->roots[2]=ctl_path_root_open(deps->wake,w->dirs[2]);
    for(int i=0;i<3;i++) if(!w->roots[i]) goto done;
    w->script=ctl_capture(w->dirs[1],w->name);if(!w->script) goto done;
    for(int i=0;i<3;i++) {
        struct stat st;
        if(fstatat(w->dirs[2],rhd_wake_names[i],&st,AT_SYMLINK_NOFOLLOW)) {
            if(errno==ENOENT) continue;
            goto done;
        }
        if(st.st_size<0||(uintmax_t)st.st_size>rhd_wake_caps[i]) goto done;
        w->wake[i]=ctl_capture(w->dirs[2],rhd_wake_names[i]);
        if(!w->wake[i]||w->wake[i]->size>rhd_wake_caps[i]) goto done;
    }
    rhd_active=w;rhf_owner=rhd_owner;rhf_owner_ctx=w;
    /* Existing rkm participants call this owner under their ORIGINAL lock,
     * including immediately before the original writer/unlink/exec. */
    rc=original(argc,argv);
done:
    rhf_owner=previous;rhf_owner_ctx=previous_ctx;rhd_active=NULL;
    ctl_owner_release(w->script);
    for(int i=0;i<3;i++) {
        ctl_owner_release(w->wake[i]);ctl_store_root_release(w->roots[i]);
        if(w->dirs[i]>=0) close(w->dirs[i]);
    }
    rki_wipe(w,sizeof(*w));free(w);return rc;
}
