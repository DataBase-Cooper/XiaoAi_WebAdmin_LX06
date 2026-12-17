#define _GNU_SOURCE
#include "dispatch-draft.h"
#include "listen-window.h"
#include "window-child-draft.h"
#include <assert.h>
#include <stdio.h>
#include <sys/socket.h>
#include <time.h>
static int launched;
static int sink(void *ctx,const struct wt1_dispatch *r) {
    (void)ctx;launched++;
    if(!r->legacy) {assert(r->match.var_count==1);assert(!strcmp(r->match.vars[0].value,"A B，C"));}
    return 7;
}
struct fake {int opened,closed,readers,polls;const char *text;};
static int ao(void *ctx){struct fake *f=ctx;f->opened++;f->readers++;return 0;}
static void ac(void *ctx){struct fake *f=ctx;f->closed++;f->readers--;}
static int ap(void *ctx,char *s,size_t cap,uint64_t now){struct fake *f=ctx;(void)now;f->polls++;if(!f->text)return 0;snprintf(s,cap,"%s",f->text);f->text=NULL;return 1;}
static int ar(void *ctx){return ((struct fake *)ctx)->readers;}
static void release(void *ctx){int *fd=ctx;assert(*fd>=0);close(*fd);*fd=-1;}
static void dispatch(void) {
    char normalized[513]="我要听 A B，C。";
    assert(lx06_phrase_normalize(normalized,normalized,sizeof(normalized)) && !strcmp(normalized,"我要听AB，C"));
    struct lx06_match_candidate c={"example.sh",2,"我要听{query}"};struct wt1_dispatch r;
    assert(!wt1_dispatch_match(&r,"我要听A B，C。",&c,1,"official",4,8));
    assert(r.match.kind==LX06_MATCH_TEMPLATE && r.line==2 && !strcmp(r.source,"official"));
    assert(!strcmp(r.text,"我要听A B，C。"));
    assert(wt1_dispatch_take(&r,4,7,sink,NULL)==-1 && !launched);
    assert(wt1_dispatch_take(&r,4,8,sink,NULL)==7 && launched==1);
    assert(wt1_dispatch_take(&r,4,8,sink,NULL)==-1);
    assert(!wt1_dispatch_legacy(&r,"old.sh","豆包豆包","local",4,9));
    assert(wt1_dispatch_take(&r,4,9,sink,NULL)==7 && launched==2 && r.legacy && !r.match.var_count);
    char text[600]="我要听";for(int i=0;i<64;i++)strcat(text,"😀");
    assert(!wt1_dispatch_match(&r,text,&c,1,"local",4,9) && r.match.kind==LX06_MATCH_TEMPLATE);
    assert(strlen(r.match.vars[0].value)==256);
    strcat(text,"😀");assert(!wt1_dispatch_match(&r,text,&c,1,"local",4,9) && r.match.kind==LX06_MATCH_NONE);
    assert(wt1_dispatch_match(&r,"我要听歌",&c,129,"local",4,9)==-1);
    assert(wt1_dispatch_match(&r,"我要听\xed\xa0\x80",&c,1,"local",4,9)==-1 && r.match.kind==LX06_MATCH_NONE);
    struct lx06_match_candidate cross[]={{"one",0,"播放{query}"},{"two",0,"播放{query}"}};
    assert(!wt1_dispatch_match(&r,"播放晴天",cross,2,"local",4,9) && r.match.kind==LX06_MATCH_REJECT);
    assert(wt1_dispatch_take(&r,4,9,sink,NULL)==-1 && launched==2);
    struct lx06_match_candidate punctuation={"example",0,"播，放{query}"};
    assert(!wt1_dispatch_match(&r,"播，放晴天。",&punctuation,1,"local",4,10) && r.match.kind==LX06_MATCH_TEMPLATE);
    assert(!wt1_dispatch_match(&r,"播放晴天",&punctuation,1,"local",4,10) && r.match.kind==LX06_MATCH_NONE);
    assert(!wt1_dispatch_match(&r,"我要听A\xc2\xa0" "B",&c,1,"local",4,10) && r.match.kind==LX06_MATCH_TEMPLATE);
    assert(!strcmp(r.match.vars[0].value,"A\xc2\xa0" "B"));
    struct lx06_match_result result;
    assert(!lx06_template_match("我要听A B，C。",&c,1,&result));
    assert(!wt1_dispatch_result(&r,"我要听A B，C。",&c,1,&result,"local",4,10));
    /* Candidate strings can now be retired; the delivered variables are values. */
    memset(&result,0,sizeof(result));
    assert(wt1_dispatch_take(&r,4,10,sink,NULL)==7 && launched==3);
    assert(wt1_dispatch_result(&r,"",&c,1,NULL,"local",4,10)==-1);
    assert(wt1_dispatch_take(&r,4,10,sink,NULL)==-1);
}
static void listen_cases(void) {
    struct fake f={0};struct lx06_match_candidate c={"example",0,"我要听{query}"};
    struct lx06_listen_config cfg={.cands=&c,.cand_count=1,.asr={.ctx=&f,.open=ao,.close=ac,.poll=ap,.readers=ar}};
    struct lx06_listen_outcome out;
    struct lx06_listen_window *w=lx06_listen_open(&cfg,0);assert(w && f.readers==1);
    f.text="我要听";assert(!lx06_listen_poll(w,100,&out));
    assert(out.prompt_pending && !strcmp(out.prompt,LX06_PROMPT_REASK) && f.readers==0 && f.closed==1);
    int polls=f.polls;assert(!lx06_listen_poll(w,20000,&out) && f.polls==polls && f.opened==1);
    assert(!lx06_listen_prompt_done(w,1,20000) && f.opened==2 && f.readers==1);
    assert(lx06_listen_prompt_done(w,1,20000)==-1);
    f.text="听不懂的句子";assert(lx06_listen_poll(w,20001,&out)==1 && out.status==LX06_LISTEN_MISS);
    assert(!strcmp(out.prompt,LX06_PROMPT_REASK_END) && f.readers==0 && f.closed==2);
    lx06_listen_close(w);
    w=lx06_listen_open(&cfg,0);f.text="我要听";lx06_listen_poll(w,1,&out);
    assert(!lx06_listen_prompt_done(w,1,100));
    f.text="我要听A B，C。";
    assert(lx06_listen_poll(w,101,&out)==1 && out.status==LX06_LISTEN_HIT && !out.prompt_pending);
    assert(!strcmp(out.match.vars[0].value,"A B，C") && !strcmp(out.text,"我要听A B，C。"));
    struct wt1_dispatch delivery;
    assert(!wt1_dispatch_result(&delivery,out.text,&c,1,&out.match,"official",4,11));
    assert(wt1_dispatch_take(&delivery,4,11,sink,NULL)==7);
    lx06_listen_close(w);
    w=lx06_listen_open(&cfg,0);f.text="我要听";lx06_listen_poll(w,1,&out);
    lx06_listen_cancel(w,2);assert(lx06_listen_prompt_done(w,1,3)==-1 && f.readers==0);lx06_listen_close(w);
    w=lx06_listen_open(&cfg,0);f.text="我要听";lx06_listen_poll(w,1,&out);
    assert(lx06_listen_prompt_done(w,0,2)==-1 && f.readers==0);lx06_listen_close(w);
    w=lx06_listen_open(&cfg,0);f.text="我要听";lx06_listen_poll(w,1,&out);
    assert(!lx06_listen_prompt_done(w,1,20000));
    assert(lx06_listen_poll(w,25000,&out)==1 && !strcmp(out.prompt,LX06_PROMPT_REASK_END));lx06_listen_close(w);
    w=lx06_listen_open(&cfg,0);assert(lx06_listen_poll(w,4999,&out)==0);assert(lx06_listen_poll(w,5000,&out)==1 && out.status==LX06_LISTEN_TIMEOUT);lx06_listen_close(w);
}
static uint64_t ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000+t.tv_nsec/1000000;}
static void parent(void) {
    /* Real fork/socketpair peer EOF, not an in-process reader counter.
     * This peer is a surrogate, not stock tap/probe verification. */
    for(int i=0;i<20;i++) {
        int peer[2],ready[2],old[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,peer));assert(!pipe(ready));
        assert(!socketpair(AF_UNIX,SOCK_STREAM,0,old));
        pid_t parent=getpid(),pid=fork();assert(pid>=0);
        if(!pid) {close(ready[0]);close(peer[0]);close(old[0]);close(old[1]);assert(!wt1_child_parent(parent));assert(write(ready[1],"R",1)==1);close(ready[1]);if(i%4<2)_exit(i%4?7:0);for(;;)pause();}
        close(ready[1]);char v;assert(read(ready[0],&v,1)==1);close(ready[0]);
        struct wt1_child c;assert(!wt1_child_adopt(&c,pid,release,&peer[1]));
        if(i%4==3)assert(!kill(pid,SIGKILL));
        uint64_t begin=ms();int rc;
        while(!(rc=wt1_child_reap(&c,i%4==2)) && ms()-begin<1000)usleep(1000);
        assert(rc==1 && peer[1]==-1 && ms()-begin<1000);
        assert(read(peer[0],&v,1)==0);close(peer[0]);assert(wt1_child_reap(&c,1)==1);
        assert(write(old[0],"K",1)==1 && read(old[1],&v,1)==1 && v=='K');close(old[0]);close(old[1]);
    }
    /* Auto-reaped child before adoption: missing birth tick must release once. */
    int peer[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,peer));
    pid_t pid=fork();assert(pid>=0);if(!pid)_exit(0);
    assert(waitpid(pid,NULL,0)==pid);
    struct wt1_child c;assert(!wt1_child_adopt(&c,pid,release,&peer[1]));
    assert(peer[1]==-1 && wt1_child_reap(&c,1)==1);close(peer[0]);
}
static void parent_death(void) {
    /* Only this fixture is a subreaper so the orphan's real exit can be waited.
     * The production parent helper adds no process/service. */
    assert(!prctl(PR_SET_CHILD_SUBREAPER,1));
    int peer[2],ready[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,peer));assert(!pipe(ready));
    pid_t supervisor=fork();assert(supervisor>=0);
    if(!supervisor) {
        close(peer[0]);close(ready[0]);pid_t expected=getpid(),child=fork();assert(child>=0);
        if(!child) {
            assert(!wt1_child_parent(expected));pid_t me=getpid();
            assert(write(ready[1],&me,sizeof(me))==sizeof(me));close(ready[1]);for(;;)pause();
        }
        close(peer[1]);close(ready[1]);for(;;)pause();
    }
    close(peer[1]);close(ready[1]);pid_t child;
    assert(read(ready[0],&child,sizeof(child))==sizeof(child));close(ready[0]);
    uint64_t begin=ms();assert(!kill(supervisor,SIGKILL));assert(waitpid(supervisor,NULL,0)==supervisor);
    int status=0;pid_t got;
    while((got=waitpid(child,&status,WNOHANG))==0 && ms()-begin<1000)usleep(1000);
    assert(got==child && WIFSIGNALED(status) && WTERMSIG(status)==SIGKILL && ms()-begin<1000);
    char v;assert(read(peer[0],&v,1)==0);close(peer[0]);assert(!prctl(PR_SET_CHILD_SUBREAPER,0));
}
int main(void){dispatch();listen_cases();parent();parent_death();puts("T11/T12/T13 isolated C draft checks passed; 20 mixed child exits + parent death; device pending");}
