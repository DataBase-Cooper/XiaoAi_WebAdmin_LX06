/* Synthetic injections around the original helper; never a production API. */
#include "cache-forget-inherited-driver.generated.h"
#include <stdarg.h>

static int cache_owner(int dir,int lock,const char *name,void *ctx) {
    const char *mode=getenv("RHC_TEST_OWNER");
    if(mode&&checks==2) {
        if(!strcmp(mode,"cancel_before_first")) {checks++;return -1;}
        if(!strcmp(mode,"cache_changed")) {
            int cache=ext_cache_environment();assert(cache>=0);
            put_record(cache,"dynamic.new","external cache");assert(!close(cache));
        }
        if(!strcmp(mode,"cache_environment_changed")) assert(!unsetenv("LX06_EXTENSION_DIR"));
        if(!strcmp(mode,"cache_directory_changed")) {
            const char *path=getenv("LX06_EXTENSION_DIR");assert(path);
            char parked[4096];assert(snprintf(parked,sizeof(parked),"%s-parked",path)<(int)sizeof(parked));
            assert(!rename(path,parked)&&!mkdir(path,0700));
        }
    }
    if(mode&&checks==3) {
        if(!strcmp(mode,"cancel_after_first")) {checks++;return -1;}
        if(!strcmp(mode,"pending_after_first")) {
            struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1],file[80];
            assert(!rkj_encode(&r,hex));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
            snprintf(file,sizeof(file),"%s.json",name);put_record(dir,file,raw);
        }
    }
    return test_owner(dir,lock,name,ctx);
}
#ifdef RHC_TEST_IO_FAULTS
static int cache_unlinks,cache_creates;
int __real_unlinkat(int,const char *,int);
int __real_openat(int,const char *,int,...);
int __wrap_unlinkat(int dir,const char *name,int flags) {
    if(!strcmp(name,"dynamic.json")||!strcmp(name,"dynamic.new")) {
        cache_unlinks++;
        const char *failure=getenv("RHC_TEST_UNLINK_FAIL");
        if(failure&&atoi(failure)==cache_unlinks) {errno=EIO;return -1;}
    }
    return __real_unlinkat(dir,name,flags);
}
int __wrap_openat(int dir,const char *name,int flags,...) {
    mode_t mode=0;
    if(flags&O_CREAT) {va_list ap;va_start(ap,flags);mode=(mode_t)va_arg(ap,int);va_end(ap);}
    if(!strcmp(name,"dynamic.reset")&&(flags&O_CREAT)) {
        cache_creates++;
        if(getenv("RHC_TEST_CREATE_FAIL")) {errno=EIO;return -1;}
    }
    return __real_openat(dir,name,flags,mode);
}
#endif
static int cache_cycles(const char *script) {
    const char *name=strrchr(script,'/');assert(name);name++;
    char file[80];snprintf(file,sizeof(file),"%s.json",name);
    int dir=cfg_store_open(0),cache=ext_cache_environment();assert(dir>=0&&cache>=0);
    struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1],after[CFG_BYTES+1];
    char *args[]={"fixture","forget-options",(char *)script,NULL};
    int before=fds(),pending=0,invalid=0,cleared=0;
    for(int i=0;i<40;i++) {
        unlinkat(cache,"dynamic.reset",0);
        put_record(cache,"dynamic.json","malformed cache");put_record(cache,"dynamic.new","partial");
        for(int version=1;version<=2;version++) {
            assert(!(version==1?rki_encode(&r.intent,hex):rkj_encode(&r,hex)));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
            put_record(dir,file,raw);checks=0;
            assert(rhf_original_main(3,args)==2&&checks==0);
            assert(cfg_store_read(dir,name,after)==1&&!strcmp(raw,after));pending++;
            assert(!faccessat(cache,"dynamic.json",F_OK,0)&&!faccessat(cache,"dynamic.new",F_OK,0));
        }
        put_record(dir,file,"{\"lx06_extension_intent_v1\":\"bad\"}");checks=0;
        assert(rhf_original_main(3,args)==2&&checks==0);invalid++;
        put_record(dir,file,"{\"model\":\"kept\"}");checks=0;
        assert(!rhf_original_main(3,args)&&checks==6);
        assert(cfg_store_read(dir,name,after)==1&&!strcmp(after,"{\"model\":\"kept\"}"));
        assert(faccessat(cache,"dynamic.json",F_OK,0)&&errno==ENOENT);
        assert(faccessat(cache,"dynamic.new",F_OK,0)&&errno==ENOENT);
        assert(ext_cache_reset_requested(cache)==1);cleared++;
        assert(!rkm_active&&!rhc_active&&fds()==before);
    }
    close(dir);close(cache);
    printf("helper_cache_forget_native pending=%d invalid=%d cleared=%d fd_stable=1\n",pending,invalid,cleared);
    return 0;
}
int main(int argc,char **argv) {
    if(argc>=2&&!strcmp(argv[1],"forget-options")) {
        const char *mode=getenv("RHF_TEST_OWNER");
        if(!mode||strcmp(mode,"missing")) {rhf_owner=cache_owner;rhf_owner_ctx=&checks;}
        int rc=rhf_original_main(argc,argv);
#ifdef RHC_TEST_IO_FAULTS
        if(getenv("RHC_TEST_NO_WRITE")) assert(!cache_unlinks&&!cache_creates);
        const char *failure=getenv("RHC_TEST_UNLINK_FAIL");
        if(failure) assert(cache_unlinks==atoi(failure)&&!cache_creates&&rc==(atoi(failure)==1?2:3));
        if(getenv("RHC_TEST_CREATE_FAIL")) assert(cache_unlinks==2&&cache_creates==1&&rc==3);
#endif
        assert(!rkm_active&&!rhc_active);return rc;
    }
    if(argc==3&&!strcmp(argv[1],"--fixture-cache-forget-cycles")) {
        rhf_owner=cache_owner;rhf_owner_ctx=&checks;return cache_cycles(argv[2]);
    }
    return rhc_inherited_driver(argc,argv);
}
