#ifndef LX06_EXTENSION_MUTATION_GATE_FIXTURE
#error "mutation gate tests are fixture-only"
#endif
#include "test-extension-job-store.c"
#include "extension-mutation-gate.inc"

int rkm_test_run(int dir,int lock,const char *script,const char *expected,int present,
        int operation,cfg_record_guard guard,void *gctx,rkm_mutation mutate,void *ctx,
        struct rkm_receipt *receipt) {
    struct rkm_source source={dir,lock,present,script,expected,guard,gctx};
    return rkm_run(&source,operation,mutate,ctx,receipt);
}
int rkm_test_current(const struct rkm_view *v) {return rkm_current(v);}
int rkm_test_active(void) {return rkm_active!=NULL;}
size_t rkm_test_size(void) {return sizeof(struct rkm_work);}

#ifdef RKM_NATIVE
static int rkm_native_dir,rkm_native_operation,rkm_native_entered;
static int rkm_native_guard(void *ctx) {assert(ctx==&rkm_native_dir);return 0;}
static int rkm_native_mutate(const struct rkm_view *v,void *ctx) {
    assert(ctx==&rkm_native_entered&&v->operation==rkm_native_operation&&
           !strcmp(v->script,"example.sh")&&!v->current(v));
    rkm_native_entered++;
    /* Real filesystem exercise of the participant only. These are synthetic
     * original-syscall callbacks, NOT production forget/upload/uninstall. */
    if(v->operation==RKM_FORGET) assert(!unlinkat(rkm_native_dir,"example.sh.json",0));
    else if(v->operation==RKM_UPLOAD)
        assert(!renameat(rkm_native_dir,"example.new",rkm_native_dir,"example.sh"));
    else assert(!unlinkat(rkm_native_dir,"example.sh",0));
    return v->operation==RKM_UPLOAD?1:v->operation==RKM_UNINSTALL?-7:0;
}
static void rkm_native_file(int dir,const char *name,const char *raw) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);
    assert(fd>=0&&write(fd,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(fd));
}
int main(void) {
    char root[]="/tmp/lane-a-mutation-gate-XXXXXX";assert(mkdtemp(root));
    int dir=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(dir>=0);rkm_native_dir=dir;
    int lock=openat(dir,".lock",O_RDWR|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(lock>=0);
    struct rkd_intent v;rki_test_sample(&v);
    struct lk_job_info job;rkj_test_sample_job(&v,&job);
    char expected[CFG_BYTES+1],after[CFG_BYTES+1];
    int pending=0,clear=0,invalid=0;
    for(int cycle=0;cycle<20;cycle++) for(int op=RKM_FORGET;op<=RKM_UNINSTALL;op++) {
        rkm_native_file(dir,"example.sh.json","{\"model\":\"kept\"}");
        rkm_native_file(dir,"example.sh","original");rkm_native_file(dir,"example.new","replacement");
        assert(!rki_test_save(dir,lock,"example.sh",&v,0,0));
        for(int version=1;version<=2;version++) {
            assert(cfg_store_read(dir,"example.sh",expected)==1);
            if(version==2) {
                assert(!rkj_test_save(dir,lock,"example.sh",expected,&v,&job,0,0));
                assert(cfg_store_read(dir,"example.sh",expected)==1);
            }
            struct rkm_source source={dir,lock,1,"example.sh",expected,rkm_native_guard,&rkm_native_dir};
            struct rkm_receipt receipt={0};rkm_native_operation=op;
            assert(rkm_run(&source,op,rkm_native_mutate,&rkm_native_entered,&receipt)==-2);
            assert(!receipt.entered&&receipt.refused&&receipt.pending_version==version&&!rkm_native_entered);
            assert(cfg_store_read(dir,"example.sh",after)==1&&!strcmp(after,expected));pending++;
        }
        rkm_native_file(dir,"example.sh.json","{\"lx06_extension_intent_v1\":\"bad\"}");
        assert(cfg_store_read(dir,"example.sh",expected)==1);
        struct rkm_source source={dir,lock,1,"example.sh",expected,rkm_native_guard,&rkm_native_dir};
        struct rkm_receipt receipt={0};
        assert(rkm_run(&source,op,rkm_native_mutate,&rkm_native_entered,&receipt)==-1&&
               !receipt.entered&&receipt.pending_version==-1);invalid++;
        rkm_native_file(dir,"example.sh.json","{\"model\":\"kept\"}");
        assert(cfg_store_read(dir,"example.sh",expected)==1);
        assert(!rkm_run(&source,op,rkm_native_mutate,&rkm_native_entered,&receipt));
        assert(receipt.entered&&!receipt.refused&&receipt.result==(op==RKM_UPLOAD?1:op==RKM_UNINSTALL?-7:0));
        clear++;rkm_native_entered=0;
        assert(!unlinkat(dir,"example.sh.json",0)||errno==ENOENT);
        assert(!unlinkat(dir,"example.sh",0)||errno==ENOENT);
        assert(!unlinkat(dir,"example.new",0)||errno==ENOENT);
    }
    assert(!rkm_active&&!unlinkat(dir,".lock",0)&&!close(lock)&&!close(dir)&&!rmdir(root));
    printf("mutation_gate_native=1 pending=%d corrupt=%d clear=%d retries=0 size=%zu\n",
           pending,invalid,clear,sizeof(struct rkm_work));return 0;
}
#endif
