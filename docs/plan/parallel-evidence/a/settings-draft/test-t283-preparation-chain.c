/* Registered A07 original consumers; no product/device acceptance claim. */
static int a07_default_case(int argc,char **argv){
    int which=argc>1?atoi(argv[1]):0;
    setvbuf(stdout,NULL,_IONBF,0);uh_first_init();
    br_caps_begin(&ac_caps,4);assert(br_caps_accept(&ac_caps,4,32,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    assert(br_caps_validate(&ac_snapshot,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    const char *script=which==2?ac_regex:which==3?ac_capture:which==4?ac_no_default:
        which==5?ac_unknown_source:which==6?ac_unknown_target:which==7?ac_ambiguous:which==8?ac_wrong_type:ac_fixed;
    if(which==9){
        struct cfg *c=calloc(1,sizeof(*c));assert(c);
        const char *raw="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n";
        assert(cfg_parse(raw,strlen(raw),c)<0);free(c);puts("PASS no retained proof: original parser refuses absent capture");return 0;
    }
    int loaded=ac_load(script,which==1||which==4?ac_record_default:ac_record_saved);fprintf(stderr,"load=%d\n",loaded);
    if(which>=5&&which<=8){assert(loaded<0&&!ac_sinks&&!es_opens);ac_release();printf("PASS invalid original binding case=%d refused before ASR/sink\n",which);return 0;}
    assert(!loaded);
    assert(!ac_chain->enabled&&!ac_chain->model_intents[0].allow);
    if(which==50){int result=-1;assert(!ctl_writer_run(ac_bypass_capture,NULL,NULL,NULL,&result)&&!result);ac_release();return 0;}
    int opened=ac_open(which==1?"official":"local");fprintf(stderr,"open=%d\n",opened);assert(!opened);
    if(which==10)rec_source_cancel(ac_source,1);
    if(which>=20&&which<35){ac_hook=1+(which-20)/3;ac_action=1+(which-20)%3;}
    if(which>=40&&which<=42){
        ac_hook=4;ac_action=which-39;ac_release();assert(ac_hook_calls==1&&!ac_sinks);printf("PASS normal close callback action=%d\n",which-39);return 0;
    }
    assert(ac_poll(which==2||which==3?"inspect spoken":"inspect")==1);
    if(which==4){assert(ac_source->model.preparation.state==PP_NEEDS_REPLY);assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks);ac_release();puts("PASS missing default retains pending request with zero delivery");return 0;}
    if(which==11)es_write(APPPERSIST "/demo.sh","# changed after HIT\n",O_APPEND);
    if(which==12)es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
    int denied=which>=10&&which<=12;
    if(which>=20&&which<35&&ac_action!=1&&ac_hook_calls)denied=1;
    if(denied){assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks);ac_release();printf("PASS revoked request case=%d zero delivery\n",which);return 0;}
    assert(ac_source->model.preparation.state==PP_READY);
    int taken=rec_source_take(ac_source,3,4,es_sink,NULL);fprintf(stderr,"take=%d sinks=%d\n",taken,ac_sinks);assert(!taken&&ac_sinks==1);
    assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1);
    assert(!strcmp(ac_value("detail"),which==1?"script-default":which==3?"spoken":"saved-detail"));
    assert(ac_values.count==(which==2?2U:1U));
    if(which==2){assert(!strcmp(ac_value("value"),"spoken"));assert(ac_delivered.match.kind==LX06_MATCH_TEMPLATE&&ac_delivered.match.var_count==1&&!strcmp(ac_delivered.match.vars[0].name,"query"));}
    else if(which==3)assert(ac_delivered.match.kind==LX06_MATCH_TEMPLATE&&ac_delivered.match.var_count==1&&!strcmp(ac_delivered.match.vars[0].value,"spoken"));
    else assert(ac_delivered.match.kind==LX06_MATCH_EXACT&&ac_delivered.match.var_count==0);
    if(which>=20&&which<35)assert(ac_hook_calls==1&&(ac_action!=1||ac_inner_calls==1));
    ac_release();printf("PASS case=%d original matcher -> retained defaults/capture -> original poll/take once; model disabled; invoke=0\n",which);return 0;
}

/* Synthetic ASR/prompt callbacks only. Source CTL declarations produce the
 * actual PP plan and answer projection; the fixture supplies neither object. */
static const char *ar_script="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-DEMO-CTL: detail {detail} => perform detail={detail}\n# LX06-DEMO-CTL: other {detail} => reject detail={detail}\n# LX06-DEMO-CTL: override {detail} => perform detail={detail} value=other\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";

static int ar_prompts,ar_prompt_mode;
static int ar_play(void *ctx,const char *text,uint64_t *at) {
    (void)ctx;assert(text&&*text&&!es_active);
    assert(ac_source->model.preparation.reply_started==1);ar_prompts++;
    if(ar_prompt_mode==1) {
        assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,20)<0);
        assert(rec_source_preparation_reply_poll(ac_source,20)<0);
        assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0);
    } else if(ar_prompt_mode==2)rec_source_cancel(ac_source,20);
    else if(ar_prompt_mode==3)rec_source_close(ac_source);
    *at=20;return 0;
}
static int a07_reply_case(int argc,char **argv) {
    int which=argc>1?atoi(argv[1]):0;setvbuf(stdout,NULL,_IONBF,0);uh_first_init();
    br_caps_begin(&ac_caps,4);assert(br_caps_accept(&ac_caps,4,32,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    assert(br_caps_validate(&ac_snapshot,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    assert(!ac_load(ar_script,ac_record_default));assert(!ac_open("local"));
    assert(ac_poll("inspect")==1);assert(ac_source->model.preparation.state==PP_NEEDS_REPLY);
    struct wt1_dispatch original=ac_source->model.preparation.hit;
    ar_prompt_mode=which>=10&&which<=12?which-9:0;
    int begun=rec_source_preparation_reply_begin(ac_source,ar_play,NULL,11);
    fprintf(stderr,"begin=%d prompts=%d reply=%d pp=%d active=%d\n",begun,ar_prompts,ac_source->preparation_reply.state,ac_source->model.preparation.state,es_active);
    if(which==11||which==12){assert(begun<0&&ar_prompts==1&&!ac_sinks);ac_release();puts("PASS prompt callback cancels/closes without delivery");return 0;}
    assert(!begun&&ar_prompts==1&&es_active);
    assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,21)<0&&ar_prompts==1);
    if(which==4)es_write(APPPERSIST "/demo.sh","# changed before reply\n",O_APPEND);
    if(which==5)es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
    if(which==6)rec_source_cancel(ac_source,21);
    es_text=which==1?"other answer":which==2?"override answer":which==3?NULL:"detail answer";
    int rc=rec_source_preparation_reply_poll(ac_source,which==3?16001:22);es_text=NULL;
    fprintf(stderr,"reply poll=%d pp=%d sinks=%d readers=%d\n",rc,ac_source->model.preparation.state,ac_sinks,es_active);
    if(which>=1&&which<=6){
        assert(rc<0&&!ac_sinks&&!ac_invokes);
        assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks);
        assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,23)<0&&ar_prompts==1);
        ac_release();printf("PASS reply refusal case=%d zero delivery, no second allowance\n",which);return 0;
    }
    assert(rc==1&&ac_source->model.preparation.state==PP_READY&&!es_active);
    assert(!memcmp(&original,&ac_source->model.preparation.hit,sizeof(original)));
    assert(!rec_source_take(ac_source,3,4,es_sink,NULL)&&ac_sinks==1);
    assert(!strcmp(ac_value("detail"),"answer")&&!strcmp(ac_delivered.text,"inspect"));
    assert(ac_delivered.match.kind==LX06_MATCH_EXACT&&ac_delivered.match.var_count==0&&!ac_invokes);
    assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1);
    ac_release();puts("PASS original fixed command -> missing field -> one original prompt/reply -> same PP hit -> one original caps-checked consumer");return 0;
}

