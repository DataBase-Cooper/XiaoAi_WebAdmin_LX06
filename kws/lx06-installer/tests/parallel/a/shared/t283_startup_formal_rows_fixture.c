/* Original matched dispatch -> explicit selector -> retained typed rows ->
 * original bridge caps and OPEN. Only ASR and transport owner are synthetic. */
#include "t283_startup_association_fixture.c"
#include "t283_startup_list_witness.inc"
static br_discovery sr_discovery;
static int sr_row_checks,sr_fail_rows;
static int sr_request(const struct pp_values *v,const struct rs_values *rows,struct rm_writer *w) {
    char json[RS_BYTES+1];
    if(!v||v->count||!rows||!rows->array||!rows->count||strcmp(rows->target,"members")||
       strcmp(v->app,"demo")||strcmp(v->op,"perform")||!rs_json(rows,json))return -1;
    rm_lit(w,"{\"app\":\"demo\",\"op\":\"perform\",\"params\":{\"members\":");
    rm_lit(w,json);rm_lit(w,"}}");return w->bad?-1:0;
}
static int sr_validate_rows(void *ctx,const struct pp_plan *p,const struct pp_values *v,const struct rs_values *rows) {
    (void)ctx;struct rm_writer request={0};br_caps_plan plan;
    sr_row_checks++;
    return sr_fail_rows||strcmp(p->field[0].name,"names")||sr_request(v,rows,&request)||
        br_caps_operation(&sr_discovery.caps,7,request.text,request.used,&ac_scratch,&plan)!=BR_CAPS_OK;
}
static int sr_sink(void *ctx,const struct wt1_dispatch *d,const struct pp_values *v,const struct rs_values *rows) {
    (void)ctx;char json[RS_BYTES+1];struct rm_writer request={0};
    assert(!es_active&&d->consumed&&su_entry->status==REC_DETERMINISTIC&&sr_row_checks==1);
    if(v->count||!rows||!rows->array||!rs_json(rows,json))return -1;
    rm_lit(&request,"{\"action\":\"demo.perform\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"script_id\":");
    rm_quote(&request,d->script);rm_lit(&request,",\"wake_source\":");rm_quote(&request,d->source);
    rm_lit(&request,",\"wake_text\":");rm_quote(&request,d->text);rm_lit(&request,",\"params\":{\"members\":");
    rm_lit(&request,json);rm_lit(&request,"},\"set\":{},\"audio\":{\"mic\":\"close\",\"speaker\":\"close\",\"ring\":\"close\"}}");
    if(request.bad)return -1;
    int rc=br_operation_prepare(&su_operation,7,100,request.text,request.used,su_wire,sizeof(su_wire),&su_length);
    if(rc==BR_OP_PREPARED){su_deliveries++;return 0;}return -1;
}
static int sr_capture(void *scope,void *ctx) {
    const char *source=ctx;int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    su_entry=rec_entry_capture_startup_lists(scope,fd,APPPERSIST,"demo.sh",source,"wake",3,4,es_review,NULL,
        es_current,NULL,NULL,su_no_model,NULL,"fixture_rec",0);close(fd);
    if(!su_entry)return -1;
    if(su_skip_binding) {
        if(rec_entry_bind_startup(su_entry,&su_spec,su_current,ts_validate,su_sink,NULL))return -1;
    } else if(rec_entry_bind_startup_rows(su_entry,&su_spec,su_current,ts_validate,sr_validate_rows,sr_sink,NULL))return -1;
    return rec_entry_start(su_entry,&asr,0);
}
#ifdef SR_RUNNER
int main(int argc,char **argv) {
    assert(argc==6);uh_first_init();
    const char *caps=argv[1],*text=argv[2],*source=argv[3],*fault=argv[4];int expect=atoi(argv[5]);
    su_skip_binding=!strcmp(fault,"scalar-api");sr_fail_rows=!strcmp(fault,"rows-refuse");
    assert(rm_json(&ts_caps_doc,caps)&&br_caps_validate(&ac_snapshot,caps,strlen(caps))==BR_CAPS_OK);
    assert(br_discovery_begin(&sr_discovery,7,100)==1&&br_discovery_authenticated(&sr_discovery,7,100)==1);
    assert(br_caps_accept(&sr_discovery.caps,7,32,caps,strlen(caps))==BR_CAPS_OK);
    sr_discovery.phase=BR_DISC_READY;br_operation_init(&su_operation,&sr_discovery);
    su_spec=(struct rm_effective_spec){.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",
        .scopes=1U<<(!strcmp(source,"official")?DECL_OFFICIAL:DECL_LOCAL),.validate=ts_plan,.caps_snapshot=&ac_snapshot};
    int opened=-1,polled=-1,taken=-1;struct lx06_listen_outcome out={0};
    int outer=ctl_writer_run(sr_capture,(void *)source,NULL,NULL,&opened);if(outer)opened=outer;
    if(!opened) {
        es_text=text;polled=rec_entry_poll(su_entry,10,&out);
        sl_match_witness(su_entry,text,&out);
        if(!strcmp(fault,"spent")) {
            assert(out.prompt[0]&&rec_entry_prompt_done(su_entry,1,11,3,4)==0);
            es_text="fixed";polled=rec_entry_poll(su_entry,12,&out);
            assert(rec_entry_startup_reply_begin(su_entry,su_play,NULL,13)<0);
        }
        if(!strncmp(fault,"reply:",6)||!strcmp(fault,"reply-cancel")||!strncmp(fault,"stale-reply:",12)) {
            assert(su_entry->model.preparation.state==PP_NEEDS_REPLY);
            int reply=rec_entry_startup_reply_begin(su_entry,su_play,!strcmp(fault,"reply-cancel")?(void *)1:NULL,11);
            if(!strcmp(fault,"reply-cancel"))assert(reply<0);
            else {
                assert(!reply);
                if(!strncmp(fault,"stale-reply:",12)) {
                    int fd=open(GE_WORK "/settings/demo.sh.json",O_WRONLY|O_APPEND);assert(fd>=0);
                    assert(write(fd," ",1)==1);close(fd);es_text=fault+12;
                } else es_text=fault+6;
                int replied=rec_entry_startup_reply_poll(su_entry,21);
                fprintf(stderr,"startup rows reply=%d pr=%d pp=%d row_failure=%d notice=%s\n",replied,
                    su_entry->startup_reply.state,su_entry->model.preparation.state,
                    su_entry->model.preparation.row_failure,su_entry->model.preparation.row_notice);
                assert(expect==1?replied==1:replied<0);
                assert(rec_entry_startup_reply_begin(su_entry,su_play,NULL,22)<0);
            }
        }
        if(!strcmp(fault,"cancel"))rec_entry_cancel(su_entry,11);
        if(!strcmp(fault,"record")){int fd=open(GE_WORK "/settings/demo.sh.json",O_WRONLY|O_APPEND);assert(fd>=0);assert(write(fd," ",1)==1);close(fd);}
        if(!strcmp(fault,"source")){int fd=open(APPPERSIST "/demo.sh",O_WRONLY|O_APPEND);assert(fd>=0);assert(write(fd,"\n",1)==1);close(fd);}
        taken=rec_entry_take(su_entry,!strcmp(fault,"owner")?8:3,!strcmp(fault,"epoch")?9:4,su_fallback,NULL);
    }
    fprintf(stderr,"startup rows opened=%d poll=%d status=%d branch=%d take=%d models=%d OPEN=%d pp=%d rows_checks=%d\n",
        opened,polled,su_entry?su_entry->status:-1,out.branch,taken,su_model_checks,su_deliveries,
        su_entry?su_entry->model.preparation.state:-1,sr_row_checks);
    if(expect==1) {
        assert(!opened&&polled==1&&out.status==LX06_LISTEN_HIT&&!taken&&su_deliveries==1&&!su_legacy&&su_length>48);
        assert(rec_entry_take(su_entry,3,4,su_fallback,NULL)<0&&su_deliveries==1);
        printf("OPEN_JSON=%.*s\n",(int)(su_length-48),su_wire+48);
    } else assert((opened||taken<0)&&!su_deliveries&&!su_legacy&&!su_length);
    assert(!su_model_checks);if(su_entry)rec_entry_close(su_entry);br_operation_abort(&su_operation);
    assert(!es_active&&es_opens==es_closes);puts("PASS original deterministic startup typed rows");return 0;
}
#endif
