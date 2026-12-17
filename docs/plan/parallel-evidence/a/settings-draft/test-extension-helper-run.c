/* Synthetic owner/I/O injections; never a generated command or authority. */
#include "run-inherited-driver.generated.h"

static int run_execs,run_exports,run_stub;
static int run_owner(int dir,int lock,const char *name,void *ctx) {
    const char *mode=getenv("RHR_TEST_OWNER");
    if(mode&&checks==3) {
        if(!strcmp(mode,"cancel_before_exec")) {checks++;return -1;}
        if(!strcmp(mode,"pending_before_exec")) {
            struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1],file[80];
            assert(!rkj_encode(&r,hex));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
            snprintf(file,sizeof(file),"%s.json",name);put_record(dir,file,raw);
        }
    }
    return test_owner(dir,lock,name,ctx);
}
int __real_execvp(const char *,char *const []);
int __real_setenv(const char *,const char *,int);
int __wrap_setenv(const char *name,const char *value,int overwrite) {
    if(!strcmp(name,"DEMO_MODEL")||!strcmp(name,"DEMO_OPAQUE")) {
        run_exports++;
        if(getenv("RHR_TEST_EXPORT_FAIL")) {errno=ENOMEM;return -1;}
    }
    return __real_setenv(name,value,overwrite);
}
int __wrap_execvp(const char *file,char *const argv[]) {
    run_execs++;
    assert(rkm_active&&rkm_active->operation==RKM_RUN);
    int dir=rkm_active->source.dir,lock=rkm_active->source.lock;
    assert(!cfg_store_lock_valid(dir,lock));
    assert((fcntl(dir,F_GETFD)&FD_CLOEXEC)&&(fcntl(lock,F_GETFD)&FD_CLOEXEC));
    if(run_stub||getenv("RHR_TEST_EXEC_FAIL")) {errno=ENOENT;return -1;}
    return __real_execvp(file,argv);
}
static int run_cycles(const char *script) {
    const char *name=strrchr(script,'/');assert(name);name++;
    char file[80];snprintf(file,sizeof(file),"%s.json",name);
    int dir=cfg_store_open(0);assert(dir>=0);
    struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1],after[CFG_BYTES+1];
    char *args[]={"fixture","run",(char *)script,"/fixture/inert",NULL};
    int before=fds(),pending=0,invalid=0,failed_exec=0;
    run_stub=1;
    for(int i=0;i<40;i++) {
        for(int version=1;version<=2;version++) {
            assert(!(version==1?rki_encode(&r.intent,hex):rkj_encode(&r,hex)));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
            put_record(dir,file,raw);checks=0;run_execs=0;run_exports=0;
            assert(rhf_original_main(4,args)==2&&checks==0&&!run_execs&&!run_exports);
            assert(cfg_store_read(dir,name,after)==1&&!strcmp(raw,after));pending++;
        }
        put_record(dir,file,"{\"lx06_extension_intent_v1\":\"bad\"}");
        checks=0;run_execs=0;run_exports=0;
        assert(rhf_original_main(4,args)==2&&checks==0&&!run_execs&&!run_exports);invalid++;
        strcpy(raw,"{\"model\":\"kept\",\"opaque\":\"fixture_opaque\"}");put_record(dir,file,raw);
        checks=0;run_execs=0;run_exports=0;
        assert(rhf_original_main(4,args)==127&&checks==4&&run_execs==1&&run_exports==2);
        assert(!strcmp(getenv("DEMO_MODEL"),"kept")&&!strcmp(getenv("DEMO_OPAQUE"),"fixture_opaque"));
        assert(cfg_store_read(dir,name,after)==1&&!strcmp(raw,after));failed_exec++;
        assert(!rkm_active&&!rhc_active&&fds()==before);
        int lock=openat(dir,".lock",O_WRONLY|O_CLOEXEC);assert(lock>=0);
        assert(!flock(lock,LOCK_EX|LOCK_NB)&&!close(lock));
    }
    close(dir);run_stub=0;
    printf("helper_run_native pending=%d invalid=%d failed_exec=%d fd_stable=1\n",pending,invalid,failed_exec);
    return 0;
}
int main(int argc,char **argv) {
    if(argc>=2&&!strcmp(argv[1],"run")) {
        const char *mode=getenv("RHF_TEST_OWNER");
        if(!mode||strcmp(mode,"missing")) {rhf_owner=run_owner;rhf_owner_ctx=&checks;}
        int rc=rhf_original_main(argc,argv);
        if(getenv("RHR_TEST_NO_EXEC")) assert(!run_execs);
        if(getenv("RHR_TEST_NO_EXPORT")) assert(!run_exports);
        if(getenv("RHR_TEST_EXEC_FAIL")) assert(run_execs==1&&rc==127);
        if(getenv("RHR_TEST_EXPORT_FAIL")) assert(run_exports==1&&!run_execs&&rc==2);
        assert(!rkm_active&&!rhc_active);return rc;
    }
    if(argc==3&&!strcmp(argv[1],"--fixture-run-cycles")) {
        rhf_owner=run_owner;rhf_owner_ctx=&checks;return run_cycles(argv[2]);
    }
    return rhr_inherited_driver(argc,argv);
}