static const char *au_optional="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-DEMO-CTL: detail {detail} => perform detail={detail}\n# LX06-DEMO-CTL: other {detail} => reject detail={detail}\n# LX06-DEMO-CTL: override {detail} => perform detail={detail} value=other\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":false}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";

/* Actual original retained declaration -> matcher -> PP -> one question ->
 * original caps consumer. Only synthetic source/settings/ASR are supplied. */
static char au_caps_json[4096];
static void au_caps(int optional,int extra,int omit,int saved) {
    int n=snprintf(au_caps_json,sizeof(au_caps_json),
        "{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\","
        "\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"output\",\"ring\":\"none\"},"
        "\"ops\":[{\"name\":\"perform\",\"params\":{%s%s%s%s},\"timeout_ms\":5000}]}]}",
        omit?"":"\"detail\":{\"type\":\"string\",\"optional\":",omit?"":optional?"true":"false",
        omit?"":" ,\"min\":1,\"max\":64}",extra?(omit?"\"extra\":{\"type\":\"string\"}":",\"extra\":{\"type\":\"string\"}"):"");
    assert(n>0&&(size_t)n<sizeof(au_caps_json));br_caps_begin(&ac_caps,4);
    assert(br_caps_accept(&ac_caps,4,32,au_caps_json,strlen(au_caps_json))==BR_CAPS_OK);
    if(saved)assert(br_caps_validate(&ac_snapshot,au_caps_json,strlen(au_caps_json))==BR_CAPS_OK);
}
static int a07_required_case(int argc,char **argv) {
    int which=argc>1?atoi(argv[1]):0;setvbuf(stdout,NULL,_IONBF,0);uh_first_init();
    au_caps(which==1||which==2,which==3,which==4,1);
    if(which==5)memset(&ac_snapshot,0,sizeof(ac_snapshot));
    au_no_snapshot=which==6;
    int loaded=ac_load(which==1?ar_script:au_optional,which==10?ac_record_saved:ac_record_default);
    fprintf(stderr,"load=%d\n",loaded);
    if(which>=3&&which<=6){assert(loaded<0&&!es_opens&&!ac_sinks);ac_release();printf("PASS invalid source/caps mapping %d refuses before ASR\n",which);return 0;}
    assert(!loaded);
    const struct pp_plan *p=&ac_chain->effective_sources[0]->bindings[0].plan;
    assert(p->fields==1&&p->args==1&&p->field[0].required==(which==1));
    assert(p->arg[0].required==(which!=2));
    assert(!ac_open("local"));assert(ac_poll("inspect")==1);
    if(which==2||which==10){
        assert(ac_source->model.preparation.state==PP_READY);
        assert(!rec_source_take(ac_source,3,4,es_sink,NULL)&&ac_sinks==1&&au_caps_checks==1);
        assert(ac_values.count==(which==10?1U:0U));
        if(which==10)assert(!strcmp(ac_value("detail"),"saved-detail"));
        assert(!ar_prompts);ac_release();puts("PASS original optional omission/default satisfies plan with no unnecessary question");return 0;
    }
    assert(ac_source->model.preparation.state==PP_NEEDS_REPLY);
    assert(ac_source->model.preparation.values.missing_args==1);
    assert(ac_source->model.preparation.values.missing_fields==(which==1?1U:0U));
    assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks&&!au_caps_checks);
    struct wt1_dispatch original=ac_source->model.preparation.hit;
    assert(!rec_source_preparation_reply_begin(ac_source,ar_play,NULL,11)&&ar_prompts==1);
    assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,21)<0&&ar_prompts==1);
    if(which==8)es_write(APPPERSIST "/demo.sh","# changed before reply\n",O_APPEND);
    es_text="detail answer";int answered=rec_source_preparation_reply_poll(ac_source,22);es_text=NULL;
    if(which==8){assert(answered<0&&!ac_sinks&&!au_caps_checks);ac_release();puts("PASS stale source cannot deliver caps-required completion");return 0;}
    assert(answered==1&&ac_source->model.preparation.state==PP_READY&&!es_active);
    assert(!memcmp(&original,&ac_source->model.preparation.hit,sizeof(original)));
    if(which==7)au_caps(0,1,0,0); /* Live target changed; saved metadata grants nothing. */
    int taken=rec_source_take(ac_source,3,4,es_sink,NULL);
    if(which==7){assert(taken<0&&!ac_sinks&&au_caps_checks==1);ac_release();puts("PASS current live caps refuse stale saved metadata at original consumer");return 0;}
    assert(!taken&&ac_sinks==1&&au_caps_checks==1&&!strcmp(ac_value("detail"),"answer"));
    assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1&&au_caps_checks==1);
    assert(!ac_invokes&&ar_prompts==1);ac_release();
    puts("PASS script/caps required union -> original missing bit -> one original reply -> original caps-checked delivery");return 0;
}

