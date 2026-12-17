/* Extend the existing real HTTP/admission fixture, no new runtime owners. */
#ifndef WEB_UPLOAD_HTTP_NO_MAIN
#define UPLOAD_BACKUP_MAIN 1
#define main ub_admission_main
#endif
#include "test-web-upload-admission.c"
#ifdef UPLOAD_BACKUP_MAIN
#undef main
#endif
static int ub_fault_kind,ub_fault_at,ub_mkdirs,ub_chmods;
static void upload_backup_event(unsigned stage) { uh_inject(300+(int)stage); }
int __real_mkdirat(int,const char *,mode_t);
int __wrap_mkdirat(int fd,const char *name,mode_t mode) {
    if(upload_backup_active&&++ub_mkdirs==ub_fault_at&&ub_fault_kind==1) { errno=EIO;return -1; }
    return __real_mkdirat(fd,name,mode);
}
int __real_fchmod(int,mode_t);
int __wrap_fchmod(int fd,mode_t mode) {
    if(upload_backup_active&&++ub_chmods==ub_fault_at&&ub_fault_kind==2) { errno=EIO;return -1; }
    return __real_fchmod(fd,mode);
}
void ub_faults(int kind,int at) { ub_fault_kind=kind;ub_fault_at=at;ub_mkdirs=ub_chmods=0; }
long ub_value(int key) {
    switch(key) {
    case 0:return upload_backup_active!=NULL;
    case 1:return ub_mkdirs;case 2:return ub_chmods;
    default:return -999;
    }
}
int ub_probe_foreign_fd(int fd) {
    struct stat st;int rejected=0;
    if(upload_backup_statat(fd,"deploy.sh",&st,AT_SYMLINK_NOFOLLOW)<0&&errno==ESTALE) rejected++;
    if(upload_backup_fsync(fd)<0&&errno==ESTALE) rejected++;
    if(upload_backup_mkdirat(fd,"unexpected",0700)<0&&errno==ESTALE) rejected++;
    if(upload_backup_openat(fd,"unexpected",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)<0&&errno==ESTALE) rejected++;
    if(upload_backup_leaf_chmod(fd,0700)<0&&errno==ESTALE) rejected++;
    if(upload_backup_root_chmod(fd,0700)<0&&errno==ESTALE) rejected++;
    return rejected;
}
#ifdef UPLOAD_BACKUP_MAIN
static int ub_stage,ub_kind,ub_changed;
static void ub_event(int stage) {
    if(stage!=ub_stage||ub_changed) return;
    ub_changed=1;
    if(ub_kind==1) { if(chmod(BKDIR,0755)) abort(); }
    else if(ub_kind==2) { if(chmod(BKDIR "/upload.sh",0755)) abort(); }
    else if(ub_kind==3) {
        if(rename(BKDIR "/upload.sh",BKDIR "/moved-leaf")||mkdir(BKDIR "/upload.sh",0700)) abort();
    } else abort();
}
int main(void) {
    /* The old admission/fault matrix also executes with this opt-in enabled. */
    int rc=ub_admission_main();if(rc) return rc;
    const int stages[]={301,310,312,313,320,321,322,323,330};
    int before=ua_fds(),cases=0;
    for(int round=0;round<20;round++) {
        for(size_t i=0;i<sizeof(stages)/sizeof(stages[0]);i++) for(int action=1;action<=5;action++) {
            if(ua_prepare()) return 20;
            uh_config(stages[i],action,0,0);
            if(ua_attempt()||!uh_seen||!uh_out.managed_result||upload_backup_active||ua_fds()!=before) return 21;
            cases++;
        }
        for(ub_kind=1;ub_kind<=3;ub_kind++) for(int phase=0;phase<3;phase++) {
            if(ua_prepare()||chmod(BKDIR,0700)||chmod(BKDIR "/upload.sh",0700)) return 22;
            ub_stage=phase==0?322:phase==1?20:330;ub_changed=0;uh_event=ub_event;
            if(ua_attempt()||!ub_changed||!uh_out.managed_result||upload_backup_active||ua_fds()!=before) return 23;
            if(ub_kind==3) { if(rmdir(BKDIR "/upload.sh")||rename(BKDIR "/moved-leaf",BKDIR "/upload.sh")) return 24; }
            if(chmod(BKDIR,0700)||chmod(BKDIR "/upload.sh",0700)) return 25;
            cases++;
        }
        for(int fault=1;fault<=2;fault++) {
            if(ua_prepare()) return 26;
            ub_faults(2,fault);
            if(ua_attempt()||!uh_out.managed_result||upload_backup_active||ua_fds()!=before) return 27;
            ub_faults(0,0);cases++;
        }
    }
    printf("backup rounds=20 cases=%d fd_stable=1\n",cases);return 0;
}
#endif
