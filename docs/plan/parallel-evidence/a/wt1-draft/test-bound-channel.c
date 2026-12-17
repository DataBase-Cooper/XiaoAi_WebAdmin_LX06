/* Deterministic host ASR/owner observation, never an audio or lease provider. */
#define _GNU_SOURCE
#include "bound-channel.h"
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
/* Linker observation only: the WINDOW calls the unique matcher once;
 * dispatch/take must consume that result without invoking it again. */
static int bc_match_count;
int __real_lx06_template_match(const char *,const struct lx06_match_candidate *,int,struct lx06_match_result *);
int __wrap_lx06_template_match(const char *s,const struct lx06_match_candidate *c,int n,struct lx06_match_result *r) {
    bc_match_count++;return __real_lx06_template_match(s,c,n,r);
}
int bc_matches(void) {return bc_match_count;}
struct bc_fixture {
    struct bound_channel *channel;
    int valid, guards, opens, closes, active, polls, feeds, sinks;
    int open_fail, poll_fail, feed_fail, revoke_poll, revoke_open, revoke_feed;
    int pending, speech, sink_result, reenter, nested_result;
    uint64_t at, owner, epoch;
    char text[513], selected[65];
    struct wt1_dispatch saved;
};
static int bc_current(void *ctx,const char *script,uint64_t owner,uint64_t epoch) {
    struct bc_fixture *f=ctx;f->guards++;
    return !f->valid || strcmp(script,f->selected) || owner!=f->owner || epoch!=f->epoch;
}
static int bc_asr_open(void *ctx) {
    struct bc_fixture *f=ctx;f->opens++;
    if(f->revoke_open) f->valid=0;
    if(f->open_fail) return -1;
    if(f->active) abort();
    f->active=1;return 0;
}
static void bc_asr_close(void *ctx) {
    struct bc_fixture *f=ctx;f->closes++;
    if(!f->active) abort();
    f->active=0;
}
static int bc_asr_poll(void *ctx,char *text,size_t cap,uint64_t now) {
    (void)now;struct bc_fixture *f=ctx;f->polls++;
    if(!f->active) abort();
    if(f->revoke_poll) f->valid=0;
    if(f->poll_fail) return -1;
    if(!f->pending) return 0;
    f->pending=0;
    if(strlen(f->text)>=cap) return -1;
    strcpy(text,f->text);return 1;
}
static int bc_asr_feed(void *ctx,const void *pcm,size_t bytes,uint64_t now) {
    (void)pcm;(void)bytes;(void)now;struct bc_fixture *f=ctx;f->feeds++;
    if(!f->active) abort();
    if(f->revoke_feed) f->valid=0;
    return f->feed_fail?-1:0;
}
static int bc_asr_readers(void *ctx) { return ((struct bc_fixture *)ctx)->active; }
static int bc_asr_speech(void *ctx,uint64_t *at) {
    struct bc_fixture *f=ctx;*at=f->at;return f->speech;
}
void *bc_fixture_new(void) {
    struct bc_fixture *f=calloc(1,sizeof(*f));if(f) f->valid=1;return f;
}
int bc_start(struct bc_fixture *f,const struct cfg *c,const char *script,
             const char *source,const char *wake,uint64_t owner,uint64_t epoch,uint64_t now,int asr) {
    if(f->channel || !script || strlen(script)>64) return -1;
    strcpy(f->selected,script);f->owner=owner;f->epoch=epoch;
    struct lx06_listen_asr a={f,bc_asr_open,bc_asr_close,bc_asr_feed,
                             bc_asr_poll,bc_asr_readers,bc_asr_speech};
    f->channel=bound_channel_open(c,script,source,wake,owner,epoch,bc_current,f,asr?&a:NULL,now);
    return f->channel?0:-1;
}
int bc_final(struct bc_fixture *f,const char *text) {
    if(!text || strlen(text)>512) return -1;
    strcpy(f->text,text);f->pending=1;return 0;
}
void bc_option(struct bc_fixture *f,int mode,int value) {
    switch(mode) {
    case 0:f->valid=value;break; case 1:f->open_fail=value;break;
    case 2:f->poll_fail=value;break; case 3:f->feed_fail=value;break;
    case 4:f->revoke_poll=value;break; case 5:f->revoke_open=value;break;
    case 6:f->sink_result=value;break; case 7:f->reenter=value;break;
    case 8:f->revoke_feed=value;break;
    default:abort();
    }
}
void bc_speech(struct bc_fixture *f,int seen,uint64_t at) {f->speech=seen;f->at=at;}
int bc_stat(const struct bc_fixture *f,int mode) {
    switch(mode) {
    case 0:return f->opens;case 1:return f->closes;case 2:return f->active;
    case 3:return f->polls;case 4:return f->feeds;case 5:return f->sinks;
    case 6:return f->guards;case 7:return f->nested_result;default:return -1;
    }
}
int bc_poll(struct bc_fixture *f,uint64_t now,struct lx06_listen_outcome *out) {
    return bound_channel_poll(f->channel,now,out);
}
int bc_feed(struct bc_fixture *f,uint64_t now) {return bound_channel_feed(f->channel,"pcm",3,now);}
int bc_prompt_done(struct bc_fixture *f,int played,uint64_t now,uint64_t owner,uint64_t epoch) {
    return bound_channel_prompt_done(f->channel,played,now,owner,epoch);
}
static int bc_sink(void *ctx,const struct wt1_dispatch *delivery) {
    struct bc_fixture *f=ctx;f->sinks++;f->saved=*delivery;
    if(f->reenter) f->nested_result=bound_channel_take(f->channel,f->owner,f->epoch,bc_sink,f);
    return f->sink_result;
}
int bc_take(struct bc_fixture *f,uint64_t owner,uint64_t epoch,struct wt1_dispatch *out) {
    int rc=bound_channel_take(f->channel,owner,epoch,bc_sink,f);
    if(out) *out=f->saved;
    return rc;
}
void bc_cancel(struct bc_fixture *f,uint64_t now) {bound_channel_cancel(f->channel,now);}
void bc_retire(struct bc_fixture *f) {bound_channel_close(f->channel);f->channel=NULL;}
void bc_fixture_free(struct bc_fixture *f) {if(f) {bc_retire(f);free(f);}}
size_t bc_outcome_size(void) {return sizeof(struct lx06_listen_outcome);}
size_t bc_delivery_size(void) {return sizeof(struct wt1_dispatch);}
size_t bc_channel_size(void) {return sizeof(struct cfg);} /* parser allocation */
#ifdef BOUND_CHANNEL_RUNNER
#include <dirent.h>
#define CHECK(v) do {if(!(v)) {fprintf(stderr,"check failed line %d\n",__LINE__);return 1;}} while(0)
static int fd_count(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(int argc,char **argv) {
    CHECK(argc==3);int before=fd_count();CHECK(before>=0);
    struct cfg *c=malloc(sizeof(*c));CHECK(c);
    for(int i=0;i<30;i++) {
        int fd=open(argv[1],O_RDONLY|O_CLOEXEC);CHECK(fd>=0);
        CHECK(!decl_read_fd(fd,c));close(fd);
        struct bc_fixture *f=bc_fixture_new();CHECK(f);
        CHECK(!bc_start(f,c,"target.sh","official","小爱同学",3,4,1000,1));
        /* Entire effective input can disappear after the synchronous snapshot. */
        memset(c,0,sizeof(*c));
        CHECK(!bc_final(f,argv[2]));struct lx06_listen_outcome out;
        CHECK(bc_poll(f,1001,&out)==1&&out.status==LX06_LISTEN_HIT);
        CHECK(out.match.index>=128 && !f->active && f->opens==1 && f->closes==1);
        struct wt1_dispatch value;bc_option(f,7,1);
        CHECK(!bc_take(f,3,4,&value)&&value.match.index==out.match.index&&!value.legacy);
        CHECK(f->sinks==1&&f->nested_result==-1&&bc_take(f,3,4,NULL)==-1);
        bc_retire(f);CHECK(!strcmp(value.script,"target.sh")&&value.match.var_count>0);
        bc_fixture_free(f);
        const char *raw="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCAL-CHANNEL: 播放{song}\n";
        CHECK(!cfg_parse(raw,strlen(raw),c));f=bc_fixture_new();CHECK(f);
        CHECK(!bc_start(f,c,"target.sh","official","小爱同学",3,5,2000,1));
        CHECK(!bc_final(f,"播放"));CHECK(!bc_poll(f,2001,&out)&&out.prompt_pending&&!f->active);
        CHECK(bc_prompt_done(f,1,9000,3,4)==-1&&!f->active);
        CHECK(!bc_prompt_done(f,1,9000,3,5)&&f->active);
        CHECK(!bc_final(f,"播放晴天"));bc_option(f,4,1);
        CHECK(bc_poll(f,9001,&out)==1&&out.status==LX06_LISTEN_CANCELLED);
        CHECK(bc_take(f,3,5,NULL)==-1&&!f->active&&f->opens==2&&f->closes==2);
        bc_fixture_free(f);CHECK(fd_count()==before);
    }
    free(c);puts("30 full snapshots + 30 reask/revocation cycles; fd stable; no audio");return 0;
}
#endif
