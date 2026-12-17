/* Private A08 composition: compile after ORIGINAL app-extension-api.h, with
 * its lk_call and keeper_status_read exchange routed through the narrow seam.
 * Conditional STOP and instance exchange are the EXISTING guarded candidates.
 * A legacy daemon cannot pass capability detection. Never a name-STOP fallback. */
#ifndef LX06_RECOGNITION_MODEL_IO_FIXTURE
#error "local model adapter requires reviewed private owner integration"
#endif
#undef lk_call
#include "recognition-model-io.h"
#include "system-clock.h"
#include <limits.h>
#include "source-proc.generated.h"
#include "script-exec-source-v1.h"
#define RMIO_SLOTS 16
#define RMIO_CLEANUP_MS 1000
/* Preserve the original default/long-operation cleanup reserve. Short allowed
 * connections share their budget with the original keeper's 250 ms TERM/KILL
 * escalation plus polling room; never borrow time past the absolute deadline.
 * If too little remains even for cleanup, no job may be started. */
static uint64_t rmio_cleanup_budget(uint64_t remaining) {
    uint64_t reserve=remaining/2;
    if(reserve<350)reserve=350;
    return reserve>RMIO_CLEANUP_MS?RMIO_CLEANUP_MS:reserve;
}
struct rmio_slot {
    struct rmio_target target;
    struct ext_settings_view view;
    struct lk_instance keeper;
    uint64_t expires;
    int logged;
    char exec_source[EXT_EXEC_SOURCE_CAP]; /* exact original view identity, opt-in only */
};
struct rmio_context {
    rmio_owner_current owner;void *opaque;uint64_t epoch,revision,last;
    struct rmio_slot *slots[RMIO_SLOTS],*slot;
    struct lk_instance keeper;
    struct lk_job_info owned;
    struct rmio_diagnostics evidence;
    int active,canceled,started,uncertain,dir,successor,owner_bound,invalid,checking;
    uint64_t until,work_until;
    dev_t device;ino_t inode;
    char job[40],path[128],nonce[65],request_id[96];
};
static struct rmio_context *rmio_active;
/* The synchronous owner callback borrows this whole context and its retained
 * views even before an action starts. Refuse mutation/destruction/reentry until
 * it returns; invalidation prevents an ignored inner failure from looking live.
 * Exact cancellation, monotonic time and diagnostics remain callback-safe. */
static int rmio_reentered(struct rmio_context *c) {
    if(!c||!c->checking)return 0;
    c->invalid=1;errno=EBUSY;return 1;
}
static int rmio_read_instance(int64_t pid,struct lk_instance *out,void *unused) {
    (void)unused;struct procinfo p;
    if(pid<=0||pid>INT32_MAX||read_proc((pid_t)pid,&p)!=1)return -1;
    *out=(struct lk_instance){p.pid,p.ticks,p.uid};return 0;
}
/* The original webd event loop already polls and owns this history. A
 * new script/config context must not reset synchronization continuity. */
