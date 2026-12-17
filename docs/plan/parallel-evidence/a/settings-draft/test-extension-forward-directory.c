/* Synthetic faults around actual Linux directory operations; inert jobs. */
static int rkw_fault,rkw_calls,rkw_trace[3];
static void rkw_step(int step) {assert(rkw_calls<3);rkw_trace[rkw_calls++]=step;}
static int rkw_chown(int fd,uid_t uid,gid_t gid) {
    rkw_step(1);
    if(rkw_fault==1) {errno=EIO;return -1;}
    int rc=fchown(fd,uid,gid);
    if(!rc&&rkw_fault==4) assert(!fchmod(fd,0750));
    if(!rc&&rkw_fault==5) assert(!fchown(fd,uid,uid+1));
    if(!rc&&rkw_fault==6) assert(pwrite(rkp_pending->input,"!",1,0)==1);
    if(!rc&&rkw_fault==7) assert(pwrite(rkp_pending->state,"!",1,0)==1);
    if(!rc&&rkw_fault==8) {
        int foreign=openat(fd,"foreign",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        assert(foreign>=0&&write(foreign,"foreign",7)==7&&!close(foreign));
    }
    if(!rc&&rkw_fault==2) {errno=EIO;return -1;}
    return rc;
}
static int rkw_sync(int fd) {
    assert(fd==rkp_pending->dir);rkw_step(2);
    if(rkw_fault==3) {errno=EIO;return -1;}
    return fsync(fd);
}
int rkw_test_publish(const struct rec_extension_running *v) {return rec_extension_forward_directory(v);}
void rkw_test_fault(int fault) {
    assert(!rxr_active&&!rxd_root_hook&&fault>=0&&fault<=8);
    rkw_fault=fault;rkw_calls=0;memset(rkw_trace,0,sizeof(rkw_trace));
}
int rkw_test_value(int key) {
    struct rkp_owner *p=rkp_pending;
    if(key==7) return rxd_root_hook!=NULL;
    if(key==8) return p&&(p->directory_input_root!=NULL||p->directory_catalog_root!=NULL);
    if(key==9) return p&&p->directory_input_root&&p->directory_catalog_root&&
        ctl_store_identity(&p->directory_input_root->stats[p->directory_input_root->count],&p->directory_original)&&
        ctl_store_identity(&p->directory_catalog_root->stats[p->directory_catalog_root->count],&p->directory_original);
    if(!p) return -1;
    switch(key) {
    case 0:return p->directory_attempted;case 1:return p->directory_busy;
    case 2:return p->directory_owned;case 3:return p->directory_durable;
    case 4:return p->directory_uncertain;case 5:return p->directory_failed;
    case 6:return rkw_calls;
    default:assert(0);return -1;
    }
}
int rkw_test_trace(int index) {assert(index>=0&&index<3);return rkw_trace[index];}
void rkw_native_verify(void) {
    struct rkp_owner *p=rkp_pending;if(!p) return;
    assert(p->publish_durable&&!p->publish_uncertain&&!p->publish_failed);
    assert(p->state_durable&&!p->state_uncertain&&!p->state_failed);
    assert(p->directory_attempted&&p->directory_owned&&p->directory_durable&&
        !p->directory_busy&&!p->directory_uncertain&&!p->directory_failed&&!rkp_audit());
    assert(!p->directory_input_root&&!p->directory_catalog_root&&!rxd_root_hook);
    assert(p->directory.st_uid==p->job.uid&&p->directory.st_gid==p->job.uid&&
        (p->directory.st_mode&07777)==0700&&p->directory_original.st_uid==0);
    assert(p->input_stat.st_uid==p->job.uid&&p->input_stat.st_gid==p->job.uid&&
        p->state_stat.st_uid==p->job.uid&&p->state_stat.st_gid==p->job.uid);
    assert(!strcmp(p->input_name,"input.json")&&!strcmp(p->state_name,"state.json"));
    assert(rku_calls==4&&!memcmp(rku_trace,(int[]){1,2,3,4},4*sizeof(int)));
    assert(rkv_calls==3&&!memcmp(rkv_trace,(int[]){1,2,3},3*sizeof(int)));
    assert(rkw_calls==2&&!memcmp(rkw_trace,(int[]){1,2},2*sizeof(int)));
}
static unsigned rkw_fixture_resets;
unsigned rkw_fixture_reset_count(void) {return rkw_fixture_resets;}
void rkw_fixture_reset(int dir) {
    /* Original native harness reuses one synthetic workspace. Only AFTER
     * peer destruction, responsibility audit/disposal and all source releases
     * may the test reset it. This is never called by the implementation. */
    assert(!rkp_pending&&!rxr_active&&!rxi_active&&!rxs_active&&!rxd_root_hook&&
        !rec_unbind_active&&!rec_extension_handoff_active&&!rec_extension_admission_active);
    struct stat st;assert(!fstat(dir,&st)&&st.st_uid==61000&&st.st_gid==61000&&
        (st.st_mode&07777)==0700);
    assert(!fchown(dir,0,0));rkw_fixture_resets++;
}