static const char *md_fixed="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *md_capture="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect {query} => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *md_missing="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *md_duplicate="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *md_foreign="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}},{\"target\":{\"kind\":\"slot\",\"name\":\"other\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *md_wrong_type="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"number\",\"default\":\"3\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":true},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *md_saved="{\"fixture_rec\":\"{\\\"recognition\\\":{\\\"fixed_enabled\\\":true,\\\"regex_enabled\\\":true},\\\"model_understanding\\\":{\\\"enabled\\\":false,\\\"connections\\\":[],\\\"intent_connections\\\":[],\\\"extract_connections\\\":[]},\\\"channels\\\":{\\\"local\\\":{\\\"mode\\\":\\\"off\\\"},\\\"official\\\":{\\\"mode\\\":\\\"off\\\"}}}\",\"detail\":\"saved-detail\",\"query\":\"saved-query\"}";

static int a07_multiple_case(int argc,char **argv) {
 int mode=argc>1?atoi(argv[1]):0;uh_first_init();
 br_caps_begin(&ac_caps,4);assert(br_caps_accept(&ac_caps,4,32,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
 assert(br_caps_validate(&ac_snapshot,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
 const char *script=mode==2?md_capture:mode==3?md_missing:mode==4?md_duplicate:mode==5?md_foreign:mode==6?md_wrong_type:md_fixed;
 int loaded=ac_load(script,mode==1?md_saved:ac_record_default);
 if(mode>=4&&mode<=6){assert(loaded<0&&!ac_sinks);ac_release();puts("PASS ambiguous, foreign or unsupported default refused before delivery");return 0;}
 assert(!loaded);assert(!ac_open("local"));assert(ac_poll(mode==2?"inspect spoken-query":"inspect")==1);
 if(mode==3){assert(ac_source->model.preparation.state==PP_NEEDS_REPLY);assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks);ac_release();puts("PASS missing second default stays pending with zero delivery");return 0;}
 assert(ac_source->model.preparation.state==PP_READY);
 if(mode==7)es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
 if(mode==8)rec_source_cancel(ac_source,11);
 if(mode==7||mode==8){assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks);ac_release();puts("PASS source change or cancellation prevents copied defaults from escaping");return 0;}
 assert(!rec_source_take(ac_source,3,4,es_sink,NULL)&&ac_sinks==1);
 assert(!strcmp(ac_value("detail"),mode==1?"saved-detail":"script-default"));
 assert(!strcmp(ac_value("value"),mode==1?"saved-query":mode==2?"spoken-query":"query-default"));
 assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1&&!ac_invokes);
 ac_release();puts("PASS two disjoint saved/default bindings -> original source PP -> original caps consumer exactly once; user captures win");return 0;
}

static const char *ao_caps_json="{\"kind\":\"caps\",\"bridge\":true,\"bridge_version\":\"2.0\",\"apps\":[{\"app\":\"demo\",\"hook_protocol\":{\"min\":\"1.0\",\"max\":\"1.0\"},\"audio\":{\"mic\":\"none\",\"speaker\":\"output\",\"ring\":\"none\"},\"ops\":[{\"name\":\"perform\",\"params\":{\"detail\":{\"type\":\"string\",\"optional\":true,\"min\":1,\"max\":64},\"value\":{\"type\":\"string\",\"optional\":true,\"min\":1,\"max\":64}},\"timeout_ms\":5000}]}]}";
static const char *optional_first="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":false},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *optional_last="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]},{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}],\"model_intents\":[{\"intent\":\"demo.perform\",\"allow_model\":false,\"examples\":[\"inspect example\"],\"fields\":{\"detail\":{\"type\":\"string\",\"max\":64,\"required\":false},\"query\":{\"type\":\"string\",\"max\":64,\"required\":true}},\"mapping\":{\"kind\":\"op\",\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"detail\":{\"slot\":\"detail\"},\"value\":{\"slot\":\"query\"}}}}]}\n# LX06-EXTENSION-END\nexit 2\n";

