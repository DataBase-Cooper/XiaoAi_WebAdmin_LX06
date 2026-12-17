/* Original source consumers for direct defaults; no hand-built PP plans. */
#include "test-t283-direct-fixtures.h"
static int a07_direct_case(int argc,char **argv) {
    assert(argc==2);unsigned n=(unsigned)atoi(argv[1]);assert(n<sizeof(dp_cases)/sizeof(dp_cases[0]));ts_case=&dp_cases[n].value;
    setvbuf(stdout,NULL,_IONBF,0);assert(rm_json(&ts_caps_doc,ts_case->caps));
    br_caps_begin(&ac_caps,4);assert(br_caps_accept(&ac_caps,4,32,ts_case->caps,strlen(ts_case->caps))==BR_CAPS_OK);
    assert(br_caps_validate(&ac_snapshot,ts_case->caps,strlen(ts_case->caps))==BR_CAPS_OK);
    int opened=ts_open();fprintf(stderr,"case=%s opened=%d\n",ts_case->name,opened);
    if(opened){assert(!strcmp(ts_case->fail,"prepare")&&!ac_sinks);ac_release();printf("PASS %s refused original source before dispatch\n",ts_case->name);return 0;}
    int polled=ac_poll(ts_case->text);
    if(!strcmp(ts_case->fail,"prepare")) {
        assert((polled<0||ac_source->model.preparation.state==PP_FAILED||ac_source->model.preparation.state==PP_EMPTY)&&!ac_sinks);
        assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks);ac_release();
        printf("PASS %s original preparation/caps refuses invalid typed or unused default\n",ts_case->name);return 0;
    }
    assert(polled==1);
    if(*ts_case->reply) {
        assert(ac_source->model.preparation.state==PP_NEEDS_REPLY);
        if(dp_cases[n].pending_fields) {
            const struct pp_request *pending=&ac_source->model.preparation;
            assert(pending->values.missing_fields==dp_cases[n].pending_fields);
            assert(!pending->values.missing_args&&!ac_sinks);
            for(size_t f=0;f<pending->plan.fields;f++)
                assert(!pending->plan.field[f].has_default&&!pending->field_values[f][0]);
        }
        struct wt1_dispatch hit=ac_source->model.preparation.hit;
        if(!strcmp(ts_case->fail,"reply-begin")) {
            assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,11)<0&&!ac_sinks&&!ar_prompts);
            assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks);
            ac_release();puts("PASS independent required variable retains missing status; original reply producer refuses absent mapping");return 0;
        }
        assert(!rec_source_preparation_reply_begin(ac_source,ar_play,NULL,11));
        assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,21)<0&&ar_prompts==1);
        es_text=ts_case->reply;int reply=rec_source_preparation_reply_poll(ac_source,22);es_text=NULL;
        if(!strcmp(ts_case->fail,"reply")) {
            assert(reply<0&&!ac_sinks);assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,23)<0&&ar_prompts==1);
            ac_release();printf("PASS %s strict typed reply refusal without second allowance\n",ts_case->name);return 0;
        }
        assert(reply==1&&ac_source->model.preparation.state==PP_READY&&!memcmp(&hit,&ac_source->model.preparation.hit,sizeof(hit)));
    }
    assert(ac_source->model.preparation.state==PP_READY);
    for(size_t a=0;a<ac_source->model.preparation.plan.args;a++) {
        const struct pp_arg *arg=&ac_source->model.preparation.plan.arg[a];
        if(arg->field<0)assert(!arg->has_default&&!arg->default_value[0]);
    }
    if(dp_cases[n].nofill) {
        const struct pp_request *prepared=&ac_source->model.preparation;
        for(size_t f=0;f<prepared->plan.fields;f++)
            assert(!prepared->plan.field[f].has_default&&!prepared->field_values[f][0]);
    }
    if(!strcmp(ts_case->mutate,"source"))es_write(APPPERSIST "/demo.sh","# mutated\n",O_APPEND);
    if(!strcmp(ts_case->mutate,"settings"))es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
    if(!strcmp(ts_case->mutate,"caps"))br_caps_forget(&ac_caps);
    if(!strcmp(ts_case->mutate,"capsrange")){
        char next[4096];strcpy(next,ts_case->caps);char *max=strstr(next,"\"max\":10");assert(max);
        max[6]='2';memmove(max+7,max+8,strlen(max+8)+1);
        assert(br_caps_accept(&ac_caps,4,32,next,strlen(next))==BR_CAPS_OK);
    }
    if(!strcmp(ts_case->mutate,"cancel"))rec_source_cancel(ac_source,23);
    int taken=rec_source_take(ac_source,3,4,es_sink,NULL);
    if(!strcmp(ts_case->fail,"take")){assert(taken<0&&!ac_sinks);ac_release();printf("PASS %s stale/cancel/live authority refusal\n",ts_case->name);return 0;}
    assert(!taken&&ac_sinks==1);assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1);
    ts_check_output();assert(!ac_invokes);
    printf("PASS %s original source -> typed PP -> original caps consumer once json=%s default_checks=%d\n",ts_case->name,ts_last_json,ts_default_checks);
    ac_release();return 0;
}



