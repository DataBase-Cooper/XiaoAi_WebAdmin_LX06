/* Synthetic host test only. No environment value can grant production duty. */
#define RHCTL_TEST_EXTERNAL_IO
#include "directory-inherited-driver.generated.h"
#include "extension-helper-directory.inc"
static const char *fixture_locks;
static int directory_checks;
int __wrap_renameat(int a,const char *b,int c,const char *d) {
    size_t n=strlen(b);
    if(n<4||strcmp(b+n-4,".new")) return __real_renameat(a,b,c,d);
    ctl_renames++;
    if(getenv("RHCTL_TEST_RENAME_FAIL")) {errno=EIO;return -1;}
    return __real_renameat(a,b,c,d);
}
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));int directory=S_ISDIR(st.st_mode);
    if(directory) ctl_dir_syncs++;else ctl_file_syncs++;
    int rc=__real_fsync(fd);
    if(!rc&&getenv(directory?"RHL_TEST_AFTER_DIR_SYNC":"RHL_TEST_AFTER_FILE_SYNC")) {
        char peer[4096];snprintf(peer,sizeof(peer),"%s/peer.sh",fixture_scripts);source_flip(peer);
    }
    if(getenv(directory?"RHCTL_TEST_DIR_FSYNC_FAIL":"RHCTL_TEST_FILE_FSYNC_FAIL")) {errno=EIO;return -1;}
    return rc;
}
static void lock_is_held(int dir,const char *name) {
    int fd=openat(dir,name,O_RDWR|O_CLOEXEC|O_NOFOLLOW);assert(fd>=0);
    assert(flock(fd,LOCK_EX|LOCK_NB)<0&&(errno==EWOULDBLOCK||errno==EAGAIN));
    assert(!close(fd));
}
static int directory_owner(int dir,int lock,const char *name,void *ctx) {
    assert(ctx==&directory_checks&&!cfg_store_lock_valid(dir,lock));directory_checks++;
    /* SAME original lock files are held; the catalog only duped descriptions. */
    lock_is_held(dir,".lock");lock_is_held(rhl_active->wake->locks,"lx06-ww-mutate.lock");
    struct ctl_catalog *c=rhl_active->catalog;assert(c&&c->used>=rhd_active->script->size);
    for(size_t i=0;i<c->count;i++) if(c->entries[i].revision)
        assert(c->entries[i].revision->bytes&&c->entries[i].revision->size<=CTL_FIXTURE_SCRIPT_CAP);
    int rc=source_owner(dir,lock,name,&fixture_checks);if(rc) return rc;
    const char *mode=getenv("RHL_TEST_MODE");
    int at=getenv("RHL_TEST_AT")?atoi(getenv("RHL_TEST_AT")):1;
    if(!mode||directory_checks!=at) return 0;
    char peer[4096];snprintf(peer,sizeof(peer),"%s/peer.sh",fixture_scripts);
    if(!strcmp(mode,"peer_body")) source_flip(peer);
    else if(!strcmp(mode,"peer_replace")) source_replace(peer);
    else if(!strcmp(mode,"peer_remove")) assert(!unlink(peer));
    else if(!strcmp(mode,"peer_add")) put_record(rhd_active->dirs[1],"added.sh","#!/bin/sh\nexit 2\n");
    else if(!strcmp(mode,"peer_record")) put_record(dir,"peer.sh.json","{\"synthetic\":\"changed\"}");
    else if(!strcmp(mode,"peer_record_remove")) assert(!unlinkat(dir,"peer.sh.json",0));
    else if(!strcmp(mode,"peer_record_absent_to_empty")) put_record(dir,"peer.sh.json","{}");
    else if(!strcmp(mode,"peer_mode")) assert(!chmod(peer,0640));
    else if(!strcmp(mode,"wake_lock_replace")) {
        int locks=rhl_active->wake->locks;
        assert(!renameat(locks,"lx06-ww-mutate.lock",locks,"saved-lock"));
        put_record(locks,"lx06-ww-mutate.lock","");
    } else if(!strcmp(mode,"locks_root_replace")) {
        char parked[4096];snprintf(parked,sizeof(parked),"%s.parked",fixture_locks);
        assert(!rename(fixture_locks,parked)&&!mkdir(fixture_locks,0700));
    } else if(!strcmp(mode,"deny")) return -1;
    else if(!strcmp(mode,"nested")) {
        struct rhl_dependencies deps={{fixture_scripts,fixture_wake},fixture_locks};
        char *args[]={"nested","forget",(char *)fixture_selected,NULL};
        assert(rhl_call(3,args,&deps,rhf_original_main,directory_owner,ctx)==2);
    } else assert(0);
    return 0;
}
static void directory_released(void) {
    assert(!rhl_active&&!rhd_active&&!rkm_active&&!rhc_active);
    int dir=cfg_store_open(0);assert(dir>=0);
    int lock=openat(dir,".lock",O_RDWR|O_CLOEXEC);assert(lock>=0);
    assert(!flock(lock,LOCK_EX|LOCK_NB)&&!close(lock)&&!close(dir));
    char path[4096];snprintf(path,sizeof(path),"%s/lx06-ww-mutate.lock",fixture_locks);
    lock=open(path,O_RDWR|O_CLOEXEC);
    if(lock>=0) assert(!flock(lock,LOCK_EX|LOCK_NB)&&!close(lock));
}
static int directory_legacy_owner(int dir,int lock,const char *name,void *ctx) {
    assert(ctx==&directory_checks);directory_checks++;
    int rc=source_owner(dir,lock,name,&fixture_checks);if(rc) return rc;
    if(directory_checks==1&&getenv("RHL_TEST_MODE")) {
        const char *mode=getenv("RHL_TEST_MODE");
        if(!strcmp(mode,"peer_body")) {
            char peer[4096];snprintf(peer,sizeof(peer),"%s/peer.sh",fixture_scripts);source_flip(peer);
        } else if(!strcmp(mode,"peer_record")) put_record(dir,"peer.sh.json","{\"synthetic\":\"changed\"}");
        else assert(0);
    }
    return 0;
}
static int directory_cycles(int argc,char **argv,const struct rhl_dependencies *deps) {
    int before=fds(),dir=cfg_store_open(0);assert(dir>=0);
    char file[80];snprintf(file,sizeof(file),"%s.json",strrchr(argv[2],'/')+1);
    struct rkj_record r;sample(&r);char hex[CFG_BYTES+1],raw[CFG_BYTES+1];
    assert(!rkj_encode(&r,hex));
    int phase=getenv("RHL_TEST_PHASE")?atoi(getenv("RHL_TEST_PHASE")):0;
    if(phase==2) assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
    else strcpy(raw,phase==3?"{\"lx06_extension_intent_v1\":\"bad\"}":"{\"model\":\"kept\"}");
    assert(!fflush(stdout));int saved=dup(1),sink=open("/dev/null",O_WRONLY|O_CLOEXEC);
    assert(saved>=0&&sink>=0&&dup2(sink,1)>=0&&!close(sink));
    rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
    for(int i=0;i<80;i++) {
        put_record(dir,file,raw);directory_checks=fixture_checks=0;
        assert(rhl_call(argc,argv,deps,rhf_original_main,directory_owner,&directory_checks)==(phase?2:0));
        assert(directory_checks==(phase>=2?0:phase?1:2));
        assert(rhf_owner==previous&&rhf_owner_ctx==previous_ctx&&fds()==before+2);
        directory_released();
    }
    assert(!fflush(stdout)&&dup2(saved,1)>=0&&!close(saved)&&!close(dir)&&fds()==before);
    printf("directory_cycles phase=%d count=80 fd_stable=1 locks_released=1\n",phase);return 0;
}
int main(int argc,char **argv) {
    if(argc>=7&&(!strcmp(argv[1],"--fixture-directory")||!strcmp(argv[1],"--fixture-directory-cycles")||
                  !strcmp(argv[1],"--fixture-directory-legacy"))) {
        fixture_scripts=argv[2];fixture_wake=argv[3];fixture_locks=argv[4];fixture_selected=argv[6];
        struct rhl_dependencies deps={{fixture_scripts,fixture_wake},fixture_locks};
        int before=fds(),rc;rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
        if(!strcmp(argv[1],"--fixture-directory-cycles")) return directory_cycles(argc-4,argv+4,&deps);
        if(!strcmp(argv[1],"--fixture-directory-legacy")) {
            /* Previous source adapter truly lacks the new peer view. This
             * negative control injects peers without calling new lock asserts. */
            rc=rhd_call(argc-4,argv+4,&deps.source,rhf_original_main,directory_legacy_owner,&directory_checks);
        } else rc=rhl_call(argc-4,argv+4,&deps,rhf_original_main,
            getenv("RHD_TEST_NO_OWNER")?NULL:directory_owner,&directory_checks);
        assert(!rhl_active&&!rhd_active&&!rkm_active&&!rhc_active&&fds()==before);
        assert(rhf_owner==previous&&rhf_owner_ctx==previous_ctx);
        if(getenv("RHD_TEST_NO_MUTATION")) assert(ctl_renames==(getenv("RHCTL_TEST_RENAME_FAIL")?1:0)&&!ctl_dir_syncs&&!run_execs);
        if(getenv("RHL_TEST_CHECKS")) assert(directory_checks==atoi(getenv("RHL_TEST_CHECKS")));
        if(getenv("RHD_TEST_CHECKS")) assert(fixture_checks==atoi(getenv("RHD_TEST_CHECKS")));
        return rc;
    }
    return rhl_inherited_driver(argc,argv);
}
