/* All paths/environment/injections below are synthetic TEST inputs only. */
#include "source-inherited-driver.generated.h"
#include "extension-helper-source.inc"

static const char *fixture_scripts,*fixture_wake,*fixture_selected;
static int fixture_checks,fixture_injected;
static void source_flip(const char *path) {
    int fd=open(path,O_RDWR|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    struct stat st;assert(!fstat(fd,&st)&&st.st_size>0);
    char c;assert(pread(fd,&c,1,st.st_size-1)==1);c^=1;
    assert(pwrite(fd,&c,1,st.st_size-1)==1&&!close(fd));
}
static void source_replace(const char *path) {
    char parked[4096];assert(snprintf(parked,sizeof(parked),"%s.parked",path)<(int)sizeof(parked));
    assert(!rename(path,parked));
    int in=open(parked,O_RDONLY|O_CLOEXEC),out=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    assert(in>=0&&out>=0);char block[1024];ssize_t n;
    while((n=read(in,block,sizeof(block)))>0) assert(write(out,block,(size_t)n)==n);
    assert(n==0&&!close(in)&&!close(out));
}
static int source_owner(int dir,int lock,const char *name,void *ctx) {
    assert(ctx==&fixture_checks&&!strcmp(name,strrchr(fixture_selected,'/')+1));
    assert(!cfg_store_lock_valid(dir,lock));fixture_checks++;
    const char *mode=getenv("RHD_TEST_MODE");
    int at=getenv("RHD_TEST_AT")?atoi(getenv("RHD_TEST_AT")):1;
    if(!mode||fixture_checks!=at) return 0;
    fixture_injected++;
    if(!strcmp(mode,"deny")) return -1;
    if(!strcmp(mode,"script_tail")) source_flip(fixture_selected);
    else if(!strcmp(mode,"script_reupload")) source_replace(fixture_selected);
    else if(!strcmp(mode,"script_mode")) assert(!chmod(fixture_selected,0644+0020));
    else if(!strcmp(mode,"wake_bytes")) {
        char path[4096];snprintf(path,sizeof(path),"%s/wakeword.conf",fixture_wake);source_flip(path);
    } else if(!strcmp(mode,"binding_appears")) {
        int wake=open(fixture_wake,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(wake>=0);
        put_record(wake,"official_bind","synthetic.sh\n");assert(!close(wake));
    } else if(!strcmp(mode,"wake_reupload")) {
        char path[4096];snprintf(path,sizeof(path),"%s/official_xiaoai",fixture_wake);source_replace(path);
    } else if(!strcmp(mode,"wake_disappears")) {
        char path[4096];snprintf(path,sizeof(path),"%s/official_xiaoai",fixture_wake);assert(!unlink(path));
    } else if(!strcmp(mode,"scripts_root")||!strcmp(mode,"store_root")||!strcmp(mode,"wake_root")) {
        const char *root=!strcmp(mode,"scripts_root")?fixture_scripts:
            !strcmp(mode,"store_root")?LX06_SETTINGS_DIR:fixture_wake;
        char parked[4096];snprintf(parked,sizeof(parked),"%s.parked",root);
        assert(!rename(root,parked)&&!mkdir(root,0700));
    } else if(!strcmp(mode,"ancestor_mode")) {
        char parent[4096];strcpy(parent,fixture_scripts);*strrchr(parent,'/')=0;
        assert(!chmod(parent,0755));
    } else if(!strcmp(mode,"rebind")) rhf_owner=NULL;
    else if(!strcmp(mode,"nested")) {
        struct rhd_dependencies deps={fixture_scripts,fixture_wake};
        char *args[]={"nested","forget",(char *)fixture_selected,NULL};
        assert(rhd_call(3,args,&deps,rhf_original_main,source_owner,ctx)==2);
    } else assert(0);
    return 0;
}
static int source_cycles(int argc,char **argv,const struct rhd_dependencies *deps) {
    int before=fds();rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
    int dir=cfg_store_open(0);assert(dir>=0);char file[80];
    snprintf(file,sizeof(file),"%s.json",strrchr(argv[2],'/')+1);
    assert(!fflush(stdout));int saved=dup(1),sink=open("/dev/null",O_WRONLY|O_CLOEXEC);
    assert(saved>=0&&sink>=0&&dup2(sink,1)>=0&&!close(sink));
    int phase=getenv("RHD_TEST_CYCLE_PHASE")?atoi(getenv("RHD_TEST_CYCLE_PHASE")):0;
    struct rkj_record sample_record;sample(&sample_record);char hex[CFG_BYTES+1],raw[CFG_BYTES+1];
    if(phase==2) {
        assert(!rkj_encode(&sample_record,hex));
        assert(snprintf(raw,sizeof(raw),"{\"%s\":\"%s\"}",RKI_KEY,hex)<(int)sizeof(raw));
    } else strcpy(raw,phase==3?"{\"lx06_extension_intent_v1\":\"bad\"}":"{\"model\":\"kept\"}");
    for(int i=0;i<80;i++) {
        put_record(dir,file,raw);
        fixture_checks=fixture_injected=0;
        assert(rhd_call(argc,argv,deps,rhf_original_main,source_owner,&fixture_checks)==(phase?2:0));
        assert(fixture_checks==(phase>=2?0:phase?1:2)&&!rhd_active&&!rkm_active&&!rhc_active);
        if(phase) {char after[CFG_BYTES+1];assert(cfg_store_read(dir,strrchr(argv[2],'/')+1,after)==1&&!strcmp(after,raw));}
        assert(rhf_owner==previous&&rhf_owner_ctx==previous_ctx&&fds()==before+2);
        /* One settings dir and saved stdout are intentionally held here. */
    }
    assert(!fflush(stdout)&&dup2(saved,1)>=0&&!close(saved)&&!close(dir));
    assert(fds()==before);printf("source_cycles phase=%d count=80 fd_stable=1 binding_restored=1\n",phase);return 0;
}
int main(int argc,char **argv) {
    if(argc>=6&&(!strcmp(argv[1],"--fixture-source")||!strcmp(argv[1],"--fixture-source-legacy")||
                  !strcmp(argv[1],"--fixture-source-cycles"))) {
        fixture_scripts=argv[2];fixture_wake=argv[3];fixture_selected=argv[5];
        struct rhd_dependencies deps={fixture_scripts,fixture_wake};
        int before=fds(),rc;
        if(!strcmp(argv[1],"--fixture-source-cycles")) return source_cycles(argc-3,argv+3,&deps);
        if(!strcmp(argv[1],"--fixture-source-legacy")) {
            rhf_owner=source_owner;rhf_owner_ctx=&fixture_checks;rc=rhf_original_main(argc-3,argv+3);
        } else rc=rhd_call(argc-3,argv+3,&deps,rhf_original_main,
            getenv("RHD_TEST_NO_OWNER")?NULL:source_owner,&fixture_checks);
        assert(!rhd_active&&!rkm_active&&!rhc_active&&fds()==before);
        if(getenv("RHD_TEST_NO_MUTATION")) assert(ctl_renames==(getenv("RHCTL_TEST_RENAME_FAIL")?1:0)&&!ctl_dir_syncs&&!run_execs);
        if(getenv("RHCTL_TEST_DIR_FSYNC_FAIL")) assert(ctl_file_syncs==1&&ctl_renames==1&&ctl_dir_syncs==1&&rc==3);
        if(getenv("RHCTL_TEST_FILE_FSYNC_FAIL")) assert(ctl_file_syncs==1&&!ctl_renames&&!ctl_dir_syncs&&rc==2);
        if(getenv("RHCTL_TEST_RENAME_FAIL")) assert(ctl_file_syncs==1&&ctl_renames==1&&!ctl_dir_syncs&&rc==2);
        if(getenv("RHD_TEST_CHECKS")) assert(fixture_checks==atoi(getenv("RHD_TEST_CHECKS")));
        if(getenv("RHD_TEST_NO_OWNER")) assert(!fixture_checks);
        return rc;
    }
    return rhd_inherited_driver(argc,argv);
}
