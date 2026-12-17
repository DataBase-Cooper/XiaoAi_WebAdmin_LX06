/* Synthetic host owner and fault injections. No production permission. */
#include "records-inherited-driver.generated.h"
#include "extension-helper-records.inc"
static void records_change(const char *mode) {
    char path[4096];snprintf(path,sizeof(path),"%s/orphan.json",LX06_SETTINGS_DIR);
    if(!strcmp(mode,"body")) source_flip(path);
    else if(!strcmp(mode,"replace")) source_replace(path);
    else if(!strcmp(mode,"remove")) assert(!unlink(path));
    else if(!strcmp(mode,"mode")) assert(!chmod(path,0640));
    else if(!strcmp(mode,"add")) {
        int dir=cfg_store_open(0);assert(dir>=0);put_record(dir,"new-orphan.json","{}");assert(!close(dir));
    } else if(!strcmp(mode,"nested")) {
        struct rhm_dependencies d={{fixture_scripts,fixture_wake},fixture_locks,meta_temp,meta_persist,meta_root};
        char *args[]={"nested","forget",(char *)fixture_selected,NULL};
        assert(rhn_call(3,args,&d,rhf_original_main,meta_owner,&meta_checks)==2);
    } else assert(0);
}
static int records_owner(int dir,int lock,const char *name,void *ctx) {
    int rc=meta_owner(dir,lock,name,ctx);if(rc) return rc;
    const char *mode=getenv("RHN_TEST_MODE");
    int at=getenv("RHN_TEST_AT")?atoi(getenv("RHN_TEST_AT")):1;
    if(mode&&meta_checks==at) records_change(mode);
    return 0;
}
int __wrap_fsync(int fd) {
    int rc=rhn_previous_fsync(fd);struct stat st;assert(!fstat(fd,&st));
    const char *mode=getenv(S_ISDIR(st.st_mode)?"RHN_AFTER_DIR_SYNC":"RHN_AFTER_FILE_SYNC");
    if(mode) records_change(mode);
    return rc;
}
static int records_cycles(int argc,char **argv,const struct rhm_dependencies *d) {
    int before=fds(),dir=cfg_store_open(0);assert(dir>=0);
    char file[80];snprintf(file,sizeof(file),"%s.json",strrchr(argv[2],'/')+1);
    assert(!fflush(stdout));int saved=dup(1),sink=open("/dev/null",O_WRONLY|O_CLOEXEC);
    assert(saved>=0&&sink>=0&&dup2(sink,1)>=0&&!close(sink));
    rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
    int expected=getenv("RHN_REFUSAL")?2:0;
    for(int i=0;i<80;i++) {
        put_record(dir,file,"{\"model\":\"kept\"}");meta_checks=fixture_checks=0;
        assert(rhn_call(argc,argv,d,rhf_original_main,records_owner,&meta_checks)==expected);
        assert(!rhn_active&&!rhm_active&&!web_active&&rhf_owner==previous&&rhf_owner_ctx==previous_ctx&&fds()==before+2);
        directory_released();
    }
    assert(!fflush(stdout)&&dup2(saved,1)>=0&&!close(saved)&&!close(dir)&&fds()==before);
    printf("records_cycles count=80 refusal=%d fd_stable=1 locks_released=1\n",!!expected);return 0;
}
int main(int argc,char **argv) {
    if(argc>=10&&!strncmp(argv[1],"--fixture-webcatalog",20)&&!getenv("RHN_LEGACY")) {
        meta_temp=argv[2];meta_persist=argv[3];meta_root=argv[4];
        fixture_wake=argv[5];fixture_locks=argv[6];fixture_scripts=argv[7];fixture_selected=argv[9];
        struct rhm_dependencies d={{fixture_scripts,fixture_wake},fixture_locks,meta_temp,meta_persist,meta_root};
        if(!strcmp(argv[1],"--fixture-webcatalog-cycles")) return records_cycles(argc-7,argv+7,&d);
        int before=fds();rhf_owner_check previous=rhf_owner;void *previous_ctx=rhf_owner_ctx;
        int rc=rhn_call(argc-7,argv+7,&d,rhf_original_main,getenv("RHD_TEST_NO_OWNER")?NULL:records_owner,&meta_checks);
        assert(!rhn_active&&!rhm_active&&!web_active&&!rhd_active&&!rkm_active&&!rhc_active&&fds()==before);
        assert(rhf_owner==previous&&rhf_owner_ctx==previous_ctx);
        if(getenv("RHD_TEST_NO_MUTATION")) assert(!ctl_renames&&!ctl_dir_syncs&&!run_execs);
        if(getenv("RHM_CHECKS")) assert(meta_checks==atoi(getenv("RHM_CHECKS")));
        directory_released();return rc;
    }
    return rhn_inherited_driver(argc,argv);
}
