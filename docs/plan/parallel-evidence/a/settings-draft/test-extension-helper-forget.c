/* Synthetic original-helper driver. Its test environment is NOT an owner API. */
#define main rhf_original_main
#include "reserved-script-settings.generated.c"
#undef main
#include <assert.h>
#include <dirent.h>

static int checks;
static int test_owner(int dir,int lock,const char *name,void *ctx) {
    assert(ctx==&checks&&!cfg_store_lock_valid(dir,lock));checks++;
    const char *mode=getenv("RHF_TEST_OWNER");
    if(!mode) return 0;
    if(!strcmp(mode,"deny")||(!strcmp(mode,"cancel_second")&&checks==2)) return -1;
    if(!strcmp(mode,"revoke_binding")) {rhf_owner=NULL;return 0;}
    if(checks==1&&!strcmp(mode,"replace_lock")) {
        assert(!renameat(dir,".lock",dir,".saved-lock"));
        int fd=openat(dir,".lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
        assert(fd>=0&&!close(fd));
    }
    if(checks==2&&!strcmp(mode,"replace_record")) {
        char file[80];snprintf(file,sizeof(file),"%s.json",name);
        int fd=openat(dir,file,O_WRONLY|O_TRUNC|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
        const char raw[]="{\"model\":\"external\"}";
        assert(write(fd,raw,sizeof(raw)-1)==sizeof(raw)-1&&!close(fd));
    }
    return 0;
}
static void sample(struct rkj_record *r) {
    memset(r,0,sizeof(*r));r->intent.version=1;r->intent.deadline_ms=1;
    r->intent.keeper.pid=123;r->intent.keeper.start_ticks=456;
    r->intent.start.magic=LK_MAGIC;r->intent.start.action=LK_START;r->intent.start.argc=1;
    strcpy(r->intent.start.name,"ext-synthetic");strcpy(r->intent.start.argv[0],"/fixture/inert");
    r->job.pid=567;r->job.start_ticks=890;r->job.uid=LK_UID_BASE;
    strcpy(r->job.name,r->intent.start.name);
}
#ifdef RHF_TEST_IO_FAULTS
static int unlink_calls,fsync_calls;
int __real_unlinkat(int,const char *,int);
int __real_fsync(int);
int __wrap_unlinkat(int dir,const char *name,int flags) {
    if(strstr(name,".sh.json")) {
        unlink_calls++;
        if(getenv("RHF_TEST_UNLINK_FAIL")) {errno=EACCES;return -1;}
    }
    return __real_unlinkat(dir,name,flags);
}
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if(S_ISDIR(st.st_mode)) {
        fsync_calls++;
        if(getenv("RHF_TEST_FSYNC_FAIL")) {errno=EIO;return -1;}
    }
    return __real_fsync(fd);
}
#endif
static int fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
static void put_record(int dir,const char *name,const char *raw) {
    int fd=openat(dir,name,O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW|O_CLOEXEC,0600);
    assert(fd>=0&&write(fd,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(fd));
}
static int cycles(const char *script) {
    const char *name=strrchr(script,'/');assert(name);name++;
    char file[80];snprintf(file,sizeof(file),"%s.json",name);
    int dir=cfg_store_open(1);assert(dir>=0);
    struct rkj_record r;sample(&r);char encoded[CFG_BYTES+1],raw[CFG_BYTES+1],after[CFG_BYTES+1];
    int before=fds(),pending=0,invalid=0,removed=0;
    char *args[]={"fixture","forget",(char *)script,NULL};
    for(int i=0;i<40;i++) {
        for(int version=1;version<=2;version++) {
            assert(!(version==1?rki_encode(&r.intent,encoded):rkj_encode(&r,encoded)));
            assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,encoded)<(int)sizeof(raw));
            put_record(dir,file,raw);checks=0;
            assert(rhf_original_main(3,args)==2&&checks==0);
            assert(cfg_store_read(dir,name,after)==1&&!strcmp(after,raw));pending++;
        }
        put_record(dir,file,"{\"lx06_extension_intent_v1\":\"bad\"}");checks=0;
        assert(rhf_original_main(3,args)==2&&checks==0);invalid++;
        put_record(dir,file,"{\"model\":\"kept\"}");checks=0;
        assert(!rhf_original_main(3,args)&&checks==2);
        assert(cfg_store_read(dir,name,after)==0);removed++;
        assert(!rkm_active&&fds()==before);
    }
    assert(!close(dir));
    printf("helper_forget_native pending=%d invalid=%d removed=%d fd_stable=1\n",pending,invalid,removed);
    return 0;
}
int main(int argc,char **argv) {
    const char *mode=getenv("RHF_TEST_OWNER");
    if(!mode||strcmp(mode,"missing")) {rhf_owner=test_owner;rhf_owner_ctx=&checks;}
    if(argc==2&&(!strcmp(argv[1],"--fixture-v1")||!strcmp(argv[1],"--fixture-v2"))) {
        struct rkj_record r;sample(&r);char out[CFG_BYTES+1];
        assert(!(argv[1][11]=='1'?rki_encode(&r.intent,out):rkj_encode(&r,out)));
        puts(out);return 0;
    }
    if(argc==3&&!strcmp(argv[1],"--fixture-cycles")) return cycles(argv[2]);
    int rc=rhf_original_main(argc,argv);
#ifdef RHF_TEST_IO_FAULTS
    if(getenv("RHF_TEST_FSYNC_FAIL")) assert(unlink_calls==1&&fsync_calls==1&&rc==3);
    if(getenv("RHF_TEST_UNLINK_FAIL")) assert(unlink_calls==1&&fsync_calls==0&&rc==2);
#endif
    assert(!rkm_active);return rc;
}
