/* A-06/A-11 HOST ONLY. Explicit create/replace of device-level binding.
 * Reuse the complete joint PREVIEW, original parser/audit/store/locks and
 * binding writer. No settings commit, runtime lease, route or second parser.
 * Serialized synchronous API. The caller retains loaded until close. */
#ifndef LX06_TARGET_OFFICIAL_BINDING_FIXTURE
#error "official binding management is fixture-only"
#endif
struct tob_review {
    struct wc_blob conf,official,binding;
    const struct rtv_snapshot *loaded;
    char name[65];
    int spent,binding_kind,kws_enabled;
};
struct tob_receipt { int attempted,renamed,uncertain; };
struct tob_operation {
    struct tob_review *review;
    struct rec_unbind_work *work;
    struct tob_receipt receipt;
    struct stat temporary;
    int committing,fd;
};
static struct tob_operation *tob_active;
void target_official_binding_close(struct tob_review *r) {
    if(!r) return;
    wc_blob_release(&r->conf);wc_blob_release(&r->official);wc_blob_release(&r->binding);
    rec_owner_wipe(r,sizeof(*r));free(r);
}
static int tob_copy(struct wc_blob *out,const struct wc_blob *in) {
    *out=*in;out->bytes=NULL;
    if(in->size) {
        out->bytes=malloc(in->size);
        if(!out->bytes) return -1;
        memcpy(out->bytes,in->bytes,in->size);
    }
    return 0;
}
static int tob_expected(struct tob_operation *op) {
    struct wake_review_source *wake=op->work->wake;int dir=wake->mutation->wake;
    return wc_blob_current(dir,"wakeword.conf",&op->review->conf)||
        wc_blob_current(dir,"official_xiaoai",&op->review->official)||
        wc_blob_current(dir,"official_bind",&op->review->binding)?-1:0;
}
/* No gate callback may free these objects; it may cancel its owner. All
 * dependencies, including preview-time wake bytes, are checked after it. */
static int tob_current(struct tob_operation *op) {
    return !op||!op->work||tob_expected(op)||
        ctl_writer_current(op->work->scope)||ctl_owner_guard(&op->work->owner)||
        tob_expected(op)?-1:0;
}
static int tob_temp_opened(int fd,const char *path) {
    struct tob_operation *op=tob_active;struct stat st,named;char expected[132];
    if(!op||!op->committing||!op->work||op->fd>=0) return -1;
    int dir=op->work->wake->mutation->wake;
    snprintf(expected,sizeof(expected),"/proc/self/fd/%d/official_bind.tmp",dir);
    if(strcmp(path,expected)||fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size||st.st_nlink!=1||
       fstatat(dir,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,&named)) return -1;
    op->fd=fcntl(fd,F_DUPFD_CLOEXEC,3);
    if(op->fd<0) {
        int saved=errno;
        if(!fstat(fd,&named)&&named.st_dev==st.st_dev&&named.st_ino==st.st_ino&&
           !fstatat(dir,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)&&
           S_ISREG(named.st_mode)&&named.st_dev==st.st_dev&&named.st_ino==st.st_ino)
            (void)unlinkat(dir,"official_bind.tmp",0);
        errno=saved;return -1;
    }
    op->temporary=st;return 0;
}
static int tob_temp_unlink(const char *path) {
    struct tob_operation *op=tob_active;struct stat st,named;char expected[132];
    if(!op||!op->work||op->fd<0) {errno=ESTALE;return -1;}
    int dir=op->work->wake->mutation->wake;
    snprintf(expected,sizeof(expected),"/proc/self/fd/%d/official_bind.tmp",dir);
    if(strcmp(path,expected)||fstat(op->fd,&st)||!S_ISREG(st.st_mode)||
       fstatat(dir,"official_bind.tmp",&named,AT_SYMLINK_NOFOLLOW)||!S_ISREG(named.st_mode)||
       st.st_dev!=named.st_dev||st.st_ino!=named.st_ino) {errno=ESTALE;return -1;}
    return unlinkat(dir,"official_bind.tmp",0);
}
/* Compare exact writer output, not binding grammar; the original reader owns
 * grammar. The retained FD prevents pathname replacement/inode reuse adoption. */
