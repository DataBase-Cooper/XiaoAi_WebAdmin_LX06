/* Private host composition; synthetic ASR/session/sink, real TMP source/locks. */
static int es_alloc_failure;
static void *es_source_calloc(size_t n,size_t size) {
    return es_alloc_failure?NULL:calloc(n,size);
}
#define calloc es_source_calloc
#include "expression-source.inc"
#undef calloc
#include <assert.h>
#include <dirent.h>
static struct expr_source *es;
static int es_active,es_opens,es_closes,es_sinks,es_valid=1,es_event,es_mutation;
static int es_reviews,es_review_rc,es_sink_rc,es_matches;
static const char *es_text;
static struct wt1_dispatch es_delivery;
static struct decl_expr_control es_params;
void expr_test_note_match(void) {es_matches++;}
int es_stat(int n) {
    int v[]={es_active,es_opens,es_closes,es_sinks,es_reviews,es_matches};
    return n<0||n>=6?-1:v[n];
}
static void es_write(const char *path,const char *raw,int flags) {
    int fd=open(path,flags|O_WRONLY|O_CLOEXEC,0600);assert(fd>=0);
    assert(write(fd,raw,strlen(raw))==(ssize_t)strlen(raw));assert(!close(fd));
}
static void es_change(int event) {
    if(event!=es_event) return;
    es_event=0;
    if(es_mutation==1) es_write(APPPERSIST "/demo.sh","# changed\n",O_APPEND);
    else if(es_mutation==2) es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
    else if(es_mutation==3) es_valid=0;
}
static int es_current(void *ctx,const char *name,uint64_t owner,uint64_t epoch) {
    (void)ctx;es_change(7);
    return !es_valid||strcmp(name,"demo.sh")||owner!=3||epoch!=4;
}
static int es_review(const struct cfg *c,void *ctx) {
    (void)c;(void)ctx;es_reviews++;es_change(8);return es_review_rc;
}
static int es_asr_open(void *ctx) {(void)ctx;es_change(1);es_opens++;es_active=1;return 0;}
static void es_asr_close(void *ctx) {
    (void)ctx;assert(es_active);
    if(es) assert(es->source&&fcntl(es->source->lock,F_GETFD)>=0);
    es_change(4);es_active=0;es_closes++;
}
static int es_asr_feed(void *ctx,const void *pcm,size_t n,uint64_t now) {
    (void)ctx;(void)pcm;(void)n;(void)now;es_change(2);return 0;
}
static int es_asr_poll(void *ctx,char *out,size_t cap,uint64_t now) {
    (void)ctx;(void)now;es_change(3);if(!es_text)return 0;
    if(strlen(es_text)>=cap)return -1;
    strcpy(out,es_text);es_text=NULL;return 1;
}
static int es_readers(void *ctx) {(void)ctx;es_change(5);return es_active;}
static int es_speech(void *ctx,uint64_t *now) {(void)ctx;(void)now;es_change(6);return 0;}
struct es_request {int fd;const char *path,*app,*source;};
static int es_capture(void *scope,void *ctx) {
    struct es_request *q=ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,
        es_asr_poll,es_readers,es_speech};
    es=expr_source_open(scope,q->fd,q->path,q->app,"demo.sh",q->source,"唤醒",3,4,
        es_review,NULL,es_current,NULL,&asr,0);
    return es?0:-1;
}
int es_prepare(const char *path,const char *app,const char *source) {
    if(es||wm_active)return -1;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;
    if(fd<0)return -1;
    struct es_request q={fd,path,app,source};
    int rc=ctl_writer_run(es_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
void es_release(void) {expr_source_close(es);es=NULL;}
void es_reset(void) {
    es_release();es_active=es_opens=es_closes=es_sinks=es_reviews=es_matches=0;
    es_valid=1;es_event=es_mutation=es_review_rc=es_sink_rc=es_alloc_failure=0;es_text=NULL;
    memset(&es_delivery,0,sizeof(es_delivery));memset(&es_params,0,sizeof(es_params));
}
void es_fault(int value) {es_alloc_failure=value;}
void es_config(int event,int mutation,int review,int sink) {
    es_event=event;es_mutation=mutation;es_review_rc=review;es_sink_rc=sink;
}
int es_poll(const char *text,uint64_t now,struct lx06_listen_outcome *out) {
    es_text=text;int rc=decl_expr_guard_poll(es?es->window:NULL,now,out);es_text=NULL;return rc;
}
int es_feed(void) {return decl_expr_guard_feed(es?es->window:NULL,"x",1,10);}
int es_prompt(int played) {return decl_expr_guard_prompt_done(es?es->window:NULL,played,20,3,4);}
static int es_sink(void *ctx,const struct wt1_dispatch *d,const struct decl_expr_control *c) {
    (void)ctx;es_sinks++;es_delivery=*d;es_params=*c;return es_sink_rc;
}
int es_take(uint64_t owner,uint64_t epoch) {
    return decl_expr_guard_take(es?es->window:NULL,owner,epoch,es_sink,NULL);
}
void es_saved(struct wt1_dispatch *d,struct decl_expr_control *c) {*d=es_delivery;*c=es_params;}
#ifdef EXPR_SOURCE_RUNNER
static int es_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
int main(void) {
    uh_first_init();int before=es_fds();
    const char *raw="# LX06-PHONE-APPS: demo\n"
        "# LX06-DEMO-CTL: (播放 OR 我要听){query} => play value={query}\nexit 2\n";
    for(int i=0;i<60;i++) {
        uh_init();es_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        assert(!es_prepare(APPPERSIST,"demo","official"));
        struct lx06_listen_outcome out;
        assert(es_poll("播放",10,&out)==0&&out.prompt_pending&&!es_active);
        assert(!es_prompt(1));
        assert(es_poll("我要听 A B，C！",21,&out)==1&&out.branch==1);
        assert(!es_take(3,4)&&es_take(3,4)<0&&es_sinks==1&&es_matches==2);
        assert(es_params.branch==1&&!strcmp(es_params.params[0].value,"A B，C"));
        es_release();assert(es_opens==es_closes&&!es_active&&es_fds()==before);
        es_reset();es_write(APPPERSIST "/demo.sh",raw,O_TRUNC);
        assert(!es_prepare(APPPERSIST,"demo","local"));
        es_config(3,1,0,0);
        assert(es_poll("我要听示例",10,&out)==1&&out.status==LX06_LISTEN_CANCELLED);
        assert(es_take(3,4)<0&&!es_sinks&&!es_active);
        es_release();assert(es_fds()==before);
    }
    es_reset();es_fault(1);
    assert(es_prepare(APPPERSIST,"demo","official")<0&&!es_active&&!es_reviews);
    es_fault(0);es_release();assert(es_fds()==before);
    puts("retained source cycles=60 sink=60 revoke=60 fd_stable=1");
    puts("source object allocation refused before ASR; FD stable");return 0;
}
#endif
