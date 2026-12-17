/* Synthetic model replies only. Retained generated source, typed preparation,
 * caps validation and OPEN encoding remain the original native consumers. */
static struct rec_entry *gss_entry;
static struct rm_chain *gss_chain;
static const char *gss_fields;
static int gss_calls,gss_deliveries;
static br_operation gss_operation;
static br_json gss_json;
static unsigned char gss_wire[8240];
static size_t gss_length;
static int gss_available(void *ctx,const struct rm_connection *c){(void)ctx;return c->type==RM_LOCAL;}
static int gss_invoke(void *ctx,const struct rm_connection *c,const char *request,const char *prompt,
        unsigned timeout,uint64_t deadline,char out[RM_BYTES+1],size_t *length){
    (void)ctx;(void)c;assert(!es_active&&timeout&&deadline>100&&prompt&&*prompt);gss_calls++;
    xz_json_doc d;char id[96];assert(rm_json(&d,request)&&ext_text(&d,0,"request_id",id,sizeof(id),1));
    assert(!strstr(request,"mapping")&&!strstr(request,"SYNTHETIC-SAVED-PRIVATE"));
    int n=snprintf(out,RM_BYTES+1,"{\"version\":1,\"request_id\":\"%s\",\"scores\":[{\"intent\":\"demo.perform\",\"score\":0.99}],\"intent\":\"demo.perform\",\"confidence\":0.99,\"fields\":%s}",id,gss_fields);
    assert(n>0&&n<=RM_BYTES);*length=(size_t)n;return 0;
}
static int gss_current(void *ctx,const struct wt1_dispatch *d,int branch){
    (void)ctx;return branch!=0||d->owner!=3||d->epoch!=4||strcmp(d->script,"demo.sh")||rec_entry_current(gss_entry,"demo.sh",3,4);
}
static int gss_sink(void *ctx,const struct wt1_dispatch *d,const struct pp_values *v){
    (void)ctx;assert(!es_active&&d->consumed&&!strcmp(d->source,"local"));
    int rc=pp_scalar_open_prepare(&gss_operation,7,100,d,v,"01939000-0000-7000-8000-000000000001",0,
        &gss_json,gss_wire,sizeof(gss_wire),&gss_length);
    if(!rc)gss_deliveries++;return rc;
}
static int gss_capture(void *scope,void *ctx){
    (void)ctx;int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    gss_entry=rec_entry_open_script(scope,fd,APPPERSIST,"demo.sh","local","wake",3,4,es_review,NULL,
        es_current,NULL,rm_effective_prompt,rm_ready,gss_chain,"fixture_rec",&asr,0);close(fd);
    return !gss_entry?-1:rec_entry_bind_model(gss_entry,gss_current,ts_validate,gss_sink,NULL);
}
static int gss_legacy(void *ctx,const struct wt1_dispatch *d){(void)ctx;(void)d;assert(!"unexpected deterministic fallback");return -1;}
#ifdef GSS_SAVE_RUNNER
int main(int argc,char **argv){return a07_original_settings_cli(argc,argv);}
#endif
#ifdef GSS_RUNNER
int main(int argc,char **argv){
    static br_discovery gss_discovery;
    assert(argc==5);const char *caps=argv[1];gss_fields=argv[2];int refuse=atoi(argv[3]);uh_first_init();
    assert(rm_json(&ts_caps_doc,caps));
    assert(br_caps_validate(&ac_snapshot,caps,strlen(caps))==BR_CAPS_OK);
    assert(br_discovery_begin(&gss_discovery,7,100)==1&&br_discovery_authenticated(&gss_discovery,7,100)==1);
    assert(br_caps_accept(&gss_discovery.caps,7,32,caps,strlen(caps))==BR_CAPS_OK);
    gss_discovery.phase=BR_DISC_READY;br_operation_init(&gss_operation,&gss_discovery);
    gss_chain=calloc(1,sizeof(*gss_chain));assert(gss_chain);
    struct rm_io io={ac_now,ac_io_current,gss_available,gss_invoke,ac_cancel_io,NULL,NULL,NULL};
    struct rm_effective_spec spec={.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",.scopes=1U<<DECL_LOCAL,
        .validate=ts_plan,.caps_snapshot=&ac_snapshot};
    int loaded=rm_effective_load(gss_chain,&spec,1,&io,4,9),opened=-1,polled=-1,taken=-1;
    if(!loaded){gss_chain->text_id=1;int outer=ctl_writer_run(gss_capture,NULL,NULL,NULL,&opened);if(outer)opened=outer;}
    if(!loaded&&!opened){es_text=argv[4];struct lx06_listen_outcome outcome;polled=rec_entry_poll(gss_entry,10,&outcome);
        if(polled==1&&gss_entry->status==REC_MODEL_RESULT)taken=rec_entry_take(gss_entry,3,4,gss_legacy,NULL);}
    fprintf(stderr,"original scalar loaded=%d opened=%d polled=%d taken=%d calls=%d deliveries=%d\n",loaded,opened,polled,taken,gss_calls,gss_deliveries);
    if(refuse){assert((loaded||opened||polled<0||taken<0)&&!gss_deliveries&&!gss_length);puts("PASS original generated scalar refusal; zero OPEN");}
    else {
        assert(!loaded&&!opened&&polled==1&&!taken&&gss_calls==1&&gss_deliveries==1&&gss_length>48&&!memcmp(gss_wire,"DCG1",4));
        assert(br_json_parse(&gss_json,gss_wire+48,gss_length-48)==1);
        assert(br_json_is(&gss_json,br_json_field(&gss_json,1,"action"),"demo.perform"));
        assert(br_json_is(&gss_json,br_json_field(&gss_json,1,"script_id"),"demo.sh"));
        assert(rec_entry_take(gss_entry,3,4,gss_legacy,NULL)<0&&gss_deliveries==1);
        printf("OPEN_JSON=%.*s\n",(int)(gss_length-48),gss_wire+48);
        puts("PASS exact generated scalar script -> local entry -> typed PP -> original OPEN once");
    }
    if(gss_entry)rec_entry_close(gss_entry);rm_cancel(gss_chain);free(gss_chain);br_operation_abort(&gss_operation);
    assert(!es_active&&es_opens==es_closes);return 0;
}
#endif
