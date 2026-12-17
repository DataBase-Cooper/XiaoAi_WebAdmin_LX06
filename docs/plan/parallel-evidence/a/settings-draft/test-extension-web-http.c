/* Test hooks only. Synthetic owner, private TMP, no invocation or listener. */
int rku_test_save(const char *raw,size_t n,struct rka_receipt *r) {
    return rku_save(raw,n,r);
}
int rku_test_active(void) {return !!rkw_active+!!rhn_active+!!rkm_active+!!rka_active;}
int rku_test_pending(int version,char out[CFG_BYTES+1]) {
    struct rkd_intent intent;rki_test_sample(&intent);
    if(version==1) return rki_encode(&intent,out);
    struct rkj_record record={.intent=intent};rkj_test_sample_job(&intent,&record.job);
    return rkj_encode(&record,out);
}
#ifdef WEB_REVIEW_BUNDLE_RUNNER
static unsigned rku_native_saves,rku_native_late,rku_native_pending;
static void rku_native_original(void) {
    const char *raw="{\"opaque\":\"synthetic_private\",\"model\":\"native\"}";
    struct rka_receipt r={0};
    if(rku_save(raw,strlen(raw),&r)||!r.attempted||r.writer_result||!r.advanced) abort();
    rku_native_saves++;
}
static void rku_native_late_save(void) {
    struct rka_receipt r={77,77,77};
    if(rku_save("{}",2,&r)!=-1||r.attempted!=77||r.writer_result!=77||r.advanced!=77) abort();
    rku_native_late++;
}
static void rku_native_event(int stage) {
    if(stage<100||stage>=200) return;
    uh_event=NULL;
    char envelope[CFG_BYTES+1],record[CFG_BYTES+1];
    if(rku_test_pending(1+(rku_native_pending%2),envelope)) abort();
    int n=snprintf(record,sizeof(record),"{\"lx06_extension_intent_v1\":\"%s\"}",envelope);
    if(n<=0||(size_t)n>=sizeof(record)) abort();
    int dir=cfg_store_open(0);
    int fd=dir<0?-1:openat(dir,"native-orphan.json",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0||write_all(fd,record,(size_t)n)||close(fd)||close(dir)) abort();
    rku_native_pending++;
}
static void rku_native_clean(void) {
    int dir=cfg_store_open(0);
    if(dir<0||(unlinkat(dir,"native-orphan.json",0)&&errno!=ENOENT)||close(dir)||
       rku_test_active()) abort();
}
static void rku_native_assert(void) {
    if(rku_native_saves!=10||rku_native_late!=10||rku_native_pending!=10) abort();
    puts("http_mutation saves=10 late_refused=10 pending_v1_v2_refused=10 borrowed_clean=1");
}
#endif
