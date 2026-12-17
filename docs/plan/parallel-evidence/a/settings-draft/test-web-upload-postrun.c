/* Synthetic external owner/executor only. No script runs and no RPC occurs. */
#ifndef WEB_UPLOAD_HTTP_NO_MAIN
#define UPLOAD_POSTRUN_MAIN 1
#define WEB_UPLOAD_HTTP_NO_MAIN
#endif
#include "test-web-upload-backup.c"
static int up_enabled,up_acquires,up_currents,up_releases,up_allowed_calls,up_runs,up_residents;
static int up_allowed=1,up_acquire_fail,up_stale,up_held,up_resident_rc,up_errors,up_rc,up_replay_rc;
static long up_pid=4321;
static struct stat up_identity;
static char up_name[65];
static unsigned up_flags;
static struct upload_post_result up_out;
static int up_drop_proof;
static int up_tamper;
static int up_invalid_count;
static void up_check(void) {
    uh_check_borrow(uh_current);
    if(web_active||upload_marker_active||upload_backup_active||upload_directories_active||upload_preparing)
        up_errors++;
    int dir=cfg_store_open(0),lock=dir<0?-1:openat(dir,".lock",O_WRONLY|O_CLOEXEC);
    if(lock<0||flock(lock,LOCK_EX|LOCK_NB)) up_errors++;
    if(lock>=0) close(lock);
    if(dir>=0) close(dir);
}
static int up_stat(struct stat *st) {
    int dir=app_trusted_dir(APPPERSIST,0755,0);
    if(dir<0) return -1;
    int rc=fstatat(dir,up_name,st,AT_SYMLINK_NOFOLLOW);close(dir);
    return rc||!S_ISREG(st->st_mode)||st->st_nlink!=1?-1:0;
}
static int up_acquire(void *ctx,const struct web_upload_outcome *out,void **token) {
    (void)ctx;up_check();up_acquires++;uh_inject(401);
    if(up_acquire_fail) return -1;
    strcpy(up_name,out->name);
    struct stat current;
    if(!out->commit.valid||up_stat(&current)) return -1;
    up_identity=out->commit.file;
    if(current.st_dev!=up_identity.st_dev||current.st_ino!=up_identity.st_ino||
       current.st_mode!=up_identity.st_mode||current.st_size!=up_identity.st_size||
       current.st_mtim.tv_sec!=up_identity.st_mtim.tv_sec||current.st_mtim.tv_nsec!=up_identity.st_mtim.tv_nsec||
       current.st_ctim.tv_sec!=up_identity.st_ctim.tv_sec||current.st_ctim.tv_nsec!=up_identity.st_ctim.tv_nsec) return -1;
    up_held=1;*token=&up_identity;return 0;
}
static int up_current(void *ctx,void *token) {
    (void)ctx;up_check();up_currents++;uh_inject(402);
    struct stat st;
    return !up_held||token!=&up_identity||up_stale||up_stat(&st)||
        st.st_dev!=up_identity.st_dev||st.st_ino!=up_identity.st_ino||
        st.st_mode!=up_identity.st_mode||st.st_size!=up_identity.st_size||
        st.st_mtim.tv_sec!=up_identity.st_mtim.tv_sec||st.st_mtim.tv_nsec!=up_identity.st_mtim.tv_nsec||
        st.st_ctim.tv_sec!=up_identity.st_ctim.tv_sec||st.st_ctim.tv_nsec!=up_identity.st_ctim.tv_nsec;
}
static void up_release(void *ctx,void *token) {
    (void)ctx;up_check();up_releases++;uh_inject(408);
    if(!up_held||token!=&up_identity) up_errors++;
    up_held=0;
}
static int up_scripts_allowed(void *ctx,void *token) {
    (void)ctx;(void)token;up_check();up_allowed_calls++;uh_inject(403);return up_allowed;
}
static long up_run(void *ctx,void *token,const char *name,unsigned flags,ctl_owner_gate gate,void *gate_ctx) {
    (void)ctx;(void)token;up_check();uh_inject(404);
    uh_inject(405);if(gate(gate_ctx)) return -1;
    if(strcmp(name,up_name)) up_errors++;
    up_flags=flags;up_runs++;return up_pid;
}
static int up_resident(void *ctx,void *token,const char *name,ctl_owner_gate gate,void *gate_ctx) {
    (void)ctx;(void)token;up_check();uh_inject(406);
    uh_inject(407);if(gate(gate_ctx)) return -1;
    if(strcmp(name,up_name)) up_errors++;
    up_residents++;return up_resident_rc;
}
static const struct upload_post_ops up_ops={up_acquire,up_current,up_release,up_scripts_allowed,up_run,up_resident};
static void up_complete(const struct web_upload_outcome *out) {
    if(!up_enabled) return;
    struct web_upload_outcome fixed=*out;
    struct ctl_http_request clone=*uh_request;
    struct upload_post_result untouched={.pid=777};
    if(web_upload_postrun(uh_current,&clone,&fixed,&up_ops,NULL,&untouched)!=-1||untouched.pid!=777)
        up_errors++;
    else up_invalid_count++;
    /* Even an identical copied outcome is not this sink's source object. */
    if(web_upload_postrun(uh_current,uh_request,&fixed,&up_ops,NULL,&untouched)!=-1||untouched.pid!=777)
        up_errors++;
    else up_invalid_count++;
    /* Mutate only the public observation, never the private receipt. */
    if(out!=&uh_out) abort();
    switch(up_tamper) {
    case 0:break;
    case 1:uh_out.run_requested=!uh_out.run_requested;break;
    case 2:uh_out.run_flags|=APP_RUN_ROOT|APP_INSTALL_ROOT|APP_RESIDENT;break;
    case 3:strcpy(uh_out.name,"other.sh");break;
    case 4:uh_out.start_status=uh_out.writer_status=uh_out.managed_result=0;break;
    case 5:uh_out.commit.valid=0;break;
    case 6:memset(&uh_out.commit.file,0,sizeof(uh_out.commit.file));break;
    case 7:memset(uh_out.name,'x',sizeof(uh_out.name));break;
    case 8:uh_out.commit.valid=1;break;
    default:abort();
    }
    if(up_drop_proof) uh_out.commit.valid=0;
    up_rc=web_upload_postrun(uh_current,uh_request,out,&up_ops,NULL,&up_out);
    uh_out=fixed;
    struct upload_post_result sentinel={.pid=777};
    up_replay_rc=web_upload_postrun(uh_current,uh_request,out,&up_ops,NULL,&sentinel);
    if(up_replay_rc!=-1||sentinel.pid!=777) up_errors++;
}
void up_init(void) {
    ua_init();ub_faults(0,0);
    up_enabled=1;up_acquires=up_currents=up_releases=up_allowed_calls=up_runs=up_residents=0;
    up_allowed=1;up_acquire_fail=up_stale=up_held=up_resident_rc=up_errors=0;
    up_rc=up_replay_rc=777;up_pid=4321;up_flags=0;up_name[0]=0;
    up_drop_proof=0;
    up_tamper=0;
    up_invalid_count=0;
    memset(&up_out,0,sizeof(up_out));up_out.pid=777;
}
void up_config(int allowed,int acquire_fail,int stale,long pid,int resident_rc) {
    up_allowed=allowed;up_acquire_fail=acquire_fail;up_stale=stale;up_pid=pid;up_resident_rc=resident_rc;
}
long up_value(int key) {
    switch(key) {
    case 0:return up_rc;case 1:return up_out.pid;case 2:return up_out.refused;
    case 3:return up_out.status;case 4:return up_out.run_flags;case 5:return up_out.resident_attempted;
    case 6:return up_out.resident_result;case 7:return up_acquires;case 8:return up_currents;
    case 9:return up_releases;case 10:return up_allowed_calls;case 11:return up_runs;
    case 12:return up_residents;case 13:return up_held;case 14:return up_errors;
    case 15:return up_flags;case 16:return up_replay_rc;case 17:return upload_post_busy;
    case 18:return up_invalid_count;
    case 19:return upload_post_receipt!=NULL;
    default:return -999;
    }
}
const char *up_error(void) { return up_out.error; }
void up_missing_proof(int value) { up_drop_proof=value; }
void up_mutate_observation(int value) { up_tamper=value; }
int up_early_probe(void) {
    struct upload_post_result out={.pid=777};
    return uh_current&&web_upload_postrun(uh_current,uh_request,&uh_out,&up_ops,NULL,&out)==-1&&out.pid==777;
}
int up_swap_fd(int fd) { return uh_current&&dup2(fd,uh_current->fd)==uh_current->fd?0:-1; }
int up_invalid(void) {
    struct upload_post_result out={.pid=777};
    return web_upload_postrun(&conns[0],NULL,&uh_out,&up_ops,NULL,&out)==-1&&out.pid==777;
}
#ifdef UPLOAD_POSTRUN_MAIN
static int up_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
static int up_native_attempt(int run) {
    int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)||uh_attach(sv[0],sv[1])) return -1;
    const char body[]="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n\r\n#!/bin/sh\r\nexit 2\r\n\r\n--synthetic--\r\n";
    char wire[1024];int n=snprintf(wire,sizeof(wire),"POST /api/apps?%sprofile=resident HTTP/1.1\r\nCookie: webd=offline-session-a\r\nContent-Type: multipart/form-data; boundary=synthetic\r\nContent-Length: %zu\r\n\r\n%s",run?"run=1&":"",sizeof(body)-1,body);
    if(write(sv[1],wire,(size_t)n)!=n) return -1;
    uh_receive();if(fcntl(sv[0],F_GETFD)>=0) close(sv[0]);
    char response[2048];ssize_t got=read(sv[1],response,sizeof(response));close(sv[1]);
    return (got<=0&&uh_action!=6)||up_errors||up_held||upload_post_busy||upload_post_receipt||uh_errors||uh_lock_errors||
        conns[0].fd!=-1||conns[0].buf||web_conn_owners[0].slot.active||web_conn_owners[0].borrowed?-1:0;
}
int main(void) {
    uh_first_init();
    int token=open(SESSFILE,O_WRONLY|O_CREAT|O_TRUNC,0600);
    if(token<0||write(token,"offline-session-a\n",18)!=18||close(token)) return 1;
    int before=up_fds(),cases=0;
    for(int round=0;round<20;round++) for(int stage=401;stage<=407;stage++) for(int action=0;action<=6;action++) {
        up_init();uh_config(stage,action,0,0);
        if(up_native_attempt(1)||up_fds()!=before) {
            fprintf(stderr,"postrun stage=%d action=%d rc=%d refusal=%d errors=%d/%d/%d acquires=%d releases=%d\n",
                stage,action,up_rc,up_out.refused,up_errors,uh_errors,uh_lock_errors,up_acquires,up_releases);return 2;
        }
        if(uh_out.start_status||uh_out.writer_status||uh_out.managed_result) return 3;
        if(up_acquires!=up_releases||!up_invalid()) return 4;
        if(!action&&(up_runs!=1||up_residents!=1||up_out.pid!=4321)) return 5;
        cases++;
    }
    printf("postrun rounds=20 cases=%d fd_stable=1\n",cases);
    int receipts=0;
    for(int round=0;round<20;round++) for(int kind=0;kind<=7;kind++) for(int run=0;run<=1;run++) {
        up_init();up_mutate_observation(kind);
        if(up_native_attempt(run)||up_fds()!=before||up_rc||up_out.refused||
           up_acquires!=run||up_releases!=run||up_runs!=run||up_residents!=run||
           up_flags!=(run?APP_RESIDENT:0)||up_out.pid!=(run?4321:0)||up_invalid_count!=2) return 6;
        receipts++;
    }
    printf("receipt rounds=20 cases=%d fd_stable=1\n",receipts);return 0;
}
#endif