static int a07_optional_order_case(int argc,char **argv){
 int order=argc>1?atoi(argv[1]):0;uh_first_init();
 br_caps_begin(&ac_caps,4);assert(br_caps_accept(&ac_caps,4,32,ao_caps_json,strlen(ao_caps_json))==BR_CAPS_OK);
 assert(br_caps_validate(&ac_snapshot,ao_caps_json,strlen(ao_caps_json))==BR_CAPS_OK);
 assert(!ac_load(order?optional_last:optional_first,ac_record_default));assert(!ac_open("local"));assert(ac_poll("inspect")==1);
 fprintf(stderr,"state=%d missing_fields=%u missing_args=%u order=%d\n",ac_source->model.preparation.state,ac_source->model.preparation.values.missing_fields,ac_source->model.preparation.values.missing_args,order);
 assert(ac_source->model.preparation.state==PP_READY);
 assert(!rec_source_take(ac_source,3,4,es_sink,NULL)&&ac_sinks==1&&ac_values.count==1);
 assert(!*ac_value("detail")&&!strcmp(ac_value("value"),"query-default"));
 assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1);ac_release();
 puts("PASS optional absent target omitted; required default consumed once independent of binding order");return 0;
}

static const char *al_fixed="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail=constant\nexit 2\n";
static const char *al_regex="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect {detail} => perform detail={detail}\nexit 2\n";
static const char *al_branch="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: (inspect OR examine){detail} => perform detail={detail}\nexit 2\n";
static const char *al_unproved="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\nexit 2\n";
static const char *al_wrong_op="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => reject detail=constant\nexit 2\n";
static const char *al_default="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *al_reply="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail}\n# LX06-DEMO-CTL: detail {detail} => perform detail={detail}\n# LX06-DEMO-CTL: other {detail} => reject detail={detail}\n# LX06-DEMO-CTL: override {detail} => perform detail={detail} value=other\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *al_multiple="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *al_multiple_capture="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect {query} => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"query\"}}]}]}\n# LX06-EXTENSION-END\nexit 2\n";
static const char *al_duplicate="# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: inspect => perform detail={detail} value={query}\n# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"A07 independent synthetic consumer\",\"fields\":[{\"name\":\"detail\",\"label\":\"Detail\",\"type\":\"text\",\"default\":\"script-default\"},{\"name\":\"query\",\"label\":\"Query\",\"type\":\"text\",\"default\":\"query-default\"}],\"actions\":[{\"id\":\"save\",\"label\":\"Save\",\"fields\":[\"detail\",\"query\"]}],\"default_bindings\":[{\"id\":\"scalar_binding\",\"source\":\"settings.detail\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]},{\"id\":\"query_binding\",\"source\":\"settings.query\",\"map\":[{\"target\":{\"kind\":\"slot\",\"name\":\"detail\"}}]}]}\n# LX06-EXTENSION-END\nexit 2\n";

