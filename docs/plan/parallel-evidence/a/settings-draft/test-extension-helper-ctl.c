/* Synthetic injections only. The environment is NOT a trusted owner API. */
#include "ctl-inherited-driver.generated.h"

static int ctl_renames,ctl_file_syncs,ctl_dir_syncs;
static int ctl_owner(int dir,int lock,const char *name,void *ctx) {
    const char *mode=getenv("RHCTL_TEST_OWNER");
    if(mode&&checks==3) {
        if(!strcmp(mode,"cancel_before_rename")) {checks++;return -1;}
        if(!strcmp(mode,"pending_before_rename")) {
            struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1],file[80];
            assert(!rkj_encode(&r,hex));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
            snprintf(file,sizeof(file),"%s.json",name);put_record(dir,file,raw);
        }
    }
    return test_owner(dir,lock,name,ctx);
}
int __real_renameat(int,const char *,int,const char *);
int __real_fsync(int);
#ifndef RHCTL_TEST_EXTERNAL_IO
int __wrap_renameat(int a,const char *b,int c,const char *d) {
    /* Owner injection can rename .lock. Count only the original writer's
     * temporary-record commit, not that independent observed mutation. */
    size_t n=strlen(b);
    if(n<4||strcmp(b+n-4,".new")) return __real_renameat(a,b,c,d);
    ctl_renames++;
    if(getenv("RHCTL_TEST_RENAME_FAIL")) {errno=EIO;return -1;}
    return __real_renameat(a,b,c,d);
}
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if(S_ISDIR(st.st_mode)) {
        ctl_dir_syncs++;
        if(getenv("RHCTL_TEST_DIR_FSYNC_FAIL")) {errno=EIO;return -1;}
    } else {
        ctl_file_syncs++;
        if(getenv("RHCTL_TEST_FILE_FSYNC_FAIL")) {errno=EIO;return -1;}
    }
    return __real_fsync(fd);
}
#endif
static int ctl_call(char **args,int restoring) {
    char save[]="{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"synthetic => go\"}}";
    char restore[]="{\"version\":1,\"keys\":[\"LX06-DEMO-CTL\"]}";
    char *payload=restoring?restore:save;
    FILE *saved=stdin;stdin=fmemopen(payload,strlen(payload),"r");assert(stdin);
    checks=0;int rc=rhf_original_main(3,args);
    assert(!fclose(stdin));stdin=saved;return rc;
}
static int ctl_cycles(const char *script) {
    const char *name=strrchr(script,'/');assert(name);name++;
    char file[80];snprintf(file,sizeof(file),"%s.json",name);
    int dir=cfg_store_open(0);assert(dir>=0);
    struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1],after[CFG_BYTES+1];
    /* Suppress original public JSON during loops, then restore stdout. */
    assert(!fflush(stdout));int saved=dup(STDOUT_FILENO),sink=open("/dev/null",O_WRONLY|O_CLOEXEC);
    assert(saved>=0&&sink>=0&&dup2(sink,STDOUT_FILENO)>=0&&!close(sink));
    int before=fds(),pending=0,invalid=0,clean=0;
    for(int i=0;i<40;i++) for(int restoring=0;restoring<=1;restoring++) {
        char *args[]={"fixture",restoring?"ctl-restore":"ctl-save",(char *)script,NULL};
        for(int version=1;version<=2;version++) {
            assert(!(version==1?rki_encode(&r.intent,hex):rkj_encode(&r,hex)));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
            put_record(dir,file,raw);
            assert(ctl_call(args,restoring)==2&&checks==0);
            assert(cfg_store_read(dir,name,after)==1&&!strcmp(raw,after));pending++;
        }
        put_record(dir,file,"{\"lx06_extension_intent_v1\":\"bad\"}");
        assert(ctl_call(args,restoring)==2&&checks==0);invalid++;
        const char *original="{\"model\":\"kept\",\"opaque\":\"fixture_opaque_\\u0078\",\"removed\":\"\\u0061\"}";
        put_record(dir,file,original);
        if(restoring) {char *a[]={"fixture","ctl-save",(char *)script,NULL};assert(!ctl_call(a,0));}
        assert(!ctl_call(args,restoring)&&checks==4);
        assert(cfg_store_read(dir,name,after)==1&&strstr(after,"fixture_opaque_\\u0078")&&
               strstr(after,"\"removed\":\"\\u0061\""));
        assert((strstr(after,CTL_RECORD_KEY)!=NULL)==!restoring);clean++;
        assert(!rkm_active&&!rhc_active&&fds()==before);
        int lock=openat(dir,".lock",O_WRONLY|O_CLOEXEC);assert(lock>=0);
        assert(!flock(lock,LOCK_EX|LOCK_NB)&&!close(lock));
    }
    assert(!fflush(stdout)&&dup2(saved,STDOUT_FILENO)>=0&&!close(saved)&&!close(dir));
    printf("helper_ctl_native pending=%d invalid=%d clean=%d fd_stable=1\n",pending,invalid,clean);
    return 0;
}
int main(int argc,char **argv) {
    if(argc>=2&&!strncmp(argv[1],"ctl-",4)) {
        const char *mode=getenv("RHF_TEST_OWNER");
        if(!mode||strcmp(mode,"missing")) {rhf_owner=ctl_owner;rhf_owner_ctx=&checks;}
        int rc=rhf_original_main(argc,argv);
        if(getenv("RHCTL_TEST_NO_WRITE")) assert(!ctl_file_syncs&&!ctl_renames&&!ctl_dir_syncs);
        if(getenv("RHCTL_TEST_DIR_FSYNC_FAIL")) assert(ctl_file_syncs==1&&ctl_renames==1&&ctl_dir_syncs==1&&rc==3);
        if(getenv("RHCTL_TEST_FILE_FSYNC_FAIL")) assert(ctl_file_syncs==1&&!ctl_renames&&!ctl_dir_syncs&&rc==2);
        if(getenv("RHCTL_TEST_RENAME_FAIL")) assert(ctl_file_syncs==1&&ctl_renames==1&&!ctl_dir_syncs&&rc==2);
        if(getenv("RHCTL_TEST_OWNER")) assert(ctl_file_syncs==1&&!ctl_renames&&!ctl_dir_syncs&&rc==2);
        assert(!rkm_active&&!rhc_active&&!run_execs&&!run_exports);return rc;
    }
    if(argc==3&&!strcmp(argv[1],"--fixture-ctl-cycles")) {
        rhf_owner=ctl_owner;rhf_owner_ctx=&checks;return ctl_cycles(argv[2]);
    }
    return rhctl_inherited_driver(argc,argv);
}
