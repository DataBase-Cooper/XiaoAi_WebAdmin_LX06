/* Exact original/candidate lifecycle functions, synthetic daemon dependencies.
 * Real slots/result files are confined to the caller's private /tmp directory.
 * No socket, child, signal, UID change or device connection is installed. */
#define _GNU_SOURCE
#define lk_call reap_unused_socket_call
#include "keeper_client.h"
#undef lk_call
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>

#define TARGET "ext-00000000000000000000000000000000"
#define OTHER "ext-11111111111111111111111111111111"
#define UID_BASE LK_UID_BASE
struct job { int used,stopping; uid_t uid; char name[LK_NAME_LEN]; };
static struct job jobs[LK_MAX_SLOTS];
static char slots[LK_MAX_SLOTS][LK_NAME_LEN];
static int slot_root[LK_MAX_SLOTS],persist_broken,statefd=-1,userfd=-1,logdirfd=-1,uploadfd=-1;
static struct lk_reply keeper_cached;
static char private_dir[512],cache_path[600];
#define REAP_PRIVATE_DIR private_dir
static int cachefd=-1,race_start,available=1,descendants,scan_error;
static int forget_calls,stop_calls,stop_requests,remove_calls,save_calls,sweep_calls;
static int cache_opens,invalidate_calls,rpc_error,stop_error,remove_error;
static int orphan_uid=-1,root_descendants;
static const char *events[16];
static unsigned event_count;

