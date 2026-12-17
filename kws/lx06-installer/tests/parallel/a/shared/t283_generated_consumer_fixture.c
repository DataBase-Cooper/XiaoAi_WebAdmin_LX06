#include "generator-declaration-scoped.h"
static int gc_completion(void *ctx,const char *key,const char *raw,const struct cfg_row *row,unsigned flags) {
    (void)raw;char app[33];
    if(flags!=CFG_ROW_COMPLETION||!key||ctl_key(key,app)!=2||strlen(key)<4||strcmp(key+strlen(key)-4,"-CTL"))return -1;
    return ctl_completion_schema_approve(ctx,app,row);
}
/* Same artifact fd, original bounded extension parser, original scoped reader
 * and compiler. No settings view is invented for this immutable generation. */
int gen_verify_generated_fd(int fd,const char *app,const struct gen_field *fields,size_t field_count,
        const struct gen_candidate *candidates,size_t candidate_count,struct gen_summary *out) {
    if(!out)return CFG_INVALID;
    struct ext_schema *schema=calloc(1,sizeof(*schema));if(!schema)return CFG_CAPACITY;
    SETTINGS_STAT before,after;struct gen_summary next;int rc=CFG_INVALID;
    if(SETTINGS_FSTAT(fd,&before)||!S_ISREG(before.st_mode))goto done;
    int parsed=ext_read(fd,schema);if(parsed!=1)goto done;
    rc=gen_verify_fd_rows(fd,app,fields,field_count,candidates,candidate_count,&next,gc_completion,schema);
    if(!rc&&(SETTINGS_FSTAT(fd,&after)||!ext_settings_identity(&before,&after)))rc=CFG_INVALID;
    if(!rc)*out=next;
done:memset(schema,0,sizeof(*schema));free(schema);return rc;
}
/* Exact emitter output is already at APPPERSIST/demo.sh. Never regenerate it. */
static int gc_run(int argc,char **argv) {
    assert(argc==6);const char *text=argv[1],*expected=argv[2];
    int branch=atoi(argv[3]),fault=atoi(argv[4]),record_mode=atoi(argv[5]);uh_first_init();
    assert(!chmod(APPPERSIST "/demo.sh",0700));
    br_caps_begin(&ac_caps,4);
    assert(br_caps_accept(&ac_caps,4,32,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    assert(br_caps_validate(&ac_snapshot,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    al_expected_branch=branch;
    assert(!al_open_existing(record_mode==1?ac_record_saved:ac_record_default,"local"));
    assert(ac_poll(text)==1);
    assert(ac_source->status==REC_DETERMINISTIC);
    assert(!ac_source->ready&&!ac_source->policy_ctx&&!ac_source->model.retained_chain);
    if(record_mode==2) {
        assert(ac_source->model.preparation.state==PP_NEEDS_REPLY&&!ac_sinks);
        struct wt1_dispatch hit=ac_source->model.preparation.hit;
        assert(!rec_source_preparation_reply_begin(ac_source,ar_play,NULL,11)&&ar_prompts==1);
        assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,21)<0&&ar_prompts==1);
        es_text="detail answer";assert(rec_source_preparation_reply_poll(ac_source,22)==1);es_text=NULL;
        assert(!memcmp(&hit,&ac_source->model.preparation.hit,sizeof(hit)));
    }
    if(fault==1)es_write(APPPERSIST "/demo.sh","# changed after preparation\n",O_APPEND);
    else if(fault==2)rec_source_cancel(ac_source,12);
    int rc=rec_source_take(ac_source,3,4,es_sink,NULL);
    if(fault){assert(rc<0&&ac_sinks==0);puts("PASS generated artifact invalidation -> zero original delivery");}
    else {
        assert(!rc&&ac_sinks==1&&!ac_invokes);
        assert(ac_values.count==1&&!strcmp(ac_value("detail"),expected));
        assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1);
        puts("PASS exact generated artifact -> original CTL/PP/caps -> one original delivery");
    }
    ac_release();return 0;
}
#ifdef GC_RUNNER
int main(int argc,char **argv){return gc_run(argc,argv);}
#endif