static int tob_payload(struct tob_operation *op,const char *name,struct stat *out) {
    struct stat st,named;char bytes[80],line[80];
    int n=snprintf(line,sizeof(line),"%s\n",op->review->name);
    int dir=op->work->wake->mutation->wake;
    if(n<1||n>=(int)sizeof(line)||fstat(op->fd,&st)||!S_ISREG(st.st_mode)||
       st.st_dev!=op->temporary.st_dev||st.st_ino!=op->temporary.st_ino||st.st_nlink!=1||
       st.st_mode!=op->temporary.st_mode||st.st_uid!=op->temporary.st_uid||
       st.st_gid!=op->temporary.st_gid||st.st_size!=n||
       pread(op->fd,bytes,sizeof(bytes),0)!=n||memcmp(bytes,line,(size_t)n)||
       fstatat(dir,name,&named,AT_SYMLINK_NOFOLLOW)||!ctl_same_stat(&st,&named)) return -1;
    *out=st;return 0;
}
static int tob_rename(const char *from,const char *to) {
    struct tob_operation *op=tob_active;char target[128],temporary[132];struct stat before,after;
    if(!op||!op->committing||op->fd<0) {errno=ECANCELED;return -1;}
    snprintf(target,sizeof(target),"/proc/self/fd/%d/official_bind",op->work->wake->mutation->wake);
    snprintf(temporary,sizeof(temporary),"%s.tmp",target);
    if(strcmp(from,temporary)||strcmp(to,target)||tob_payload(op,"official_bind.tmp",&before)||
       tob_current(op)||tob_payload(op,"official_bind.tmp",&after)||!ctl_same_stat(&before,&after)) {
        errno=ECANCELED;return -1;
    }
    int rc=rename(from,to);
    if(!rc) {
        op->receipt.renamed=1;
        if(tob_payload(op,"official_bind",&after)) op->receipt.uncertain=1;
    }
    return rc;
}
static int tob_observe(struct rec_unbind_work *work) {
    struct tob_operation *op=tob_active;
    if(!op||op->work) return -1;
    op->work=work;
    const char *marker=cfg_value(&work->owner.edit.defaults,"LX06-OFFICIALWAKEUP");
    if(!marker||strcmp(marker,"on")||work->recognition.effective.official_mode==REC_OFF||
       ctl_writer_current(work->scope)||ctl_owner_guard(&work->owner)) return -1;
    struct wake_review_source *wake=work->wake;
    if(!op->committing) {
        if(tob_copy(&op->review->conf,&wake->conf)||tob_copy(&op->review->official,&wake->official)||
           tob_copy(&op->review->binding,&wake->binding)) return -1;
        op->review->binding_kind=!wake->binding.present?REC_BIND_MISSING:!wake->binding_present?REC_BIND_EMPTY:
            !strcmp(wake->bound,work->owner.name)?REC_BIND_TARGET:REC_BIND_OTHER;
        op->review->kws_enabled=wake->official_enabled;
        return tob_current(op);
    }
    if(tob_current(op)) return -1;
    char path[128];snprintf(path,sizeof(path),"/proc/self/fd/%d/official_bind",wake->mutation->wake);
    op->receipt.attempted=1;
    int rc=tob_original_write_at(path,op->review->name);
    if(rc) return op->receipt.renamed?1:-1;
    struct stat st;
    /* No post-commit owner callback can turn a completed rename into a
     * no-write refusal. Readback observes; it never retries/repairs. */
    if(fsync(wake->mutation->wake)||tob_payload(op,"official_bind",&st)||
       op->receipt.uncertain) {op->receipt.uncertain=1;return 1;}
    return 0;
}
/* confirm=0 creates a private approval from the SAME complete loaded record;
 * confirm=1 consumes it once. Target id is implicit, never a browser string.
 * Every commit attempt retires loaded, even refusal/uncertainty/lost response.
 * Caller must close review before loaded, then explicitly reread and adopt.
 * rc=0 confirmed; rc=1 post-rename/release uncertainty; rc<0 refused.
 * Preview observations are not runtime readiness or a persistence receipt. */
int target_official_binding(int scripts,int parent,const char *entry,const char *name,
        struct rtv_snapshot *loaded,const char *field,rec_resolve_prompt resolve,rec_model_ready ready,
        void *model_ctx,ctl_scoped_audit audit,void *audit_ctx,ctl_owner_gate gate,void *gate_ctx,
        const struct ctl_selection_root roots[3],struct ctl_store_root *const ancestors[3],
        const char *wake_path,const char *locks,size_t budget,struct tob_review **review,
        int confirm,struct tob_receipt *receipt) {
    if(tob_active||!loaded||!loaded->revision||!loaded->revision->record_ready||!review||!receipt||
       !name||!settings_name(name)||strcmp(name,loaded->revision->name)||!roots||!ancestors||
       !gate||!audit||budget>GSV_BYTES||(confirm!=0&&confirm!=1)||
       (!confirm&&*review)||(confirm&&(!*review||(*review)->spent||(*review)->loaded!=loaded||
        strcmp((*review)->name,name)))) return -1;
    struct tob_operation op={.review=*review,.committing=confirm,.fd=-1};
    *receipt=(struct tob_receipt){0,0,0};
    if(confirm) op.review->spent=1;
    else {
        op.review=calloc(1,sizeof(*op.review));
        if(!op.review) return -1;
        op.review->loaded=loaded;strcpy(op.review->name,name);
    }
    struct rtv_snapshot *out=calloc(1,sizeof(*out));
    int rc=-1;
    if(out) {
        out->budget=budget;
        struct rec_selection_scope s={roots,ancestors,NULL};
        const struct rec_catalog_provider provider={rec_selection_acquire,rec_selection_current,
            rec_selection_scripts,rec_selection_release,&s};
        char a[CFG_BYTES+1],b[CFG_BYTES+1];struct rec_unbind_receipt joint={-1,0,0,-1,0};
        tob_active=&op;
        rc=rjt_core(scripts,parent,entry,name,loaded->revision,field,"{}",2,NULL,0,0,1,
            resolve,ready,model_ctx,audit,audit_ctx,gate,gate_ctx,wake_path,locks,&provider,
            a,b,&joint,NULL,NULL,NULL,tob_observe,out);
        tob_active=NULL;
        if(confirm&&op.receipt.renamed&&(rc||joint.release_failed)) {rc=1;op.receipt.uncertain=1;}
        *receipt=op.receipt;
    }
    if(op.fd>=0&&close(op.fd)&&op.receipt.renamed) {rc=1;receipt->uncertain=1;}
    recognition_target_view_close(out);
    if(confirm) loaded->revision->record_ready=0;
    else if(!rc) *review=op.review;
    else target_official_binding_close(op.review);
    return rc;
}
int target_official_binding_observation(const struct tob_review *r,int which) {
    if(!r||r->spent) return -1;
    return which==0?r->binding_kind:which==1?r->kws_enabled:-1;
}