static void event(const char *name) {assert(event_count<16);events[event_count++]=name;}
static void stop_job(struct job *j,int64_t now) {
    (void)now;stop_calls++;j->stopping=1;event("stop");
}
static int scan(int sig,uid_t uid,unsigned *count,void *unused) {
    assert(!sig&&!unused&&uid>=UID_BASE);*count=(unsigned)descendants;return scan_error;
}
static int ext_count_for(int slot) {assert(slot>=0);return root_descendants;}
static int lk_fstatat(int dir,const char *name,struct stat *st,int flags) {
    (void)dir;(void)name;assert(flags==AT_SYMLINK_NOFOLLOW);
    if(orphan_uid<0) {errno=ENOENT;return -1;}
    memset(st,0,sizeof(*st));st->st_mode=S_IFDIR|0700;st->st_uid=(uid_t)orphan_uid;return 0;
}
static int remove_tree(int dir,const char *name,unsigned depth,unsigned *left,int64_t until) {
    assert(dir==userfd&&name[0]&&!depth&&*left==96&&until>0);
    remove_calls++;event("remove");
    if(remove_error) {errno=remove_error;return -1;}return 0;
}
static void latch_safe(const char *reason) {(void)reason;assert(!"unexpected sync failure");}
static void sweep_job_uid(int slot) {assert(slot>=0);sweep_calls++;}
static int save_slots(void) {save_calls++;event("save");return 0;}
static int try_clear_persist(void) {return 0;}
static int keeper_status_read(int force) {
    assert(force==1);if(!available)return 0;
    memset(&keeper_cached,0,sizeof(keeper_cached));
    for(int i=0;i<LK_MAX_SLOTS;i++) if(jobs[i].used) {
        assert(keeper_cached.jobs<LK_MAX_JOBS);
        strcpy(keeper_cached.job[keeper_cached.jobs++].name,jobs[i].name);
    }
    if(race_start) {
        /* Simulate a START serviced after STATUS, before the first FORGET. */
        jobs[0].used=1;strcpy(jobs[0].name,TARGET);race_start=0;
    }
    return 1;
}
static void keeper_invalidate(void) {invalidate_calls++;}
static int app_trusted_dir(const char *path,mode_t mode,int create) {
    assert(!strcmp(path,private_dir)&&mode==0700&&!create);
    return open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
}
static int app_open_file(int dir,const char *name,int flags) {
    assert(!strcmp(name,"slots")&&flags==O_RDONLY);
    return openat(dir,name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
}
static int forget(const char *);
static int lk_call(const struct lk_request *q,struct lk_reply *r,int timeout) {
    assert(q->magic==LK_MAGIC&&!q->flags&&!q->argc&&!q->timeout_sec&&!q->reserved&&timeout==500);
    for(unsigned i=0;i<sizeof(q->argv);i++)assert(!((const char *)q->argv)[i]);
    memset(r,0,sizeof(*r));r->magic=LK_MAGIC;
    int error=0;
    if(q->action==LK_FORGET) {
        forget_calls++;event("forget");error=rpc_error?rpc_error:forget(q->name);
    } else {
        assert(q->action==LK_STOP&&!strcmp(q->name,TARGET));
        stop_requests++;event("explicit-stop");error=stop_error;
        if(!error)for(int i=0;i<LK_MAX_SLOTS;i++)
            if(jobs[i].used&&!strcmp(jobs[i].name,q->name))stop_job(&jobs[i],lk_now_ms());
    }
    r->error=error;if(error){errno=error;return -1;}return 0;
}
static void ext_job(const char *name,char job[40]) {
    assert(!strcmp(name,"target.sh"));strcpy(job,TARGET);
}
static int ext_dir_open(const char *name,int create,char *path,size_t cap) {
    assert(!strcmp(name,"target.sh")&&!create);cache_opens++;
    assert(strlen(cache_path)<cap);strcpy(path,cache_path);return dup(cachefd);
}
#include "reap.generated.h"

static void write_slots(const char *text) {
    int fd=openat(statefd,"slots",O_WRONLY|O_CREAT|O_TRUNC|O_NOFOLLOW,0600);assert(fd>=0);
    size_t n=strlen(text);assert(write(fd,text,n)==(ssize_t)n);assert(!close(fd));
}
static void init(const char *path) {
    assert(!strncmp(path,"/tmp/",5)&&strlen(path)<sizeof(private_dir));strcpy(private_dir,path);
    statefd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(statefd>=0);
    userfd=dup(statefd);logdirfd=dup(statefd);uploadfd=dup(statefd);
    assert(snprintf(cache_path,sizeof(cache_path),"%s/cache",path)>0);
    assert(!mkdir(cache_path,0700));cachefd=open(cache_path,O_RDONLY|O_DIRECTORY);assert(cachefd>=0);
    int fd=openat(cachefd,"state.json",O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0);
    assert(write(fd,"preserved",9)==9);assert(!close(fd));
    strcpy(slots[0],TARGET);jobs[0].uid=UID_BASE;
    write_slots("LKS1\n0 " TARGET "\n");
}
static int result_exists(void) {struct stat st;return !fstatat(cachefd,"state.json",&st,AT_SYMLINK_NOFOLLOW);}
static void run(const char *mode) {
    if(!strcmp(mode,"race")) {
        race_start=1;struct job before=jobs[0];ext_reap_idle();
        assert(forget_calls==1&&jobs[0].used&&remove_calls==0&&save_calls==0&&result_exists());
#ifdef REAP_ORIGINAL
        assert(stop_calls==1&&jobs[0].stopping); /* frozen defect reproduction */
#else
        assert(stop_calls==0&&!jobs[0].stopping&&jobs[0].uid==before.uid);
#endif
        (void)before;
    } else if(!strcmp(mode,"active")) {
        jobs[0].used=1;strcpy(jobs[0].name,TARGET);ext_reap_idle();
        assert(!forget_calls&&!stop_calls&&!remove_calls&&result_exists());
    } else if(!strcmp(mode,"unavailable")) {
        available=0;ext_reap_idle();assert(!forget_calls&&!stop_calls&&!remove_calls&&result_exists());
    } else if(!strcmp(mode,"idle")) {
        ext_reap_idle();assert(forget_calls==1&&!stop_calls&&remove_calls==1&&save_calls==1&&sweep_calls==1);
        assert(!slots[0][0]&&result_exists()&&!cache_opens);
    } else if(!strcmp(mode,"descendants")||!strcmp(mode,"scan-error")||!strcmp(mode,"root-descendants")) {
        descendants=!strcmp(mode,"descendants");scan_error=!strcmp(mode,"scan-error");
        slot_root[0]=root_descendants=!strcmp(mode,"root-descendants");ext_reap_idle();
        assert(forget_calls==1&&!stop_calls&&!remove_calls&&!save_calls&&slots[0][0]&&result_exists());
    } else if(!strcmp(mode,"persist-broken")) {
        persist_broken=1;ext_reap_idle();assert(forget_calls==1&&!stop_calls&&!remove_calls&&!save_calls);
    } else if(!strcmp(mode,"remove-error")) {
        remove_error=EBUSY;ext_reap_idle();assert(forget_calls==1&&!stop_calls&&remove_calls==1&&!save_calls&&slots[0][0]);
    } else if(!strcmp(mode,"legacy")) {
        jobs[0].used=1;strcpy(jobs[0].name,"ordinary.sh");struct job other=jobs[1];
        assert(forget("ordinary.sh")==EBUSY&&stop_calls==1&&jobs[0].stopping&&!remove_calls);
        assert(!memcmp(&other,&jobs[1],sizeof(other)));
    } else if(!strcmp(mode,"name-boundary")) {
#ifndef REAP_ORIGINAL
        const char *invalid[]={"ext-0000000000000000000000000000000","ext-000000000000000000000000000000000",
            "ext-0000000000000000000000000000000G","ext-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA","EXT-00000000000000000000000000000000"};
        assert(idle_extension_name(TARGET)&&idle_extension_name(OTHER));
        for(unsigned i=0;i<sizeof(invalid)/sizeof(*invalid);i++)assert(!idle_extension_name(invalid[i]));
        char nonterminated[LK_NAME_LEN];memset(nonterminated,'x',sizeof(nonterminated));
        assert(!idle_extension_name(nonterminated));
#endif
    } else if(!strcmp(mode,"uninstall-busy")||!strcmp(mode,"stop-absent")||!strcmp(mode,"stop-error")) {
        jobs[0].used=1;strcpy(jobs[0].name,TARGET);
        stop_error=!strcmp(mode,"stop-absent")?ENOENT:!strcmp(mode,"stop-error")?EIO:0;
        int rc=ext_forget("target.sh");assert(rc<0);
#ifdef REAP_ORIGINAL
        assert(stop_calls==1&&!stop_requests&&errno==EBUSY);
#else
        assert(stop_requests==1&&stop_calls==(!stop_error));
        assert(errno==(stop_error==EIO?EIO:EBUSY));
        assert(!strcmp(events[0],"forget")&&!strcmp(events[1],"explicit-stop"));
#endif
        assert(forget_calls==1&&!remove_calls&&!save_calls&&!cache_opens&&result_exists());
    } else if(!strcmp(mode,"uninstall-idle")||!strcmp(mode,"forget-absent")||!strcmp(mode,"forget-error")) {
        rpc_error=!strcmp(mode,"forget-absent")?ENOENT:!strcmp(mode,"forget-error")?EIO:0;
        int rc=ext_forget("target.sh");assert(!stop_calls&&!stop_requests&&forget_calls==1);
        if(rpc_error==EIO)assert(rc<0&&!cache_opens&&result_exists());
        else assert(!rc&&cache_opens==1&&!result_exists());
    } else if(!strcmp(mode,"explicit-completion")) {
        jobs[0].used=1;strcpy(jobs[0].name,TARGET);assert(ext_forget("target.sh")<0&&errno==EBUSY);
        assert(result_exists());jobs[0].used=0;event_count=0;
        assert(!ext_forget("target.sh")&&forget_calls==2&&stop_calls==1&&!result_exists());
    } else if(!strcmp(mode,"regular-shaped-busy")||!strcmp(mode,"regular-stop-error")||
              !strcmp(mode,"regular-stop-absent")) {
        jobs[0].used=1;strcpy(jobs[0].name,TARGET);
        stop_error=!strcmp(mode,"regular-stop-error")?EIO:!strcmp(mode,"regular-stop-absent")?ENOENT:0;
        assert(fixture_regular_uninstall(TARGET)<0&&!remove_calls);
#ifdef REAP_ORIGINAL
        assert(stop_calls==1&&!stop_requests);
#else
        assert(stop_requests==1&&stop_calls==(!stop_error));
        assert(errno==(stop_error==EIO?EIO:EBUSY));
#endif
        assert(forget_calls==1&&result_exists());
    } else if(!strcmp(mode,"regular-shaped-idle")) {
        assert(!fixture_regular_uninstall(TARGET)&&forget_calls==1&&!stop_requests&&remove_calls==1);
    } else if(!strcmp(mode,"orphan-live-uid")) {
        slots[0][0]=0;orphan_uid=UID_BASE;jobs[1].used=1;jobs[1].uid=UID_BASE;strcpy(jobs[1].name,OTHER);
        assert(forget(TARGET)==EBUSY&&!stop_calls&&!remove_calls);
    } else if(!strcmp(mode,"invalid-slots")) {
        write_slots("garbage\n32 " TARGET "\n0 ordinary.sh\n0 ext-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n");
        ext_reap_idle();assert(!forget_calls&&!stop_calls&&!remove_calls);
    } else assert(!"unknown scenario");
}
int main(int argc,char **argv) {
    assert(argc==3);init(argv[1]);run(argv[2]);
    assert(!close(cachefd)&&!close(uploadfd)&&!close(logdirfd)&&!close(userfd)&&!close(statefd));
    printf("scenario=%s stops=%d forget=%d explicit_stop=%d remove=%d actual_rpc=0 actual_signal=0\n",
        argv[2],stop_calls,forget_calls,stop_requests,remove_calls);return 0;
}
