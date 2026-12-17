/* Private test host. The external bundle lease stays outside this component. */
static struct wake_review_source *wr_source;
static int wr_io_fault;
void wr_fault(int mode) { wr_io_fault=mode; }
ssize_t __real_read(int,void *,size_t);
FILE *__real_fopen(const char *,const char *);
ssize_t __wrap_read(int fd,void *bytes,size_t size) {
    if((wr_io_fault==1&&size==1)||(wr_io_fault==2&&size==79)) {
        wr_io_fault=0;errno=EIO;return -1;
    }
    return __real_read(fd,bytes,size);
}
FILE *__wrap_fopen(const char *path,const char *mode) {
    if(wr_io_fault==3&&strstr(path,"/wakeword.conf")) {
        wr_io_fault=0;errno=EIO;return NULL;
    }
    return __real_fopen(path,mode);
}
#ifdef WAKE_REVIEW_RUNNER
static const char *br_wake_path,*br_lock_path;
#endif
int wr_acquire(void *scope,const char *wake,const char *locks) {
    if(wr_source) return -1;
    wr_source=wake_review_acquire(scope,wake,locks);return wr_source?0:-1;
}
int wr_current(void) { return wake_review_current(wr_source); }
int wr_release(void) {
    struct wake_review_source *s=wr_source;wr_source=NULL;return wake_review_release(s);
}
int wr_count(void) { return wr_source?(int)wr_source->count:-1; }
const char *wr_word(unsigned i) { return wr_source&&i<wr_source->count?wr_source->words[i]:NULL; }
int wr_official(void) { return wr_source?wr_source->official_enabled:-1; }
int wr_binding(void) { return wr_source?wr_source->binding_present:-1; }
const char *wr_bound(void) { return wr_source?wr_source->bound:NULL; }
int wr_active(void) { return wr_source!=NULL; }
