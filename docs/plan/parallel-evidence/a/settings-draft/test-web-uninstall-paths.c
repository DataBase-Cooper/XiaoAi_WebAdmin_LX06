/* Synthetic events only. All actual writes remain in class-owned TMP. */
#ifndef LX06_UNINSTALL_PATHS_FIXTURE
#error "path tests are fixture-only"
#endif
static int paths_dependency(void *ctx) {
    (void)ctx;
    if(u_event) u_event(2000+(uninstall_active&&uninstall_active->paths?
                             (int)uninstall_active->paths->depth:0));
    return 0;
}
int uninst_paths_begin(int fd) {
    int rc=uninst_begin(fd);
    if(!rc) u_request.dependency=paths_dependency;
    return rc;
}
int uninst_paths_release_refused(void) { return uninstall_paths_last_release_refused; }
#ifndef WEB_UNINSTALL_PATHS_NO_MAIN
static int paths_attack_kind,paths_attack_fired,paths_attack_error;
static void paths_attack(int event) {
    int target=paths_attack_kind<2?1004:2000+paths_attack_kind-1;
    if(event!=target||paths_attack_fired) return;
    paths_attack_fired=1;
    if(paths_attack_kind<2) {
        if(rename(WEB_META_DIR "/.deploy.lock",WEB_META_DIR "/owned-marker")||
           u_write(WEB_META_DIR "/.deploy.lock","uninstall.sh\n",0600)) paths_attack_error=1;
    } else if(paths_attack_kind==2) {
        if(rename(BKDIR "/uninstall.sh",BKDIR "/owned-tree")||
           mkdir(BKDIR "/uninstall.sh",0700)||
           u_write(BKDIR "/uninstall.sh/keep","replacement",0600)) paths_attack_error=1;
    } else {
        if(rename(BKDIR "/uninstall.sh/child",BKDIR "/uninstall.sh/owned-child")||
           mkdir(BKDIR "/uninstall.sh/child",0700)||
           u_write(BKDIR "/uninstall.sh/child/keep","replacement",0600)) paths_attack_error=1;
    }
}
static int paths_attack_case(int kind) {
    if(u_seed()) return 40;
    int sockets[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sockets)) return 41;
    uninst_config(0,0,1,0,0,kind==1?4:0);
    if(uninst_paths_begin(sockets[0])) return 42;
    paths_attack_kind=kind;paths_attack_fired=paths_attack_error=0;u_event=paths_attack;
    int removed=777,sync=888;
    int rc=uninst_run("uninstall.sh",u_review,&removed,&sync);
    u_event=NULL;close(sockets[0]);close(sockets[1]);
    if(rc||removed||sync||!paths_attack_fired||paths_attack_error||u_slot.active||u_lock_errors) return 43;
    if(kind<2) {
        if(!uninstall_paths_last_release_refused||access(WEB_META_DIR "/owned-marker",F_OK)||
           access(WEB_META_DIR "/.deploy.lock",F_OK)||u_status!=(kind?409:503)) return 44;
        if(unlink(WEB_META_DIR "/.deploy.lock")||unlink(WEB_META_DIR "/owned-marker")) return 45;
    } else {
        if(uninstall_paths_last_release_refused||u_status!=503||
           !access(WEB_META_DIR "/.deploy.lock",F_OK)) return 46;
        if(kind==2) {
            if(access(BKDIR "/owned-tree/child/evidence",F_OK)||
               unlink(BKDIR "/uninstall.sh/keep")||rmdir(BKDIR "/uninstall.sh")||
               rename(BKDIR "/owned-tree",BKDIR "/uninstall.sh")) return 47;
        } else {
            if(access(BKDIR "/uninstall.sh/owned-child/evidence",F_OK)||
               unlink(BKDIR "/uninstall.sh/child/keep")||rmdir(BKDIR "/uninstall.sh/child")||
               rename(BKDIR "/uninstall.sh/owned-child",BKDIR "/uninstall.sh/child")) return 48;
        }
    }
    return 0;
}
int main(void) {
    int before=u_fdcount(),cases=0;
    for(int i=0;i<20;i++) {
        int maximum=0,ignored=0,rc=u_case(0,0,&maximum);if(rc) return rc;
        cases++;
        for(int stage=1;stage<=12;stage++) {
            rc=u_case(stage,0,&ignored);if(rc) return rc;
            if(uninstall_paths_last_release_refused||u_fdcount()!=before) return 30;
            cases++;
        }
        for(int at=1;at<=maximum;at++) {
            rc=u_case(1000+at,0,&ignored);if(rc) return rc;
            if(uninstall_paths_last_release_refused||u_fdcount()!=before) return 31;
            cases++;
            rc=u_case(0,at,&ignored);if(rc) return rc;
            if(uninstall_paths_last_release_refused||u_fdcount()!=before) return 32;
            cases++;
        }
        for(int kind=0;kind<4;kind++) {
            rc=paths_attack_case(kind);if(rc) return rc;
            if(u_fdcount()!=before) return 34;
            cases++;
        }
        if(u_fdcount()!=before) return 33;
    }
    printf("20 guarded uninstall owners x cancellation/fsync/identity attack matrix = %d; fd stable\n",cases);
    return 0;
}
#endif
