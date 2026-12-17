/* Synthetic faults around actual host syscalls. No executor or runtime reset. */
static int rku_fault,rku_calls;
static int rku_trace[8];
static void rku_step(int step) {assert(rku_calls<8);rku_trace[rku_calls++]=step;}
static int rku_chown(int fd,uid_t uid,gid_t gid) {
    rku_step(1);
    if(rku_fault==1) {errno=EIO;return -1;}
    int rc=fchown(fd,uid,gid);
    if(!rc&&rku_fault==8) {assert(pwrite(fd,"!",1,0)==1);}
    if(!rc&&rku_fault==2) {errno=EIO;return -1;}
    return rc;
}
static int rku_rename(int from,const char *name,int to,const char *dest) {
    rku_step(3);
    if(rku_fault==4) {errno=EIO;return -1;}
    int rc=renameat(from,name,to,dest);
    if(!rc&&rku_fault==7) {
        assert(!renameat(to,dest,to,"saved-input"));
        int fd=openat(to,dest,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        assert(fd>=0&&write(fd,"foreign",7)==7&&!close(fd));
    }
    if(!rc&&rku_fault==5) {errno=EIO;return -1;}
    return rc;
}
static int rku_sync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    int step=S_ISDIR(st.st_mode)?4:2;rku_step(step);
    if((step==2&&rku_fault==3)||(step==4&&rku_fault==6)) {errno=EIO;return -1;}
    return fsync(fd);
}
int rku_test_publish(const struct rec_extension_running *v) {return rec_extension_forward_input(v);}
void rku_test_fault(int fault) {
    assert(!rxr_active&&fault>=0&&fault<=8);rku_fault=fault;rku_calls=0;
    memset(rku_trace,0,sizeof(rku_trace));
}
int rku_test_value(int key) {
    struct rkp_owner *p=rkp_pending;if(!p) return -1;
    switch(key) {
    case 0:return p->publish_attempted;case 1:return p->publish_busy;
    case 2:return p->publish_owned;case 3:return p->publish_renamed;
    case 4:return p->publish_durable;case 5:return p->publish_uncertain;
    case 6:return p->publish_failed;case 7:return rku_calls;
    default:assert(0);return -1;
    }
}
int rku_test_trace(int index) {assert(index>=0&&index<8);return rku_trace[index];}
void rku_native_verify(void) {
    struct rkp_owner *p=rkp_pending;if(!p) return;
    assert(p->publish_attempted&&!p->publish_busy&&p->publish_owned&&
        p->publish_renamed&&p->publish_durable&&!p->publish_uncertain&&!p->publish_failed);
    assert(!rkp_audit()&&!strcmp(p->input_name,"input.json"));
    assert(p->input_stat.st_uid==p->job.uid&&p->input_stat.st_gid==p->job.uid);
    assert(p->directory.st_uid==0&&(p->directory.st_mode&07777)==0700&&p->state_stat.st_uid==0);
    assert(rku_calls==4&&!memcmp(rku_trace,(int[]){1,2,3,4},4*sizeof(int)));
}
