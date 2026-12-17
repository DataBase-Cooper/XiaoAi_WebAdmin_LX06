/* All paths, files, environment switches and owner claims are TEST ONLY. */
#include "webcatalog-inherited-driver.generated.h"
#include "extension-helper-webcatalog.inc"
static const char *meta_temp,*meta_persist,*meta_root;
static int meta_checks;
static void meta_change(const char *mode) {
    char path[4096];const char *root=meta_temp,*leaf="peer.sh";
    if(!strncmp(mode,"persist_",8)) {root=meta_persist;mode+=8;}
    else if(!strncmp(mode,"meta_",5)) {root=meta_root;leaf=".appmeta";mode+=5;}
    if(!strncmp(mode,"target_",7)) {leaf="synthetic.sh";mode+=7;}
    snprintf(path,sizeof(path),"%s/%s",root,leaf);
    if(!strcmp(mode,"body")) source_flip(path);
    else if(!strcmp(mode,"replace")) source_replace(path);
    else if(!strcmp(mode,"remove")) assert(!unlink(path));
    else if(!strcmp(mode,"mode")) assert(!chmod(path,0640));
    else if(!strcmp(mode,"add")||!strcmp(mode,"appear")) {
        int d=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(d>=0);
        put_record(d,!strcmp(mode,"add")?"added.sh":leaf,"# synthetic\n");assert(!close(d));
    } else if(!strcmp(mode,"root")) {
        char parked[4096];snprintf(parked,sizeof(parked),"%s.parked",root);
        assert(!rename(root,parked)&&!mkdir(root,0700));
    } else if(!strcmp(mode,"record")||!strcmp(mode,"record_replace")) {
        snprintf(path,sizeof(path),"%s/peer.sh.json",LX06_SETTINGS_DIR);
        if(!strcmp(mode,"record_replace")) source_replace(path);
        else source_flip(path);
    } else assert(0);
}
static int meta_owner(int dir,int lock,const char *name,void *ctx) {
    assert(ctx==&meta_checks&&!cfg_store_lock_valid(dir,lock));meta_checks++;
    lock_is_held(dir,".lock");
    if(rhm_active) {
        lock_is_held(rhm_active->wake->locks,"lx06-ww-mutate.lock");
        assert(rhm_active->view->catalog&&rhm_active->view->catalog->used<=WC_BYTES);
    }
    int rc=source_owner(dir,lock,name,&fixture_checks);if(rc) return rc;
    const char *mode=getenv("RHM_TEST_MODE");
    int at=getenv("RHM_TEST_AT")?atoi(getenv("RHM_TEST_AT")):1;
    if(!mode||meta_checks!=at) return 0;
    if(!strcmp(mode,"deny")) return -1;
    if(!strcmp(mode,"nested")) {
        struct rhm_dependencies d={{fixture_scripts,fixture_wake},fixture_locks,meta_temp,meta_persist,meta_root};
        char *args[]={"nested","forget",(char *)fixture_selected,NULL};
        assert(rhm_call(3,args,&d,rhf_original_main,meta_owner,ctx)==2);return 0;
    }
    meta_change(mode);return 0;
}
/* Delegate original fault semantics; inject only after its exact fsync. */
int __wrap_fsync(int fd) {
    int rc=rhm_previous_fsync(fd);struct stat st;assert(!fstat(fd,&st));
    const char *mode=getenv(S_ISDIR(st.st_mode)?"RHM_AFTER_DIR_SYNC":"RHM_AFTER_FILE_SYNC");
    if(mode) meta_change(mode);
    return rc;
}
static int meta_cycles(int argc,char **argv,const struct rhm_dependencies *d) {
    int before=fds(),dir=cfg_store_open(0);assert(dir>=0);
    char raw[CFG_BYTES+1],file[80],hex[CFG_BYTES+1];
    snprintf(file,sizeof(file),"%s.json",strrchr(argv[2],'/')+1);
    struct rkj_record r;sample(&r);assert(!rkj_encode(&r,hex));
    int phase=getenv("RHM_PHASE")?atoi(getenv("RHM_PHASE")):0;
    if(phase==2) assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
    else strcpy(raw,phase==3?"{\"lx06_extension_intent_v1\":\"bad\"}":"{\"model\":\"kept\"}");
    assert(!fflush(stdout));int saved=dup(1),sink=open("/dev/null",O_WRONLY|O_CLOEXEC);
    assert(saved>=0&&sink>=0&&dup2(sink,1)>=0&&!close(sink));
    rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
    for(int i=0;i<80;i++) {
        put_record(dir,file,raw);meta_checks=fixture_checks=0;
        assert(rhm_call(argc,argv,d,rhf_original_main,meta_owner,&meta_checks)==(phase?2:0));
        assert(meta_checks==(phase>=2?0:phase?1:2));
        assert(!rhm_active&&!web_active&&rhf_owner==previous&&rhf_owner_ctx==previous_ctx&&fds()==before+2);
        directory_released();
    }
    assert(!fflush(stdout)&&dup2(saved,1)>=0&&!close(saved)&&!close(dir)&&fds()==before);
    printf("webcatalog_cycles phase=%d count=80 fd_stable=1 locks_released=1\n",phase);return 0;
}
int main(int argc,char **argv) {
    if(argc>=10&&!strncmp(argv[1],"--fixture-webcatalog",20)) {
        meta_temp=argv[2];meta_persist=argv[3];meta_root=argv[4];
        fixture_wake=argv[5];fixture_locks=argv[6];fixture_scripts=argv[7];fixture_selected=argv[9];
        struct rhm_dependencies d={{fixture_scripts,fixture_wake},fixture_locks,meta_temp,meta_persist,meta_root};
        int before=fds(),rc;rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
        if(!strcmp(argv[1],"--fixture-webcatalog-cycles")) return meta_cycles(argc-7,argv+7,&d);
        if(!strcmp(argv[1],"--fixture-webcatalog-legacy")) {
            struct rhl_dependencies old={d.source,d.wake_locks};
            rc=rhl_call(argc-7,argv+7,&old,rhf_original_main,meta_owner,&meta_checks);
        } else rc=rhm_call(argc-7,argv+7,&d,rhf_original_main,getenv("RHD_TEST_NO_OWNER")?NULL:meta_owner,&meta_checks);
        assert(!rhm_active&&!web_active&&!rhl_active&&!rhd_active&&!rkm_active&&!rhc_active&&fds()==before);
        assert(rhf_owner==previous&&rhf_owner_ctx==previous_ctx);
        if(getenv("RHD_TEST_NO_MUTATION")) assert(!ctl_renames&&!ctl_dir_syncs&&!run_execs);
        if(getenv("RHM_CHECKS")) assert(meta_checks==atoi(getenv("RHM_CHECKS")));
        return rc;
    }
    return rhm_inherited_driver(argc,argv);
}