#ifndef LX06_WEBD_SYSTEM_CLOCK_H
#error "local model adapter requires the original webd system-clock owner"
#endif
struct lx06_system_clock *rmio_reference_clock(struct rmio_context *c) {
    return c&&!c->invalid?&webd_system_clock_state:NULL;
}
uint64_t rmio_now(struct rmio_context *c) {
    int64_t now=lk_now_ms();
    if(now<0||(c&&c->last&&(uint64_t)now<c->last))return 0;
    if(c)c->last=(uint64_t)now;return (uint64_t)now;
}
int rmio_current(struct rmio_context *c,uint64_t epoch,uint64_t revision) {
    if(rmio_reentered(c)||!c||c->invalid||epoch!=c->epoch||revision!=c->revision||
       !rmio_now(c)||!c->owner)return 1;
    c->checking=1;int revoked=c->owner(c->opaque,epoch,revision)!=0;c->checking=0;
    if(revoked||c->invalid)return 1;
    /* The bound provider snapshots are part of the SAME operation owner, even
     * while another connection is active. A stale local source cannot become
     * an ordinary failed response followed by a different transport. Do this
     * only after EX-owner binding: pre-bind checks would conflict with the
     * caller's EX lock while ext_settings_current still expects its own SH. */
    if(c->owner_bound)for(int i=0;i<RMIO_SLOTS;i++)if(c->slots[i]&&
        !ext_settings_current(&c->slots[i]->view)) {c->invalid=1;return 1;}
    return 0;
}
static int rmio_left(struct rmio_context *c,uint64_t until,int limit) {
    uint64_t now=rmio_now(c);if(!now||now>=until){errno=ETIMEDOUT;return -1;}
    uint64_t left=until-now;return left>(unsigned)limit?limit:(int)left;
}
static int rmio_same(const struct lk_job_info *a,const struct lk_job_info *b) {
    return a->pid==b->pid&&a->start_ticks==b->start_ticks&&a->uid==b->uid&&!strcmp(a->name,b->name);
}
static int rmio_bound_call(struct rmio_context *c,const struct lk_request *q,
        struct lk_reply *r,uint64_t until,int limit) {
    int left=rmio_left(c,until,limit);if(left<1)return -1;
    return lk_call_expected(q,r,&c->keeper,rmio_read_instance,NULL,left);
}
static void rmio_stop_request(struct rmio_context *c,struct lk_request *q) {
    memset(q,0,sizeof(*q));q->magic=LK_MAGIC;q->action=6U;q->argc=5;strcpy(q->name,c->job);
    snprintf(q->argv[0],LK_ARG_LEN,"%lld",(long long)c->owned.pid);
    snprintf(q->argv[1],LK_ARG_LEN,"%llu",(unsigned long long)c->owned.start_ticks);
    snprintf(q->argv[2],LK_ARG_LEN,"%u",c->owned.uid);
    snprintf(q->argv[3],LK_ARG_LEN,"%lld",(long long)c->keeper.pid);
    snprintf(q->argv[4],LK_ARG_LEN,"%llu",(unsigned long long)c->keeper.start_ticks);
}
/* 1=our live job, 0=proven absent with no live original PID, -1=uncertain or
 * different same-name successor. Never adopt a tuple from STATUS. */
static int rmio_job_state(struct rmio_context *c,uint64_t until) {
    struct lk_request q={0};struct lk_reply r;q.magic=LK_MAGIC;q.action=LK_STATUS;
    if(rmio_bound_call(c,&q,&r,until,250))return -1;
    int found=0;
    for(unsigned i=0;i<r.jobs;i++)if(!strcmp(r.job[i].name,c->job)) {
        if(!rmio_same(&r.job[i],&c->owned)) {
            c->successor=1;c->evidence.successors++;errno=ESTALE;return -1;
        }
        if(found++){errno=EPROTO;return -1;}
    }
    if(found)return 1;
    struct procinfo p;int seen=read_proc((pid_t)c->owned.pid,&p);
    if(seen<0||(seen==1&&p.ticks==c->owned.start_ticks)){errno=EAGAIN;return -1;}
    return 0;
}
static int rmio_stop_owned(struct rmio_context *c) {
    if(!c->started||!c->owned.pid){errno=ESRCH;return -1;}
    struct lk_request q;struct lk_reply r;rmio_stop_request(c,&q);
    int rc=rmio_bound_call(c,&q,&r,c->until,250),saved=errno;
    if(!rc)c->evidence.stops++;
    if(rc&&saved!=ESRCH){if(saved==ESTALE){c->successor=1;c->evidence.successors++;}return -1;}
    for(;;) {
        int state=rmio_job_state(c,c->until);
        if(!state){c->started=0;c->evidence.reaped++;return 0;}
        int left=rmio_left(c,c->until,20);if(left<1||c->successor)return -1;
        poll(NULL,0,left);
    }
}
/* Used only while the original synchronous handler is borrowing this owner.
 * START is retained from this very response; STATUS must preserve that tuple.
 * Generic reap FORGET is refused so this invocation cannot change other jobs. */