static int dp_save_source(void *scope,void *ctx) {
    (void)ctx;
    struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_CTL,
        .validate=ts_plan,.caps_snapshot=&ac_snapshot};
    struct rm_io io={ac_now,ac_io_current,ac_available,ac_invoke,ac_cancel_io,NULL,NULL,NULL};
    const char *policy="{\"recognition\":{\"fixed_enabled\":true,\"regex_enabled\":false},\"model_understanding\":{\"enabled\":false,\"connections\":[],\"intent_connections\":[],\"extract_connections\":[]},\"channels\":{\"local\":{\"mode\":\"off\"},\"official\":{\"mode\":\"off\"}}}";
    const char *regex_policy="{\"recognition\":{\"fixed_enabled\":false,\"regex_enabled\":true},\"model_understanding\":{\"enabled\":false,\"connections\":[],\"intent_connections\":[],\"extract_connections\":[]},\"channels\":{\"local\":{\"mode\":\"off\"},\"official\":{\"mode\":\"off\"}}}";
    if(ts_case->branch>=0)policy=regex_policy;
    return rm_effective_save_locked(ctl_writer_store(scope),ctl_writer_lock(scope),&spec,1,0,policy,&io,4,9,ts_save_guard,NULL);
}
static int a07_direct_save_case(int argc,char **argv) {
    assert(argc==2);unsigned n=(unsigned)atoi(argv[1]);assert(n<sizeof(dp_cases)/sizeof(dp_cases[0]));
    ts_case=&dp_cases[n].value;assert(ts_case->model);setvbuf(stdout,NULL,_IONBF,0);
    assert(rm_json(&ts_caps_doc,ts_case->caps));
    assert(br_caps_validate(&ac_snapshot,ts_case->caps,strlen(ts_case->caps))==BR_CAPS_OK);
    uh_first_init();uh_init();es_reset();
    es_write(APPPERSIST "/demo.sh",ts_case->script,O_CREAT|O_TRUNC);assert(!chmod(APPPERSIST "/demo.sh",0700));
    es_write(LX06_SETTINGS_DIR "/demo.sh.json",ts_case->record,O_CREAT|O_TRUNC);
    int result=-1;int rc=ctl_writer_run(dp_save_source,NULL,NULL,NULL,&result);
    char record[CFG_BYTES+1]={0};int fd=open(LX06_SETTINGS_DIR "/demo.sh.json",O_RDONLY|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    ssize_t length=read(fd,record,CFG_BYTES);assert(length>=0);record[length]=0;close(fd);
    if(*ts_case->fail) {
        assert((rc||result)&&!strcmp(record,ts_case->record)&&!ac_sinks&&!es_opens);
        puts("PASS invalid disabled/shadowed default rejected before original atomic save; exact record preserved");
    } else {
        assert(!rc&&!result&&strcmp(record,ts_case->record)&&ts_save_guard_calls>0&&!ac_sinks&&!es_opens);
        xz_json_doc d;char saved[2049],policy[2049];assert(rm_json(&d,record));
        assert(ext_text(&d,0,"seed",saved,sizeof(saved),1)&&!strcmp(saved,"saved"));
        assert(ext_text(&d,0,"fixture_rec",policy,sizeof(policy),1));assert(strstr(policy,"\"regex_enabled\":false"));
        puts("PASS valid script and saved defaults permit original guarded policy save; saved value preserved");
    }
    return 0;
}