static int a07_legacy_case(int argc,char **argv){
    int which=argc>1?atoi(argv[1]):0;uh_first_init();
    br_caps_begin(&ac_caps,4);assert(br_caps_accept(&ac_caps,4,32,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    assert(br_caps_validate(&ac_snapshot,ac_caps_json,strlen(ac_caps_json))==BR_CAPS_OK);
    const char *script=which==1?al_regex:which==2||which==3||which==10||which==11?al_default:
        which==4||which==13||which==14?al_reply:which==5?al_multiple:which==6?al_multiple_capture:
        which==7?al_branch:which==8?al_unproved:which==9?al_wrong_op:which==12?ac_fixed:
        which==16?al_duplicate:al_fixed;
    const char *record=which==2?ac_record_saved:which==6?md_saved:ac_record_default;
    al_expected_branch=which==7?1:which==1||which==6?0:-1;
    if(which==15)memset(&ac_snapshot,0,sizeof(ac_snapshot));
    int opened=al_open(script,record,which==3?"official":"local");
    fprintf(stderr,"legacy open=%d case=%d\n",opened,which);
    if(which==8||which==12||which==16){
        assert(opened<0&&!ac_sinks&&!au_caps_checks);ac_release();
        puts("PASS legacy unproved completion, model-registry alternate or duplicate source refuses before delivery");return 0;
    }
    assert(!opened&&!ac_chain&&!ac_source->model.chain);
    assert(ac_poll(which==7?"examine spoken":which==1?"inspect spoken":which==6?"inspect spoken-query":"inspect")==1);
    if(which==9||which==15){
        assert(ac_source->model.preparation.state!=PP_READY);
        assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks&&!au_caps_checks);
        ac_release();puts("PASS legacy unknown caps mapping or invalid snapshot refuses original delivery");return 0;
    }
    assert(ac_source->status==REC_DETERMINISTIC);
    if(which==4||which==13||which==14){
        assert(ac_source->model.preparation.state==PP_NEEDS_REPLY&&!ac_sinks);
        struct wt1_dispatch original=ac_source->model.preparation.hit;
        ar_prompt_mode=which==14?1:0;
        assert(!rec_source_preparation_reply_begin(ac_source,ar_play,NULL,11)&&ar_prompts==1);
        assert(rec_source_preparation_reply_begin(ac_source,ar_play,NULL,21)<0&&ar_prompts==1);
        es_text=which==13?"other answer":"detail answer";
        int answered=rec_source_preparation_reply_poll(ac_source,22);es_text=NULL;
        if(which==13){
            assert(answered<0&&rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks&&!au_caps_checks);
            ac_release();puts("PASS legacy reply cannot select another operation or use a second allowance");return 0;
        }
        assert(answered==1&&!memcmp(&original,&ac_source->model.preparation.hit,sizeof(original)));
    }
    assert(ac_source->model.preparation.state==PP_READY);
    if(which==10)es_write(APPPERSIST "/demo.sh","# stale after hit\n",O_APPEND);
    if(which==11)es_write(LX06_SETTINGS_DIR "/demo.sh.json","{}",O_CREAT|O_TRUNC);
    if(which==10||which==11){
        assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&!ac_sinks&&!au_caps_checks);
        ac_release();puts("PASS legacy retained source or settings mutation refuses copied values");return 0;
    }
    assert(!rec_source_take(ac_source,3,4,es_sink,NULL)&&ac_sinks==1&&au_caps_checks==1);
    const char *detail=which==0?"constant":which==1||which==7?"spoken":which==2||which==6?"saved-detail":
        which==4||which==14?"answer":"script-default";
    assert(!strcmp(ac_value("detail"),detail));
    if(which==5||which==6)assert(ac_values.count==2&&!strcmp(ac_value("value"),which==6?"spoken-query":"query-default"));
    else assert(ac_values.count==1);
    assert(rec_source_take(ac_source,3,4,es_sink,NULL)<0&&ac_sinks==1&&au_caps_checks==1);
    assert(!ac_invokes&&!ac_chain);ac_release();
    puts("PASS original legacy CTL without model declarations -> same preparation/reply -> original caps consumer once");return 0;
}
/* Independent original-source consumer. Synthetic owner/ASR only; strict
 * JSON and save/live caps validation are the unchanged original B consumers. */
