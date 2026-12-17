/* T21/T24 opt-in HOST FIXTURE ONLY. No product handler registration.
 * Reuse ctl_path_root and original bounded tree/marker implementations.
 * Single synchronous owner. Final syscall races with uncooperative writers
 * remain possible; an identity refusal never removes an unknown marker. */
#if !defined(LX06_SETTINGS_DRAFT_FIXTURE) || !defined(LX06_UNINSTALL_PATHS_FIXTURE)
#error "uninstall path guards are fixture-only"
#endif
struct uninstall_optional_root {
    int fd,absent;
    struct ctl_store_root *root;
    char leaf[256];
};
struct uninstall_tree_frame {
    int parent,absent;
    struct stat parent_stat,node;
    char name[256];
};
struct uninstall_path_scope {
    struct uninstall_optional_root roots[3];
    struct uninstall_tree_frame frames[17];
    unsigned depth;
    int marker;
    struct stat marker_stat;
};
static int uninstall_paths_last_release_refused;
static int uninstall_paths_same(const struct stat *a,const struct stat *b) {
    return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_mode==b->st_mode&&
           a->st_uid==b->st_uid&&a->st_gid==b->st_gid;
}
static int uninstall_paths_optional_current(const struct uninstall_optional_root *r) {
    if(r->fd<0||ctl_store_root_current(r->root,r->fd)) return -1;
    if(r->absent) {
        struct stat st;
        if(!fstatat(r->fd,r->leaf,&st,AT_SYMLINK_NOFOLLOW)||errno!=ENOENT) return -1;
    }
    return 0;
}
static int uninstall_paths_optional_open(struct uninstall_optional_root *r,const char *path,mode_t mode) {
    r->fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    const char *pin=path;
    char parent[4096];
    if(r->fd<0) {
        if(errno!=ENOENT||strlen(path)>=sizeof(parent)) return -1;
        strcpy(parent,path);
        char *slash=strrchr(parent,'/');
        if(!slash||!slash[1]||strlen(slash+1)>=sizeof(r->leaf)) return -1;
        strcpy(r->leaf,slash+1);
        if(slash==parent) slash[1]=0; else *slash=0;
        r->fd=open(parent,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(r->fd<0) return -1;
        r->absent=1; pin=parent;
    } else {
        struct stat st;
        if(fstat(r->fd,&st)||st.st_uid!=getuid()||(st.st_mode&0777)!=mode) return -1;
    }
    r->root=ctl_path_root_open(pin,r->fd);
    return !r->root||uninstall_paths_optional_current(r)? -1:0;
}
static int uninstall_paths_marker_current(struct web_uninstall_call *c) {
    struct uninstall_path_scope *s=c->paths;
    struct stat opened,named;
    return !s||s->marker<0||ctl_store_root_current(c->roots[2],c->dirs[2])||
           fstat(s->marker,&opened)||!uninstall_paths_same(&opened,&s->marker_stat)||
           opened.st_nlink!=1||
           fstatat(c->dirs[2],".deploy.lock",&named,AT_SYMLINK_NOFOLLOW)||
           !uninstall_paths_same(&opened,&named)? -1:0;
}
static int uninstall_paths_marker_text(struct web_uninstall_call *c) {
    char actual[80],expected[80];
    int n=snprintf(expected,sizeof(expected),"%s\n",c->name);
    /* The captured original fd is O_WRONLY. Open a separate read reference,
     * verify it names that inode, and leave the original offset/flags alone. */
    int fd=openat(c->dirs[2],".deploy.lock",O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(fd<0) return -1;
    struct stat st;
    if(fstat(fd,&st)||!uninstall_paths_same(&st,&c->paths->marker_stat)||st.st_nlink!=1) {
        close(fd);return -1;
    }
    ssize_t got=read(fd,actual,sizeof(actual));
    close(fd);
    return n<0||got!=n||memcmp(actual,expected,(size_t)n)? -1:0;
}
static int uninstall_paths_current(struct web_uninstall_call *c) {
    if(!c->paths) return -1;
    for(size_t i=0;i<3;i++) if(uninstall_paths_optional_current(&c->paths->roots[i])) return -1;
    if(c->paths->marker>=0&&(uninstall_paths_marker_current(c)||uninstall_paths_marker_text(c))) return -1;
    return 0;
}
static int uninstall_paths_open(struct web_uninstall_call *c) {
    c->paths=calloc(1,sizeof(*c->paths));
    if(!c->paths) return -1;
    c->paths->marker=-1;
    for(size_t i=0;i<3;i++) c->paths->roots[i].fd=-1;
    const char *paths[]={APPLOGDIR,LOGDIR,BKDIR};
    const mode_t modes[]={0755,0755,0700};
    for(size_t i=0;i<3;i++)
        if(uninstall_paths_optional_open(&c->paths->roots[i],paths[i],modes[i])) return -1;
    return 0;
}
static void uninstall_paths_close(struct web_uninstall_call *c) {
    if(!c->paths) return;
    for(size_t i=0;i<3;i++) {
        ctl_path_root_release(c->paths->roots[i].root);
        if(c->paths->roots[i].fd>=0) close(c->paths->roots[i].fd);
    }
    if(c->paths->marker>=0) close(c->paths->marker);
    free(c->paths); c->paths=NULL;
}
static int uninstall_paths_dir(const char *path,mode_t mode,int create) {
    if(create||uninstall_checkpoint()) { errno=ESTALE;return -1; }
    const char *paths[]={APPLOGDIR,LOGDIR,BKDIR};
    const mode_t modes[]={0755,0755,0700};
    for(size_t i=0;i<3;i++) if(!strcmp(path,paths[i])&&mode==modes[i]) {
        struct uninstall_optional_root *r=&uninstall_active->paths->roots[i];
        if(r->absent) { errno=ENOENT;return -1; }
        int fd=app_trusted_dir(path,mode,0);
        if(fd<0) return -1;
        if(ctl_store_root_current(r->root,fd)||uninstall_checkpoint()) {
            close(fd);errno=ESTALE;return -1;
        }
        return fd;
    }
    errno=EINVAL;return -1;
}
/* Validate every named directory still connecting the borrowed recursive fd
 * to BKDIR. Legitimate content/nlink/mtime changes do not break identity. */
static int uninstall_paths_frames_current(struct uninstall_path_scope *s) {
    for(unsigned i=0;i<s->depth;i++) {
        struct uninstall_tree_frame *f=&s->frames[i];
        struct stat p,n;
        if(fstat(f->parent,&p)||!uninstall_paths_same(&p,&f->parent_stat)) return -1;
        if(i&&!uninstall_paths_same(&p,&s->frames[i-1].node)) return -1;
        int rc=fstatat(f->parent,f->name,&n,AT_SYMLINK_NOFOLLOW);
        if(f->absent) { if(!rc||errno!=ENOENT) return -1; }
        else if(rc||!uninstall_paths_same(&n,&f->node)) return -1;
    }
    return 0;
}
static int uninstall_paths_tree(int parent,const char *name,unsigned depth,unsigned *count) {
    if(uninstall_checkpoint()) return -1;
    struct uninstall_path_scope *s=uninstall_active->paths;
    if(depth!=s->depth) { errno=EINVAL;return -1; }
    if(depth>16) return uninstall_original_tree(parent,name,depth,count);
    if(uninstall_paths_frames_current(s)) { errno=ESTALE;return -1; }
    struct uninstall_tree_frame *f=&s->frames[s->depth];
    if(!name||!name[0]||strchr(name,'/')||!strcmp(name,".")||!strcmp(name,"..")||strlen(name)>=sizeof(f->name)) {
        errno=EINVAL;return -1;
    }
    memset(f,0,sizeof(*f));f->parent=parent;strcpy(f->name,name);
    if(fstat(parent,&f->parent_stat)) return -1;
    if(!depth&&ctl_store_root_current(s->roots[2].root,parent)) { errno=ESTALE;return -1; }
    if(fstatat(parent,name,&f->node,AT_SYMLINK_NOFOLLOW)) {
        if(errno!=ENOENT) return -1;
        f->absent=1;
    }
    s->depth++;
    int rc;
    if(uninstall_paths_frames_current(s)) { errno=ESTALE;rc=-1; }
    else rc=uninstall_original_tree(parent,name,depth,count);
    s->depth--;
    return rc;
}
static int uninstall_paths_unlinkat(int dir,const char *name,int flags) {
    struct uninstall_path_scope *s=uninstall_active->paths;
    if(s->depth) {
        struct uninstall_tree_frame *f=&s->frames[s->depth-1];
        if(dir!=f->parent||strcmp(name,f->name)||uninstall_paths_frames_current(s)) {
            errno=ESTALE;return -1;
        }
    } else {
        int found=0;
        for(size_t i=0;i<2;i++) {
            struct uninstall_optional_root *r=&s->roots[i];
            if(!r->absent&&!ctl_store_root_current(r->root,dir)) found=1;
        }
        if(!found||flags) { errno=ESTALE;return -1; }
    }
    return unlinkat(dir,name,flags);
}
static int uninstall_paths_marker_create(int dir,const char *name,int flags,mode_t mode) {
    struct web_uninstall_call *c=uninstall_active;
    if(!c||!c->paths||c->paths->marker>=0||strcmp(name,".deploy.lock")||
       uninstall_checkpoint()||ctl_store_root_current(c->roots[2],dir)) { errno=ESTALE;return -1; }
    int fd=openat(dir,name,flags,mode);
    if(fd<0) return -1;
    c->paths->marker=fcntl(fd,F_DUPFD_CLOEXEC,0);
    if(c->paths->marker<0||fstat(fd,&c->paths->marker_stat)) {
        /* Failed capture is not ownership. Preserve the unknown node. */
        uninstall_paths_last_release_refused=1;close(fd);return -1;
    }
    return fd;
}
/* Cleanup is allowed after cancellation, but only through the pinned root
 * and the exact inode captured at creation. Never unlink by holder text. */
static int uninstall_paths_marker_remove(int dir,const char *name,int flags) {
    struct web_uninstall_call *c=uninstall_active;
    if(!c||strcmp(name,".deploy.lock")||flags||uninstall_paths_marker_current(c)||
       ctl_store_root_current(c->roots[2],dir)) {
        uninstall_paths_last_release_refused=1;errno=ESTALE;return -1;
    }
    int rc=unlinkat(dir,name,flags);
#ifdef LX06_UNINSTALL_REPORT_FIXTURE
    rc=uninstall_report_unlinked(rc,0);
#endif
    if(rc) uninstall_paths_last_release_refused=1;
    else { close(c->paths->marker);c->paths->marker=-1; }
    return rc;
}
static void uninstall_paths_deploy_release(const char *name) {
    if(uninstall_paths_marker_current(uninstall_active)||uninstall_paths_marker_text(uninstall_active)) {
        uninstall_paths_last_release_refused=1;return;
    }
    deploy_lock_release(name); /* Original content check and best-effort fsync. */
    if(uninstall_active->paths->marker>=0) uninstall_paths_last_release_refused=1;
}
