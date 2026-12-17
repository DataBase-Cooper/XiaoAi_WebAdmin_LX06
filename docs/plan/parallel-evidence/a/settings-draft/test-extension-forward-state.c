/* Synthetic faults around real Linux file operations; no job executor. */
static int rkv_fault,rkv_calls,rkv_trace[4];
static void rkv_step(int step) {assert(rkv_calls<4);rkv_trace[rkv_calls++]=step;}
static int rkv_chown(int fd,uid_t uid,gid_t gid) {
    rkv_step(1);
    if(rkv_fault==1) {errno=EIO;return -1;}
    int rc=fchown(fd,uid,gid);
    if(!rc&&rkv_fault==5) assert(pwrite(fd,"!",1,0)==1);
    if(!rc&&rkv_fault==6) {
        assert(!renameat(rkp_pending->dir,"state.json",rkp_pending->dir,"saved-state"));
        int foreign=openat(rkp_pending->dir,"state.json",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        assert(foreign>=0&&write(foreign,"foreign",7)==7&&!close(foreign));
    }
    if(!rc&&rkv_fault==7) assert(!fchmod(fd,0640));
    if(!rc&&rkv_fault==8) assert(!fchown(fd,uid,uid+1));
    if(!rc&&rkv_fault==2) {errno=EIO;return -1;}
    return rc;
}
static int rkv_sync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    int step=S_ISDIR(st.st_mode)?3:2;rkv_step(step);
    if((step==2&&rkv_fault==3)||(step==3&&rkv_fault==4)) {errno=EIO;return -1;}
    return fsync(fd);
}
int rkv_test_publish(const struct rec_extension_running *v) {return rec_extension_forward_state(v);}
void rkv_test_fault(int fault) {
    assert(!rxr_active&&fault>=0&&fault<=8);rkv_fault=fault;rkv_calls=0;
    memset(rkv_trace,0,sizeof(rkv_trace));
}
int rkv_test_value(int key) {
    struct rkp_owner *p=rkp_pending;if(!p) return -1;
    switch(key) {
    case 0:return p->state_attempted;case 1:return p->state_busy;
    case 2:return p->state_owned;case 3:return p->state_durable;
    case 4:return p->state_uncertain;case 5:return p->state_failed;
    case 6:return rkv_calls;default:assert(0);return -1;
    }
}
int rkv_test_trace(int index) {assert(index>=0&&index<4);return rkv_trace[index];}
void rkv_native_verify(void) {
    struct rkp_owner *p=rkp_pending;if(!p) return;
    assert(p->publish_durable&&!p->publish_busy&&!p->publish_uncertain&&!p->publish_failed);
    assert(p->state_attempted&&!p->state_busy&&p->state_owned&&p->state_durable&&
        !p->state_uncertain&&!p->state_failed&&!rkp_audit());
    assert(!strcmp(p->input_name,"input.json")&&!strcmp(p->state_name,"state.json"));
    assert(p->input_stat.st_uid==p->job.uid&&p->input_stat.st_gid==p->job.uid&&
        p->state_stat.st_uid==p->job.uid&&p->state_stat.st_gid==p->job.uid);
    assert((p->state_stat.st_mode&07777)==0600&&p->directory.st_uid==0&&
        p->directory.st_gid==0&&(p->directory.st_mode&07777)==0700);
    assert(rku_calls==4&&!memcmp(rku_trace,(int[]){1,2,3,4},4*sizeof(int)));
    assert(rkv_calls==3&&!memcmp(rkv_trace,(int[]){1,2,3},3*sizeof(int)));
}
