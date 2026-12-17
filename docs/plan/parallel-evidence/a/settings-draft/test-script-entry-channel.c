/* Host-only composition: original loaded settings owner -> retained script
 * entry -> original WINDOW/dispatch. No App selection, model service or TTS. */
#include "recognition-owner.inc"
static int se_capture(void *scope,void *ctx) {
    struct es_request *q=ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,ce_close_asr,es_asr_feed,
        es_asr_poll,ce_readers,es_speech};
    ce=rec_entry_open_script(scope,q->fd,q->path,"demo.sh",q->source,"唤醒",3,4,
        es_review,NULL,ce_owner,NULL,rw_resolve_prompt,ce_ready,NULL,"fixture_rec",&asr,0);
    return ce?0:-1;
}
int se_prepare(const char *path,const char *source) {
    if(ce||wm_active) return -1;
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;
    if(fd<0) return -1;
    struct es_request q={fd,path,NULL,source};
    int rc=ctl_writer_run(se_capture,&q,NULL,NULL,&result);close(fd);return rc?rc:result;
}
int se_resolve(void *ctx,int scope,const char *id,const char *prompt,char *out) {
    return rw_resolve_prompt(ctx,scope,id,prompt,out);
}
int se_ready(void *ctx,int scope,const struct rec_channel *channel) {
    return rw_ready(ctx,scope,channel);
}
#ifdef SCRIPT_ENTRY_CHANNEL_RUNNER
static int se_fds(void) {
    DIR *dir=opendir("/proc/self/fd");assert(dir);int n=0;
    while(readdir(dir)) n++;
    assert(!closedir(dir));return n;
}
static const char se_header[]="# LX06-OFFICIALWAKEUP: on\n# LX06-LOCALWAKEUP: on\n"
    "# 小爱通道唤醒词: 官方固定,(官方 OR 官用){query}\n"
    "# LX06-LOCAL-CHANNEL: 本地固定|(本地 OR 本用){query}\n";
int main(void) {
    uh_first_init();int before=se_fds();
    for(int cycle=0;cycle<40;cycle++) {
        uh_init();ce_reset();es_write(APPPERSIST "/demo.sh",se_header,O_TRUNC);
        if(cycle%2) es_write(APPPERSIST "/demo.sh",
            "# LX06-PHONE-APPS: first,second\n# LX06-FIRST-CTL: 暂停 => pause\n"
            "# LX06-SECOND-CTL: 继续 => resume\n",O_APPEND);
        es_write(APPPERSIST "/demo.sh","exit 2\n",O_APPEND);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
        assert(!se_prepare(APPPERSIST,cycle%2?"local":"official"));
        struct lx06_listen_outcome out;
        assert(ce_poll(cycle%2?"本用 A B，C！":"官用 A B，C！",10,&out)==1);
        assert(out.status==LX06_LISTEN_HIT&&out.match.index==1&&out.branch==1);
        assert(!ce_take(3,4)&&ce_take(3,4)<0&&es_sinks==1&&es_matches==1);
        assert(!strcmp(ce_saved.match.vars[0].value,"A B，C"));
        ce_release();assert(!es_active&&es_opens==es_closes&&se_fds()==before);
        ce_reset();assert(!se_prepare(APPPERSIST,"official"));
        es_config(3,1,0,0);
        assert(ce_poll("官方固定",10,&out)==1&&out.status==LX06_LISTEN_CANCELLED);
        assert(ce_take(3,4)<0&&!es_sinks&&!es_active);ce_release();assert(se_fds()==before);
        ce_reset();es_write(APPPERSIST "/demo.sh",se_header,O_TRUNC);
        es_write(LX06_SETTINGS_DIR "/demo.sh.json",
            "{\"fixture_rec\":\"{\\\"channels\\\":{\\\"local\\\":{\\\"mode\\\":\\\"off\\\"},"
            "\\\"official\\\":{\\\"mode\\\":\\\"off\\\"}}}\"}",O_TRUNC);
        assert(!se_prepare(APPPERSIST,"local")&&!es_opens&&!es_matches);
        assert(!ce_take(3,4)&&ce_saved.legacy&&ce_take(3,4)<0);
        ce_release();ce_reset();assert(se_prepare(APPPERSIST,"official")<0);
        assert(!es_opens&&!es_sinks&&!es_matches);ce_release();assert(se_fds()==before);
    }
    ce_reset();es_write(APPPERSIST "/demo.sh",se_header,O_TRUNC);
    es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_TRUNC);
    assert(!se_prepare(APPPERSIST,"local"));int allocations=ce_allocations;ce_release();
    for(int at=1;at<=allocations;at++) {
        ce_reset();ce_option(2,at);assert(se_prepare(APPPERSIST,"local")<0);
        assert(!es_active&&!es_opens);ce_release();assert(se_fds()==before);
    }
    ce_reset();puts("40 script entry cycles; zero/two Apps; hit/revoke/direct/off; allocation refusal; FD stable");
    return 0;
}
#endif