#include "test-t283-scalar-fixtures.h"
static const struct ts_case *ts_case;
static xz_json_doc ts_caps_doc;
static char ts_last_json[RM_BYTES+1];
static int ts_default_checks;
#include "parameter-scalar-caps.inc"
static int ts_params(struct rm_writer *w,const struct pp_values *v) {
    struct pp_values empty={0};char params[LX06_BRIDGE_PAYLOAD_MAX+1];
    if(pp_scalar_params_json(v?v:&empty,params,sizeof(params),&ac_scratch))return -1;
    rm_lit(w,params);return w->bad?-1:0;
}
static int ts_cap_param(const char *name) {
    const xz_json_doc *d=&ts_caps_doc;
    int a=xz_json_object_get(d,0,"apps");if(a<0)return -1;
    a=d->tokens[a].first_child;int op=xz_json_object_get(d,a,"ops");if(op<0)return -1;
    op=d->tokens[op].first_child;int p=xz_json_object_get(d,op,"params");
    return xz_json_object_get(d,p,name);
}
static int ts_binding(const struct pp_plan *p,const struct pp_values *v) {
    if(strcmp(p->app,"demo")||strcmp(p->op,"perform"))return -1;
    struct rm_writer w={0};rm_lit(&w,"{\"app\":\"demo\",\"op\":\"perform\",\"params\":");
    if(ts_params(&w,v))return -1;
    rm_lit(&w,",\"schema\":{");size_t count=0;
    for(size_t a=0;a<p->args;a++) {
        int supplied=0;if(v)for(size_t j=0;j<v->count;j++)if(!strcmp(p->arg[a].key,v->params[j].key))supplied=1;
        if(supplied)continue;
        int schema=ts_cap_param(p->arg[a].key);if(schema<0)return -1;
        if(count++)rm_lit(&w,",");rm_quote(&w,p->arg[a].key);rm_lit(&w,":{");
        const xz_json_doc *d=&ts_caps_doc;
        for(int k=d->tokens[schema].first_child;k>=0;) {
            int value=d->tokens[k].next_sibling;char key[81];if(!rm_string(d,k,key,sizeof(key)))return -1;
            if(strcmp(key,"optional")){rm_quote(&w,key);rm_lit(&w,":");if(d->tokens[value].type==XZ_JSON_STRING){char text[257];if(!rm_string(d,value,text,sizeof(text)))return -1;rm_quote(&w,text);}else rm_slice(&w,d,value);rm_lit(&w,",");}
            k=d->tokens[value].next_sibling;
        }
        rm_lit(&w,"\"optional\":");rm_lit(&w,p->arg[a].required?"false":"true");rm_lit(&w,"}");
    }
    rm_lit(&w,"}}");if(w.bad)return -1;
    int rc=br_caps_save_bindings(&ac_snapshot,w.text,w.used,&ac_scratch);
    if(rc!=BR_CAPS_OK)fprintf(stderr,"original caps refusal=%d\n",rc);
    return rc==BR_CAPS_OK?0:-1;
}
static int ts_validate(void *ctx,const struct pp_plan *p,const struct pp_values *v,int complete) {
    (void)ctx;ac_validates++;
    /* Owner's existing whole-plan contract includes every unused default.
     * Separate original caps calls keep an overriding capture from hiding it. */
    for(size_t a=0;a<p->args;a++) {
        const struct pp_arg *arg=&p->arg[a];
        if(arg->field<0) {
            if(arg->field!=-1)return -1;
            struct pp_values one={0};one.count=1;strcpy(one.params[0].key,arg->key);
            strcpy(one.params[0].value,arg->constant);one.scalar_types[0]=arg->scalar_type?arg->scalar_type:PP_SCALAR_STRING;
            if(ts_binding(p,&one))return -1;continue;
        }
        if((size_t)arg->field>=p->fields)return -1;
        const struct pp_field *f=&p->field[arg->field];
        if(!f->has_default)continue;
        struct pp_values one={0};one.count=1;strcpy(one.params[0].key,arg->key);
        strcpy(one.params[0].value,f->default_value);one.scalar_types[0]=f->scalar_type;
        ts_default_checks++;if(ts_binding(p,&one))return -1;
    }
    if(complete&&(!v||v->missing_fields||v->missing_args))return -1;
    return ts_binding(p,v);
}
static int ts_plan(void *ctx,const struct ext_settings_view *s,const struct pp_plan *p) {
    if(!s||!s->schema||!ext_settings_current((struct ext_settings_view *)s))return -1;
    return ts_validate(ctx,p,NULL,0);
}
static int ts_sink(void *ctx,const struct wt1_dispatch *d,const struct pp_values *v) {
    (void)ctx;br_caps_plan plan;char json[LX06_BRIDGE_PAYLOAD_MAX+1];
    au_caps_checks++;if(pp_scalar_caps_operation(&ac_caps,4,v,json,sizeof(json),&ac_scratch,&plan))return -1;
    assert(d->consumed==1&&!es_active);ac_values=*v;ac_delivered=*d;ac_sinks++;strcpy(ts_last_json,json);return 0;
}
static int ts_capture_source(void *scope,void *ctx) {
    struct es_request *q=ctx;
    struct lx06_listen_asr asr={NULL,es_asr_open,ac_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    if(ts_case->model)ac_source=rec_source_open_rows(scope,q->fd,q->path,q->app,"demo.sh",q->source,"wake",3,4,
        es_review,NULL,ac_owner_current,NULL,rm_effective_prompt,rm_ready,ac_chain,"fixture_rec",&asr,0);
    else ac_source=rec_source_open_prepared(scope,q->fd,q->path,q->app,"demo.sh",q->source,"wake",3,4,
        es_review,NULL,ac_owner_current,NULL,"fixture_rec",&ac_snapshot,&asr,0);
    if(!ac_source)return -1;
    return rec_source_bind_preparation(ac_source,al_current,ts_validate,ts_sink,NULL);
}
static int ts_open(void) {
    uh_first_init();uh_init();es_reset();al_expected_branch=ts_case->branch;
    es_write(APPPERSIST "/demo.sh",ts_case->script,O_CREAT|O_TRUNC);assert(!chmod(APPPERSIST "/demo.sh",0700));
    es_write(LX06_SETTINGS_DIR "/demo.sh.json",ts_case->record,O_CREAT|O_TRUNC);
    if(ts_case->model) {
        ac_chain=calloc(1,sizeof(*ac_chain));assert(ac_chain);
        struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_CTL,
            .validate=ts_plan,.caps_snapshot=&ac_snapshot};
        struct rm_io io={ac_now,ac_io_current,ac_available,ac_invoke,ac_cancel_io,NULL,NULL,NULL};
        int rc=rm_effective_load(ac_chain,&spec,1,&io,4,9);if(rc)return rc;
    }
    int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC),result=-1;assert(fd>=0);
    struct es_request q={fd,APPPERSIST,"demo","local"};int rc=ctl_writer_run(ts_capture_source,&q,NULL,NULL,&result);close(fd);
    return rc?rc:result;
}
static void ts_check_output(void) {
    br_json *d=calloc(1,sizeof(*d));xz_json_doc expected,kinds;assert(d&&rm_json(&expected,ts_case->expected)&&rm_json(&kinds,ts_case->expected_kinds));
    assert(br_json_parse(d,ts_last_json,strlen(ts_last_json))==1);
    unsigned params=br_json_field(d,1,"params");size_t count=0;
    for(int k=expected.tokens[0].first_child;k>=0;) {
        int value=expected.tokens[k].next_sibling;char key[81],raw[257];
        assert(rm_string(&expected,k,key,sizeof(key))&&rm_string(&expected,value,raw,sizeof(raw)));
        assert(!strcmp(ac_value(key),raw));unsigned t=br_json_field(d,params,key);assert(t);
        char type[17];assert(ext_text(&kinds,0,key,type,sizeof(type),1));int kind=br_json_kind(d,t);
        assert(!strcmp(type,"int")?kind==BR_J_INT:!strcmp(type,"bool")?(kind==BR_J_TRUE||kind==BR_J_FALSE):kind==BR_J_STRING);
        count++;k=expected.tokens[value].next_sibling;
    }
    assert(count==ac_values.count);free(d);
}
static int a07_scalar_case(int argc,char **argv) {
    assert(argc==2);unsigned n=(unsigned)atoi(argv[1]);assert(n<sizeof(ts_cases)/sizeof(ts_cases[0]));ts_case=&ts_cases[n];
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
        struct wt1_dispatch hit=ac_source->model.preparation.hit;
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



static int ts_save_guard_calls;
static int ts_save_guard(void *ctx){(void)ctx;ts_save_guard_calls++;return 0;}
static int ts_save_source(void *scope,void *ctx) {
    (void)ctx;
    struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_CTL,
        .validate=ts_plan,.caps_snapshot=&ac_snapshot};
    struct rm_io io={ac_now,ac_io_current,ac_available,ac_invoke,ac_cancel_io,NULL,NULL,NULL};
    const char *policy="{\"recognition\":{\"fixed_enabled\":true,\"regex_enabled\":false},\"model_understanding\":{\"enabled\":false,\"connections\":[],\"intent_connections\":[],\"extract_connections\":[]},\"channels\":{\"local\":{\"mode\":\"off\"},\"official\":{\"mode\":\"off\"}}}";
    return rm_effective_save_locked(ctl_writer_store(scope),ctl_writer_lock(scope),&spec,1,0,policy,&io,4,9,ts_save_guard,NULL);
}
static int a07_all_default_save_case(int argc,char **argv) {
    assert(argc==2);unsigned n=(unsigned)atoi(argv[1]);assert(n<sizeof(ts_cases)/sizeof(ts_cases[0]));
    ts_case=&ts_cases[n];assert(ts_case->model);setvbuf(stdout,NULL,_IONBF,0);
    assert(rm_json(&ts_caps_doc,ts_case->caps));
    assert(br_caps_validate(&ac_snapshot,ts_case->caps,strlen(ts_case->caps))==BR_CAPS_OK);
    uh_first_init();uh_init();es_reset();
    es_write(APPPERSIST "/demo.sh",ts_case->script,O_CREAT|O_TRUNC);assert(!chmod(APPPERSIST "/demo.sh",0700));
    es_write(LX06_SETTINGS_DIR "/demo.sh.json",ts_case->record,O_CREAT|O_TRUNC);
    int result=-1;int rc=ctl_writer_run(ts_save_source,NULL,NULL,NULL,&result);
    char record[CFG_BYTES+1]={0};int fd=open(LX06_SETTINGS_DIR "/demo.sh.json",O_RDONLY|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    ssize_t length=read(fd,record,CFG_BYTES);assert(length>=0);record[length]=0;close(fd);
    if(*ts_case->fail) {
        assert((rc||result)&&!strcmp(record,ts_case->record)&&!ac_sinks&&!es_opens);
        puts("PASS invalid disabled/shadowed default rejected before original atomic save; exact record preserved");
    } else {
        assert(!rc&&!result&&strcmp(record,ts_case->record)&&ts_save_guard_calls>0&&!ac_sinks&&!es_opens);
        xz_json_doc d;char saved[2049],policy[2049];assert(rm_json(&d,record));
        assert(ext_text(&d,0,"amount",saved,sizeof(saved),1)&&!strcmp(saved,"7"));
        assert(ext_text(&d,0,"fixture_rec",policy,sizeof(policy),1));assert(strstr(policy,"\"regex_enabled\":false"));
        puts("PASS valid script and saved defaults permit original guarded policy save; saved value preserved");
    }
    return 0;
}

#include "test-t283-direct-defaults.inc"
int main(int argc,char **argv) {
    if(argc!=3)return 2;
    if(!strcmp(argv[1],"default"))return a07_default_case(argc-1,argv+1);
    if(!strcmp(argv[1],"reply"))return a07_reply_case(argc-1,argv+1);
    if(!strcmp(argv[1],"required"))return a07_required_case(argc-1,argv+1);
    if(!strcmp(argv[1],"multiple"))return a07_multiple_case(argc-1,argv+1);
    if(!strcmp(argv[1],"optional-order"))return a07_optional_order_case(argc-1,argv+1);
    if(!strcmp(argv[1],"legacy"))return a07_legacy_case(argc-1,argv+1);
    if(!strcmp(argv[1],"scalar"))return a07_scalar_case(argc-1,argv+1);
    if(!strcmp(argv[1],"direct"))return a07_direct_case(argc-1,argv+1);
    if(!strcmp(argv[1],"direct-save"))return a07_direct_save_case(argc-1,argv+1);
    if(!strcmp(argv[1],"all-default-save"))return a07_all_default_save_case(argc-1,argv+1);
    return 2;
}
