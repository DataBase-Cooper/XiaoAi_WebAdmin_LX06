/* A-05 HOST ONLY. Request-long script sources for the ORIGINAL uninstall.
 * Reuse ctl_catalog_names/capture/revision_open and the original writer lock.
 * No parser, writer, recovery, retirement, execution or new product fields. */
#ifndef LX06_EXTENSION_UNINSTALL_SCRIPTS_FIXTURE
#error "uninstall script sources are fixture-only"
#endif
#define RKS_BYTES (2u*1024u*1024u)
struct rks_copy { char name[65]; struct ctl_revision *revision; };
struct rks_work {
    struct rks_copy copies[2][CTL_CATALOG_COUNT];
    size_t counts[2],used;
    int ready;
};
static void rks_release(struct rkn_work *w) {
    if(!w||!w->scripts) return;
    struct rks_work *s=w->scripts;
    for(unsigned d=0;d<2;d++) for(size_t i=0;i<CTL_CATALOG_COUNT;i++)
        ctl_owner_release(s->copies[d][i].revision);
    rki_wipe(s,sizeof(*s));free(s);w->scripts=NULL;
}
static int rks_current(struct rkn_work *w) {
    struct rks_work *s=w?w->scripts:NULL;
    if(!s||!s->ready||w->failed||!w->scope||ctl_writer_current(w->scope)) return -1;
    for(unsigned d=0;d<2;d++) {
        char names[CTL_CATALOG_COUNT][65];size_t count;
        if(ctl_store_root_current(w->call->roots[d],w->call->dirs[d])||
           ctl_catalog_names(w->call->dirs[d],names,&count)||count!=s->counts[d]) return -1;
        for(size_t i=0;i<count;i++) {
            struct rks_copy *e=&s->copies[d][i];
            if(strcmp(e->name,names[i])) return -1;
            int fd=ctl_revision_open(w->call->dirs[d],e->name,e->revision);
            if(fd<0) return -1;
            close(fd);
        }
    }
    return 0;
}
static int rks_begin(struct rkn_work *w) {
    if(w->scripts) return rks_current(w); /* NEVER rebaseline a later phase. */
    struct rks_work *s=calloc(1,sizeof(*s));if(!s) return -1;
    w->scripts=s;size_t logical=0;
    for(unsigned d=0;d<2;d++) {
        char names[CTL_CATALOG_COUNT][65];
        if(ctl_store_root_current(w->call->roots[d],w->call->dirs[d])||
           ctl_catalog_names(w->call->dirs[d],names,&s->counts[d])) return -1;
        for(size_t i=0;i<s->counts[d];i++) {
            struct rks_copy *e=&s->copies[d][i];strcpy(e->name,names[i]);
            int duplicate=0;
            if(d) for(size_t j=0;j<s->counts[0];j++)
                if(!strcmp(e->name,s->copies[0][j].name)) duplicate=1;
            if(!duplicate&&++logical>CTL_CATALOG_COUNT) return -1;
            SETTINGS_STAT st;int fd=ctl_script_open(w->call->dirs[d],e->name,&st);
            if(fd<0) return -1;
            close(fd);
            if((uintmax_t)st.st_size>RKS_BYTES-s->used) return -1;
            e->revision=ctl_capture(w->call->dirs[d],e->name);
            if(!e->revision||e->revision->size>RKS_BYTES-s->used) return -1;
            s->used+=e->revision->size;
        }
    }
    s->ready=1;return rks_current(w);
}
/* Final source-only fence after each original writer's callback/gate chain.
 * Keep the original metadata/binding writer and its own identity checks.
 * This does not advance metadata/wake or add a post-commit cancellation. */
static int rks_commit_current(void) {
    struct rkn_work *w=rkn_active;
    /* No external owner/request/model calls after the original writer's
     * final temp/binding identity check. Those remain in its original guard. */
    if(!w||!w->view||w->call!=uninstall_active||rks_current(w)) {
        if(w) w->failed=1;
        errno=ECANCELED;return -1;
    }
    return 0;
}
/* Only original managed target unlink success + observed absence advances
 * that ONE copy. Peers and the other copy keep their original byte/inode
 * sources. An unsuccessful syscall never releases its expected revision.
 * Preserve a successful syscall return even if post-observation fails:
 * the sticky failure blocks subsequent stages without pretending no delete. */
static int rks_unlink(int dir,const char *name,int flags) {
    struct rkn_work *w=rkn_active;
    if(!w||!w->scripts||!w->scope||!web_active||web_active->scope!=w->scope||
       flags||rks_commit_current()) {errno=ECANCELED;return -1;}
    if(strcmp(name,w->call->name)) return unlinkat(dir,name,flags); /* original status cleanup */
    struct stat opened,held;
    if(fstat(dir,&opened)) return -1;
    int selected=-1;
    for(unsigned d=0;d<2;d++) {
        if(fstat(w->call->dirs[d],&held)) return -1;
        if(opened.st_dev==held.st_dev&&opened.st_ino==held.st_ino) selected=(int)d;
    }
    if(selected<0||w->call->finalizing||!w->call->remove_name||
       strcmp(w->call->remove_name,w->call->name)||!w->call->remove_dir||
       strcmp(w->call->remove_dir,selected?APPPERSIST:APPDIR)) {errno=ECANCELED;return -1;}
    struct rks_work *s=w->scripts;unsigned d=(unsigned)selected;
    size_t index=0;
    while(index<s->counts[d]&&strcmp(s->copies[d][index].name,name)) index++;
    int rc=unlinkat(dir,name,flags);
    if(!rc) {
        struct stat after;
        if(index==s->counts[d]||!fstatat(dir,name,&after,AT_SYMLINK_NOFOLLOW)||errno!=ENOENT) {
            w->failed=1;return rc;
        }
        s->used-=s->copies[d][index].revision->size;
        ctl_owner_release(s->copies[d][index].revision);
        for(size_t i=index+1;i<s->counts[d];i++) s->copies[d][i-1]=s->copies[d][i];
        memset(&s->copies[d][--s->counts[d]],0,sizeof(s->copies[d][0]));
    }
    return rc;
}