static int rmio_keeper_call(const struct lk_request *q,struct lk_reply *r,int timeout) {
    struct rmio_context *c=rmio_active;
    if(!c)return lk_call(q,r,timeout);
    memset(r,0,sizeof(*r));
    if(q->action==LK_STOP) {
        if(strcmp(q->name,c->job)||!c->started){errno=EPERM;return -1;}
        return rmio_stop_owned(c);
    }
    if(q->action!=LK_START&&q->action!=LK_STATUS){errno=EOPNOTSUPP;return -1;}
    if(c->canceled||rmio_current(c,c->epoch,c->revision)||c->canceled||!ext_settings_current(&c->slot->view)) {
        errno=ESTALE;return -1;
    }
    if(q->action==LK_START) {
        if(c->started||c->uncertain||strcmp(q->name,c->job)||q->argc!=5||
           strcmp(q->argv[2],c->path)||strcmp(q->argv[3],c->slot->view.script)) {errno=EPERM;return -1;}
        c->dir=open(c->path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        struct stat st;
        if(c->dir<0||fstat(c->dir,&st)||st.st_uid||(st.st_mode&0777)!=0700){errno=EPERM;return -1;}
        c->device=st.st_dev;c->inode=st.st_ino;
        /* A lost START acknowledgement is never resolved by name adoption. */
        c->uncertain=1;
    }
    /* The original trusted q5 admission above remains unchanged. Only this
     * owner may append its retained source identity; no browser/request field
     * or script output can select the identity. Keeper's wire ABI is unchanged. */
    struct lk_request bound;
    if(q->action==LK_START&&c->slot->exec_source[0]) {
        bound=*q;bound.argc=6;
        _Static_assert(EXT_EXEC_SOURCE_CAP<=LK_ARG_LEN,"bounded original keeper argv");
        strcpy(bound.argv[5],c->slot->exec_source);q=&bound;
    }
    int rc=rmio_bound_call(c,q,r,c->work_until,timeout);
    if(rc)return -1;
    if(q->action==LK_START) {
        int found=0;
        for(unsigned i=0;i<r->jobs;i++)if(!strcmp(r->job[i].name,c->job)&&
            r->job[i].pid==r->pid&&r->job[i].start_ticks==r->start_ticks) {
            c->owned=r->job[i];found++;
        }
        if(found!=1||r->pid<=0||!r->start_ticks){errno=EPROTO;return -1;}
        c->uncertain=0;c->started=1;c->evidence.starts++;
    } else if(c->started) {
        int found=0;
        for(unsigned i=0;i<r->jobs;i++)if(!strcmp(r->job[i].name,c->job)) {
            if(!rmio_same(&r->job[i],&c->owned)){c->successor=1;errno=ESTALE;return -1;}found++;
        }
        if(found!=1){errno=ESRCH;return -1;}
    }
    return 0;
}
static int rmio_nonce(char out[65]) {
    unsigned char b[24];int f=open("/dev/urandom",O_RDONLY|O_CLOEXEC|O_NONBLOCK);
    if(f<0)return -1;ssize_t n=read(f,b,sizeof(b));close(f);if(n!=sizeof(b))return -1;
    for(unsigned i=0;i<sizeof(b);i++)snprintf(out+2*i,3,"%02x",b[i]);return 0;
}
static int rmio_capable(struct rmio_context *c,uint64_t until) {
    struct lk_reply r;int left=rmio_left(c,until,500);
    if(left<1||lk_probe_instance(&r,&c->keeper,rmio_read_instance,NULL,left)||r.safe_mode)return 0;
    struct lk_request q={0};q.magic=LK_MAGIC;q.action=6U;q.argc=5;
    /* A valid conditional request for an unowned name cannot stop anything:
     * this driver PID was not launched as a keeper job. */
    snprintf(q.name,sizeof(q.name),"rmio-probe-%ld",(long)getpid());
    struct procinfo p;if(read_proc(getpid(),&p)!=1)return 0;
    snprintf(q.argv[0],LK_ARG_LEN,"%ld",(long)p.pid);
    snprintf(q.argv[1],LK_ARG_LEN,"%llu",(unsigned long long)p.ticks);strcpy(q.argv[2],"0");
    snprintf(q.argv[3],LK_ARG_LEN,"%lld",(long long)c->keeper.pid);
    snprintf(q.argv[4],LK_ARG_LEN,"%llu",(unsigned long long)c->keeper.start_ticks);
    int rc=rmio_bound_call(c,&q,&r,until,500);
    return rc<0&&(errno==ESRCH||errno==ESTALE);
}
static struct rmio_slot *rmio_find(struct rmio_context *c,const struct rmio_target *t) {
    if(!c||!t||!t->id[0]||strnlen(t->id,65)>64||strnlen(t->script,65)>64||
       !settings_name(t->script)||!t->capabilities||(t->capabilities&~3U))return NULL;
    for(int i=0;i<RMIO_SLOTS;i++)if(c->slots[i]&&!strcmp(c->slots[i]->target.id,t->id)) {
        struct rmio_slot *s=c->slots[i];
        return !strcmp(s->target.script,t->script)&&s->target.capabilities==t->capabilities?s:NULL;
    }
    return NULL;
}
static int rmio_slot_current(struct rmio_context *c,struct rmio_slot *s) {
    struct lk_instance now;
    return s&&s->logged&&rmio_now(c)<s->expires&&!rmio_current(c,c->epoch,c->revision)&&
        ext_settings_current(&s->view)&&!rmio_read_instance(s->keeper.pid,&now,NULL)&&lki_equal(&now,&s->keeper);
}
int rmio_available(struct rmio_context *c,const struct rmio_target *t) {
    if(rmio_reentered(c)||!c||c->uncertain||!lx06_scripts_allowed())return 0;
    return rmio_slot_current(c,rmio_find(c,t));
}
static int rmio_body(struct rmio_context *c,const char *action,const char *request,
        const char *prompt,char out[EXT_CAP+1]) {
    struct ext_schema *s=c->slot->view.schema;struct ext_structured *m=&s->structured;size_t n=0;
    if(!ext_buf(out,EXT_CAP+1,&n,"{\"name\":",8)||!ext_quote(out,EXT_CAP+1,&n,c->slot->target.script)||
       !ext_buf(out,EXT_CAP+1,&n,",\"action\":",10)||!ext_quote(out,EXT_CAP+1,&n,action)||
       !ext_buf(out,EXT_CAP+1,&n,",\"values\":{",11)||
       !ext_quote(out,EXT_CAP+1,&n,s->fields[m->invocation].name)||!ext_buf(out,EXT_CAP+1,&n,":",1)||
       !ext_quote(out,EXT_CAP+1,&n,c->nonce))return -1;
    const char *values[]={request,prompt};int fields[]={m->request,m->prompt};
    if(request)for(int i=0;i<2;i++) {
        if(!values[i]||!ext_transport_value(s,fields[i],values[i])||!ext_buf(out,EXT_CAP+1,&n,",",1)||
           !ext_quote(out,EXT_CAP+1,&n,s->fields[fields[i]].name)||!ext_buf(out,EXT_CAP+1,&n,":",1)||
           !ext_quote(out,EXT_CAP+1,&n,values[i]))return -1;
    }
    char checked[33];return !ext_buf(out,EXT_CAP+1,&n,"}}",2)||!ext_request(s,out,checked)?-1:0;
}
static int rmio_read_result(struct rmio_context *c,int status,char out[8193],size_t *size) {
    struct stat dir,st;char raw[EXT_EVENT_CAP+256];
    if(fstat(c->dir,&dir)||dir.st_dev!=c->device||dir.st_ino!=c->inode||dir.st_uid!=c->owned.uid)return -1;
    int f=openat(c->dir,"state.json",O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if(f<0)return 0;
    int ok=!fstat(f,&st)&&S_ISREG(st.st_mode)&&st.st_nlink==1&&
        (st.st_mode&0777)==0600&&st.st_size>0&&st.st_size<(off_t)sizeof(raw);
    /* The original API seeds a root-owned running state before handing off
     * input. It is pending only, never a script/account observation. */
    if(ok&&st.st_uid!=c->owned.uid){close(f);return st.st_uid==0?0:-1;}
    ssize_t n=ok?read(f,raw,sizeof(raw)-1):-1;close(f);
    if(n<1||n!=st.st_size||memchr(raw,0,(size_t)n))return -1;raw[n]=0;
    xz_json_doc d;int exitcode;
    if(xz_json_parse(&d,raw,(size_t)n)||!ext_keys(&d,0,"|running||exit||values_updated||event|")||
       xz_json_get_int(&d,0,"exit",&exitcode))return -1;
    int running=xz_json_object_get(&d,0,"running");
    if(ext_raw_eq(&d,running,"true"))return 0;
    if(!ext_raw_eq(&d,running,"false")||exitcode)return -1;
    int e=xz_json_object_get(&d,0,"event");if(e<0)return -1;
    size_t z=d.tokens[e].end-d.tokens[e].start;char event[EXT_EVENT_CAP+1];
    if(z>EXT_EVENT_CAP)return -1;memcpy(event,raw+d.tokens[e].start,z);event[z]=0;
    struct ext_schema *s=c->slot->view.schema;struct ext_structured *m=&s->structured;
    if(!ext_public_schema(event,s)||xz_json_parse(&d,event,z))return -1;
    int v=xz_json_object_get(&d,0,"values");char nonce[65];
    if(v<0||!ext_text(&d,v,s->fields[m->invocation].name,nonce,sizeof(nonce),1)||strcmp(nonce,c->nonce))return -1;
    char value[EXT_EVENT_CAP+1];int field=status?m->status:m->response;
    if(!ext_text(&d,v,s->fields[field].name,value,sizeof(value),1))return -1;
    if(status&&strcmp(value,m->logged_in))return -1;
    strcpy(out,value);*size=strlen(value);return 1;
}
static int rmio_action(struct rmio_context *c,struct rmio_slot *slot,const char *action,
        const char *request,const char *prompt,uint64_t until,char out[8193],size_t *size) {
    uint64_t now=rmio_now(c);*size=0;out[0]=0;
    if(c->active||rmio_active||c->uncertain||!now||until<=now||until-now>10000)return -1;
    uint64_t cleanup=rmio_cleanup_budget(until-now);
    if(until-now<=cleanup)return -1;
    c->active=1;c->canceled=c->started=c->successor=0;c->slot=slot;c->until=until;
    c->work_until=until-cleanup;c->keeper=slot->keeper;c->dir=-1;memset(&c->owned,0,sizeof(c->owned));
    ext_job(slot->target.script,c->job);snprintf(c->path,sizeof(c->path),EXT_DIR "/%s",c->job);
    int rc=-1,pair[2]={-1,-1};char body[EXT_CAP+1],http[2048];
    if(rmio_nonce(c->nonce)||rmio_body(c,action,request,prompt,body)||
       socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0,pair))goto done;
    rmio_active=c;
    h_extension_action(pair[0],"Content-Type: application/json\r\nHost: localhost\r\nOrigin: http://localhost\r\n",body);
    rmio_active=NULL;
    ssize_t n=read(pair[1],http,sizeof(http)-1);
    if(n<1)goto done;http[n]=0;
    if(!strstr(http,"{\"ok\":true,\"running\":true}")||!c->started)goto done;
    for(;;) {
        if(c->canceled||rmio_current(c,c->epoch,c->revision)||c->canceled||!ext_settings_current(&slot->view)||
           rmio_left(c,c->work_until,1)<1)goto done;
        int running=rmio_job_state(c,c->work_until);if(running<0)goto done;
        int result=rmio_read_result(c,request==NULL,out,size);if(result<0)goto done;
        if(!running) {
            if(result!=1||rmio_current(c,c->epoch,c->revision)||c->canceled||!ext_settings_current(&slot->view)||
               rmio_left(c,c->work_until,1)<1)goto done;
            c->started=0;c->evidence.reaped++;rc=0;break;
        }
        int left=rmio_left(c,c->work_until,20);if(left<1)goto done;poll(NULL,0,left);
    }
done:
    rmio_active=NULL;
    if(rc&&c->started&&rmio_stop_owned(c))c->uncertain=1;
    if(c->uncertain)c->evidence.unknown++;
    if(pair[0]>=0)close(pair[0]);if(pair[1]>=0)close(pair[1]);
    if(c->dir>=0)close(c->dir);c->dir=-1;c->slot=NULL;c->active=0;
    if(rc){*size=0;out[0]=0;}return rc;
}
struct rmio_context *rmio_create(rmio_owner_current current,void *opaque,uint64_t epoch,uint64_t revision) {
    if(!current)return NULL;struct rmio_context *c=calloc(1,sizeof(*c));
    if(c){c->owner=current;c->opaque=opaque;c->epoch=epoch;c->revision=revision;c->dir=-1;}return c;
}
int rmio_bind_owner(struct rmio_context *c,int store,int owner_lock) {
    if(rmio_reentered(c)||!c||c->active||rmio_active||c->uncertain||c->owner_bound||
       rmio_current(c,c->epoch,c->revision))return -1;
    int count=0;
    /* Do not run ordinary SH-current before binding: the source already owns
     * the original EX lock. The original bind API rechecks every snapshot. */
    for(int i=0;i<RMIO_SLOTS;i++)if(c->slots[i]) {
        if(ext_settings_bind_owner(&c->slots[i]->view,store,owner_lock))goto bad;
        count++;
    }
    if(!count||rmio_current(c,c->epoch,c->revision))goto bad;
    c->owner_bound=1;return 0;
bad:
    c->invalid=1;
    for(int i=0;i<RMIO_SLOTS;i++)if(c->slots[i]) {
        struct ext_settings_view *v=&c->slots[i]->view;v->invalid=1;
        if(v->owner_lock>=0)close(v->owner_lock);v->owner_lock=-1;
    }
    return -1;
}
/* Selection is declared by this source, never by a provider name. It must
 * still be the exact original settings view before it can request FD launch. */
static int rmio_exec_source(struct rmio_slot *s) {
    int fd=open(s->view.script,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    if(fd<0)return -1;
    int mode=ext_exec_source_contract(fd),ok=mode==0;
    if(mode==1)ok=ext_exec_source_identity(&s->view.script_stat,s->exec_source)&&
        ext_exec_source_current(fd,s->view.script,s->exec_source);
    close(fd);return ok?0:-1;
}
int rmio_observe(struct rmio_context *c,const struct rmio_target *t,uint64_t until) {
    if(rmio_reentered(c)||!c||!t||c->active||c->uncertain||c->owner_bound||rmio_current(c,c->epoch,c->revision)||!lx06_scripts_allowed()||
       !t->id[0]||strnlen(t->id,65)>64||strnlen(t->script,65)>64||!settings_name(t->script)||!t->capabilities||(t->capabilities&~3U))return -1;
    int index=-1;
    for(int i=0;i<RMIO_SLOTS;i++) {
        if(c->slots[i]&&!strcmp(c->slots[i]->target.id,t->id)){index=i;break;}
        if(!c->slots[i]&&index<0)index=i;
    }
    if(index<0)return -1;
    if(c->slots[index]){ext_settings_close(&c->slots[index]->view);free(c->slots[index]);c->slots[index]=NULL;}
    struct rmio_slot *s=calloc(1,sizeof(*s));if(!s)return -1;s->view.dir=-1;s->target=*t;
    char path[512];snprintf(path,sizeof(path),APPPERSIST "/%s",t->script);
    if(ext_settings_open(&s->view,path)||!s->view.schema->structured.present||rmio_exec_source(s))goto bad;
    struct ext_structured *m=&s->view.schema->structured;
    /* Validate transport capacity before advertising readiness. Other valid
     * generic field formats/caps remain supported by their original owner. */
    int fields[]={m->request,m->response,m->prompt,m->invocation};
    int minimum[]={2048,2048,1024,48};
    for(int i=0;i<4;i++) {
        int token=s->view.schema->fields[fields[i]].token,cap=2048;char format[24];
        if(!ext_text(&s->view.schema->doc,token,"format",format,sizeof(format),0)||*format)goto bad;
        if(xz_json_object_get(&s->view.schema->doc,token,"maxBytes")>=0&&
           xz_json_get_int(&s->view.schema->doc,token,"maxBytes",&cap))goto bad;
        if(cap<minimum[i])goto bad;
    }
    if(!rmio_capable(c,until))goto bad;
    unsigned required=t->capabilities==3?6U:t->capabilities==1?1U:2U;
    if((m->actions&required)!=required)goto bad;
    s->keeper=c->keeper;char out[8193];size_t n;
    if(rmio_action(c,s,m->status_action,NULL,NULL,until,out,&n))goto bad;
    s->logged=1;s->expires=until;c->slots[index]=s;return 0;
bad:ext_settings_close(&s->view);free(s);return -1;
}
int rmio_refresh(struct rmio_context *c,const struct rmio_target *t,const char *id,
        unsigned timeout,uint64_t until) {
    if(rmio_reentered(c)||!c||c->active||rmio_active||c->uncertain||!c->owner_bound||!id||!id[0]||
       strnlen(id,sizeof(c->request_id))>=sizeof(c->request_id)||c->request_id[0])return -1;
    struct rmio_slot *s=rmio_find(c,t);if(!s)return -1;
    /* Clear the old observation before any failure: retained bytes/old login
     * must not survive a failed explicit status check as usable readiness. */
    s->logged=0;s->expires=0;
    uint64_t now=rmio_now(c);struct lk_instance keeper;
    if(!now||until<=now||until-now>timeout||!timeout||timeout>10000||
       rmio_current(c,c->epoch,c->revision)||!lx06_scripts_allowed()||s->view.owner_lock<0||
       !ext_settings_current(&s->view)||rmio_read_instance(s->keeper.pid,&keeper,NULL)||
       !lki_equal(&keeper,&s->keeper))return -1;
    strcpy(c->request_id,id);char out[8193];size_t size;
    int rc=rmio_action(c,s,s->view.schema->structured.status_action,NULL,NULL,until,out,&size);
    c->request_id[0]=0;
    if(rc)return -1;
    s->logged=1;s->expires=until;return 0;
}
int rmio_invoke(struct rmio_context *c,const struct rmio_target *t,const char *request,
        const char *prompt,unsigned timeout,uint64_t until,char out[8193],size_t *size) {
    if(!size||!out)return -1;*size=0;out[0]=0;
    if(rmio_reentered(c)||!c||!request||!prompt)return -1;
    if(strnlen(request,EXT_CAP+1)>EXT_CAP||strnlen(prompt,2049)>2048){errno=EMSGSIZE;return -1;}
    uint64_t now=rmio_now(c);xz_json_doc d;char task[33],id[96];
    if(!now||until<=now||until-now>timeout||timeout>10000||!rmio_available(c,t)||!request||!prompt||
       strnlen(request,8193)>8192||xz_json_parse(&d,request,strlen(request))||
       !ext_raw_eq(&d,xz_json_object_get(&d,0,"version"),"1")||
       !ext_text(&d,0,"task",task,sizeof(task),1)||!ext_text(&d,0,"request_id",id,sizeof(id),1))return -1;
    struct rmio_slot *s=rmio_find(c,t);unsigned bit=!strcmp(task,"intent")?1:!strcmp(task,"extract")?2:!strcmp(task,"understand")?4:0;
    if(!bit||!(s->view.schema->structured.actions&bit)||
       (bit==1&&!(t->capabilities&1))||(bit==2&&!(t->capabilities&2))||(bit==4&&t->capabilities!=3))return -1;
    strcpy(c->request_id,id);
    int rc=rmio_action(c,s,task,request,prompt,until,out,size);c->request_id[0]=0;return rc;
}
void rmio_cancel(struct rmio_context *c,const char *id) {
    if(!c||!id||!c->active||!c->request_id[0]||strcmp(id,c->request_id))return;
    /* The serial owner pumps revocation through current(). This function is
     * not a signal handler and must not be called concurrently from a thread. */
    c->canceled=1;
}
void rmio_diagnostics(struct rmio_context *c,struct rmio_diagnostics *out){if(out)*out=c?c->evidence:(struct rmio_diagnostics){0};}
void rmio_destroy(struct rmio_context *c) {
    if(rmio_reentered(c)||!c||c->active)return;
    for(int i=0;i<RMIO_SLOTS;i++)if(c->slots[i]){ext_settings_close(&c->slots[i]->view);free(c->slots[i]);}
    memset(c,0,sizeof(*c));free(c);
}
