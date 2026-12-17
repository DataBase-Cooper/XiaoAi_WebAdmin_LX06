/* Synthetic host wrapper, no public ABI or product entry point. */
#include "test-recognition-record.c"
#include "generated-settings.inc"
static int gs_parses,gs_owner_calls,gs_owner_deny,gs_io_fault;
static int (*gs_event)(int);
int __real_cfg_parse(const char *,size_t,struct cfg *);
int __wrap_cfg_parse(const char *raw,size_t n,struct cfg *out) {
    gs_parses++;return __real_cfg_parse(raw,n,out);
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st;
    if(!fstat(fd,&st)&&((gs_io_fault==1&&!S_ISDIR(st.st_mode))||
            (gs_io_fault==2&&S_ISDIR(st.st_mode)))) {errno=EIO;return -1;}
    return __real_fsync(fd);
}
int __real_renameat(int,const char *,int,const char *);
int __wrap_renameat(int a,const char *b,int c,const char *d) {
    if(gs_io_fault==3) {errno=EIO;return -1;}
    return __real_renameat(a,b,c,d);
}
void gs_test_config(int deny,int fault,int (*event)(int)) {
    gs_parses=gs_owner_calls=0;gs_owner_deny=deny;gs_io_fault=fault;gs_event=event;
    rr_config(1,0,0);decl_test_fault(0);
}
int gs_test_stat(int n) {return n==0?gs_parses:n==1?gs_owner_calls:-1;}
int gs_test_pending(int version,char *out) {
    struct rkj_record r;gs_sample(&r);
    int rc=version==1?rki_encode(&r.intent,out):version==2?rkj_encode(&r,out):-1;
    rki_wipe(&r,sizeof(r));return rc;
}
static int gs_test_owner(void *ctx) {
    (void)ctx;gs_owner_calls++;
    return gs_owner_deny||(gs_event&&gs_event(gs_owner_calls));
}
int gs_test_open(int fd,const char *raw,size_t raw_bytes,const struct gen_field *f,size_t nf,
        const struct gen_candidate *c,size_t nc,struct gs_object **out) {
    struct gs_expected e={"qishui",f,nf,c,nc};
    return gs_open(fd,raw,raw_bytes,"fixture_rec",&e,rr_resolve,rr_ready,NULL,out);
}
void gs_test_close(struct gs_object *o) {gs_close(o);}
int gs_test_match(struct gs_object *o,int scope,const char *text,struct rec_result *out) {
    if(!o) return -1;
    return rec_match(&o->effective->table,&o->effective->settings,rr_ready,NULL,
        scope,"demo.sh",text,out);
}
int gs_test_counts(struct gs_object *o,size_t *counts,size_t *used) {
    if(!o||!counts||!used) return -1;
    for(int s=0;s<DECL_SCOPES;s++) counts[s]=o->effective->table.count[s];
    *used=o->effective->cfg.used;return 0;
}
int gs_test_view(struct gs_object *o,struct rec_settings *s,struct rec_effective *e) {
    return o?rr_view(o->effective,s,e):-1;
}
int gs_test_save(int dir,int lock,int fd,const char *policy,const struct gen_field *f,
        size_t nf,const struct gen_candidate *c,size_t nc,int missing_owner,int operation) {
    struct gs_expected e={"qishui",f,nf,c,nc};
    return gs_save_locked(dir,lock,"demo.sh",fd,"fixture_rec",operation,policy,&e,
        rr_resolve,rr_ready,missing_owner?NULL:gs_test_owner,NULL);
}
int gs_test_legacy_ctl(int fd,const char *current,const char *request,
        const struct gen_field *f,size_t nf,const struct gen_candidate *c,size_t nc) {
    struct gs_expected e={"qishui",f,nf,c,nc};struct gs_object *o=NULL;
    int rc=gs_open(fd,current,strlen(current),"fixture_rec",&e,rr_resolve,rr_ready,NULL,&o);
    struct ctl_edit *edit=calloc(1,sizeof(*edit));char next[CFG_BYTES+1];
    if(!rc&&edit) {
        edit->defaults=o->defaults;
        rc=ctl_request_bytes(edit,request,strlen(request));
        if(!rc) rc=ctl_edit_record(current,next,edit);
    } else rc=-1;
    free(edit);gs_close(o);return rc;
}
#ifdef GENERATED_SETTINGS_RUNNER
#include <assert.h>
#include <dirent.h>
#include "generated-settings-expected.generated.h"
static int gs_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
static void gs_put_record(int dir,const char *raw) {
    int f=openat(dir,"demo.sh.json",O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW,0600);
    assert(f>=0&&write(f,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(f));
}
int main(int argc,char **argv) {
    assert(argc==2);int fd=open(argv[1],O_RDONLY|O_CLOEXEC);assert(fd>=0);
    int dir=cfg_store_open(0);assert(dir>=0);
    int lock=openat(dir,".lock",O_WRONLY|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);assert(lock>=0);
    int initial=gs_fds();
    for(int i=0;i<40;i++) {
        gs_test_config(0,0,NULL);struct gs_object *o=NULL;
        assert(!gs_test_open(fd,"{}",2,gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
            gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),&o));
        assert(gs_parses==1&&o->effective->table.source==&o->effective->cfg);
        assert(o->effective->table.count[0]==280&&o->effective->table.count[3]==292);
        struct rec_result out;
        assert(!gs_test_match(o,DECL_CTL,"来一首晴天",&out));
        assert(out.status==REC_DETERMINISTIC&&out.match.var_count==1);
        gs_test_close(o);assert(gs_fds()==initial);
        o=(void *)(uintptr_t)1;
        assert(gs_test_open(fd,"{\"bad\":null}",12,gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
            gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),&o));
        assert(o==(void *)(uintptr_t)1&&gs_fds()==initial);
        const char *requests[]={"{}",
            "{\"version\":1,\"values\":{\"LX06-QISHUI-CTL-WINDOW-START-MS\":\"6500\"}}",
            "{\"version\":1,\"keys\":[\"LX06-QISHUI-CTL-WINDOW-START-MS\"]}","{}"};
        for(int op=GS_POLICY;op<=GS_REUPLOAD;op++) {
            gs_test_config(0,0,NULL);
            assert(!gs_test_save(dir,lock,fd,requests[op],gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
                gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),0,op));
            assert(gs_parses==1&&gs_owner_calls==4&&!rkm_active&&gs_fds()==initial);
        }
        for(int version=1;version<=2;version++) {
            char encoded[CFG_BYTES+1],raw[CFG_BYTES+1];
            assert(!gs_test_pending(version,encoded));struct ctl_buf b={raw,0};
            assert(!ctl_put(&b,"{\"lx06_extension_intent_v1\":")&&
                !ctl_quote(&b,encoded)&&!ctl_put(&b,"}"));gs_put_record(dir,raw);
            for(int op=GS_POLICY;op<=GS_REUPLOAD;op++) {
                gs_test_config(0,0,NULL);
                assert(gs_test_save(dir,lock,fd,requests[op],gs_fields,sizeof(gs_fields)/sizeof(*gs_fields),
                    gs_candidates,sizeof(gs_candidates)/sizeof(*gs_candidates),0,op)==-1);
                assert(!gs_parses&&!gs_owner_calls&&!rkm_active&&gs_fds()==initial);
            }
        }
        gs_put_record(dir,"{}");
    }
    assert(!close(lock)&&!close(dir)&&!close(fd));
    puts("40 full generated/settings/matcher cycles and atomic refusals; 160 original store transactions; 320 pending refusals; FD stable");
    return 0;
}
#endif
