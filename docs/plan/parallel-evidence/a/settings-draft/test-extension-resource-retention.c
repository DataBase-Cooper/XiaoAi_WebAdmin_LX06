/* Synthetic diagnostics/disposal only. No callable runtime release. */
int rkp_test_arm(int fault) {
    if(rkp_pending||rxr_active||fault<0||fault>4) return -1;
    rkp_enabled=1;rkp_fault=fault;rkp_duplicates=0;rkp_attempts=0;return 0;
}
int rkp_test_value(int key) {
    struct rkp_owner *p=rkp_pending;
    switch(key) {
    case 0:return !!p;case 1:return rkp_attempts;case 2:return rkp_duplicates;
    case 3:return p?p->captured:0;case 4:return p?p->input_deferred:0;
    case 5:return p?p->state_deferred:0;case 6:return p?p->input:-1;
    case 7:return p?p->state:-1;case 8:return p?p->dir:-1;
    default:assert(0);return -1;
    }
}
int rkp_test_audit(void) {return rkp_audit();}
int64_t rkp_test_identity(int key) {
    struct rkp_owner *p=rkp_pending;if(!p) return -1;
    switch(key) {
    case 0:return p->intent.deadline_ms;case 1:return p->intent.keeper.pid;
    case 2:return (int64_t)p->intent.keeper.start_ticks;case 3:return p->job.pid;
    case 4:return (int64_t)p->job.start_ticks;case 5:return p->job.uid;
    default:assert(0);return -1;
    }
}
void rkp_fixture_discard(void) {
    /* Test teardown requires the inert peer be destroyed/reset first. No
     * unlink here: the owning test explicitly removes its synthetic files. */
    assert(!rxr_active&&!rxi_active&&!rxs_active);
    if(rkp_pending) rkp_close_private(rkp_pending);
    rkp_pending=NULL;rkp_enabled=0;rkp_fault=0;rkp_duplicates=0;rkp_attempts=0;
}
static unsigned rkp_native_retained;
unsigned rkp_native_counted(void) {return rkp_native_retained;}
void rkp_native_dispose(void) {
    /* Native synthetic peer was reset by the harness. Never a runtime path. */
    struct rkp_owner *p=rkp_pending;
    if(p) {
        assert(!rkp_audit()&&p->captured&&p->input_deferred&&p->state_deferred);
        assert(!p->input_owner&&!p->state_owner&&rkp_attempts==1);
        assert((fcntl(p->input,F_GETFD)&FD_CLOEXEC)&&(fcntl(p->state,F_GETFD)&FD_CLOEXEC));
        assert(!unlinkat(p->dir,p->input_name,0)&&!unlinkat(p->dir,p->state_name,0));
        rkp_native_retained++;
    }
    rkp_fixture_discard();
}
