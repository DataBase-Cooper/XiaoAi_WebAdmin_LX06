/* Reuse the original main, owner checks, codecs and forget-cycle driver. */
#include "save-inherited-driver.generated.h"

static int save_owner(int dir,int lock,const char *name,void *ctx) {
    const char *mode=getenv("RHS_TEST_OWNER");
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
#ifdef RHS_TEST_IO_FAULTS
static int save_renames,save_file_syncs,save_dir_syncs;
int __real_renameat(int,const char *,int,const char *);
int __real_fsync(int);
int __wrap_renameat(int a,const char *b,int c,const char *d) {
    save_renames++;
    if(getenv("RHS_TEST_RENAME_FAIL")) {errno=EIO;return -1;}
    return __real_renameat(a,b,c,d);
}
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if(S_ISDIR(st.st_mode)) {
        save_dir_syncs++;
        if(getenv("RHS_TEST_DIR_FSYNC_FAIL")) {errno=EIO;return -1;}
    } else {
        save_file_syncs++;
        if(getenv("RHS_TEST_FILE_FSYNC_FAIL")) {errno=EIO;return -1;}
    }
    return __real_fsync(fd);
}
#endif
static int save_call(char **args) {
    char payload[]="{\"action\":\"save\",\"values\":{\"model\":\"edited\",\"opaque\":\"\"}}";
    FILE *saved=stdin;stdin=fmemopen(payload,strlen(payload),"r");assert(stdin);
    checks=0;int rc=rhf_original_main(3,args);
    assert(!fclose(stdin));stdin=saved;return rc;
}
static int save_cycles(const char *script) {
    const char *name=strrchr(script,'/');assert(name);name++;
    char file[80];snprintf(file,sizeof(file),"%s.json",name);
    int dir=cfg_store_open(1);assert(dir>=0);
    struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1],after[CFG_BYTES+1];
    char *args[]={"fixture","save",(char *)script,NULL};
    int before=fds(),pending=0,invalid=0,saved=0;
    for(int i=0;i<40;i++) {
        for(int version=1;version<=2;version++) {
            assert(!(version==1?rki_encode(&r.intent,hex):rkj_encode(&r,hex)));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
            put_record(dir,file,raw);
            assert(save_call(args)==2&&checks==0);
            assert(cfg_store_read(dir,name,after)==1&&!strcmp(raw,after));pending++;
        }
        put_record(dir,file,"{\"lx06_extension_intent_v1\":\"bad\"}");
        assert(save_call(args)==2&&checks==0);invalid++;
        put_record(dir,file,"{\"model\":\"kept\",\"opaque\":\"fixture_opaque\",\"removed\":\"\\u0061\"}");
        assert(!save_call(args)&&checks==4);
        assert(cfg_store_read(dir,name,after)==1&&strstr(after,"\"model\":\"edited\"")&&
               strstr(after,"\"removed\":\"\\u0061\"")&&strstr(after,"fixture_opaque"));saved++;
        assert(!rkm_active&&fds()==before);
    }
    assert(!close(dir));
    printf("helper_save_native pending=%d invalid=%d saved=%d fd_stable=1\n",pending,invalid,saved);
    return 0;
}
int main(int argc,char **argv) {
    /* All modes are synthetic test injection, never a generated CLI API. */
    if(argc>=2&&!strcmp(argv[1],"save")) {
        const char *mode=getenv("RHF_TEST_OWNER");
        if(!mode||strcmp(mode,"missing")) {rhf_owner=save_owner;rhf_owner_ctx=&checks;}
        int rc=rhf_original_main(argc,argv);
#ifdef RHS_TEST_IO_FAULTS
        if(getenv("RHS_TEST_NO_WRITE")) assert(!save_file_syncs&&!save_renames&&!save_dir_syncs);
        if(getenv("RHS_TEST_DIR_FSYNC_FAIL")) assert(save_file_syncs==1&&save_renames==1&&save_dir_syncs==1&&rc==3);
        if(getenv("RHS_TEST_FILE_FSYNC_FAIL")) assert(save_file_syncs==1&&!save_renames&&!save_dir_syncs&&rc==2);
        if(getenv("RHS_TEST_RENAME_FAIL")) assert(save_file_syncs==1&&save_renames==1&&!save_dir_syncs&&rc==2);
        if(getenv("RHS_TEST_OWNER")) assert(save_file_syncs==1&&!save_renames&&!save_dir_syncs&&rc==2);
#endif
        assert(!rkm_active);return rc;
    }
    if(argc==3&&!strcmp(argv[1],"--fixture-save-cycles")) {
        rhf_owner=save_owner;rhf_owner_ctx=&checks;return save_cycles(argv[2]);
    }
    return rhs_inherited_driver(argc,argv);
}
