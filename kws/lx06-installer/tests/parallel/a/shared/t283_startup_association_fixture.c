/* Real declaration -> source/record -> deterministic match -> PP -> OPEN.
 * Synthetic ASR only; there is deliberately no model connection or rm_io. */
static struct rec_entry *su_entry;
static struct rm_effective_spec su_spec;
static int su_deliveries,su_legacy,su_model_checks,su_skip_binding;
static br_operation su_operation;
static br_json su_json;
static unsigned char su_wire[8240];static size_t su_length;
static int su_no_model(void *ctx,int scope,const struct rec_channel *channel){
    (void)ctx;(void)scope;(void)channel;su_model_checks++;return 0;
}
static int su_current(void *ctx,const struct wt1_dispatch *d,int branch){
    (void)ctx;return branch!=su_entry->branch||d->owner!=3||d->epoch!=4||strcmp(d->script,"demo.sh")||
        rec_entry_current(su_entry,"demo.sh",3,4);
}
static int su_sink(void *ctx,const struct wt1_dispatch *d,const struct pp_values *v){
    (void)ctx;assert(!es_active&&d->consumed&&su_entry->status==REC_DETERMINISTIC);
    int rc=pp_scalar_open_prepare(&su_operation,7,100,d,v,"01939000-0000-7000-8000-000000000001",0,
        &su_json,su_wire,sizeof(su_wire),&su_length);
    if(!rc)su_deliveries++;return rc;
}
static int su_fallback(void *ctx,const struct wt1_dispatch *d){
    (void)ctx;assert(d->consumed);su_legacy++;return 0;
}
static int su_play(void *ctx,const char *prompt,uint64_t *at){
    assert(!es_active&&prompt&&*prompt);*at=20;
    if(ctx)rec_entry_cancel(su_entry,20);return 0;
}
static int su_capture(void *scope,void *ctx){
    const char *source=ctx;int fd=open(APPPERSIST,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    struct lx06_listen_asr asr={NULL,es_asr_open,es_asr_close,es_asr_feed,es_asr_poll,es_readers,es_speech};
    su_entry=rec_entry_capture(scope,fd,APPPERSIST,NULL,"demo.sh",source,"wake",3,4,es_review,NULL,
        es_current,NULL,NULL,su_no_model,NULL,"fixture_rec",0);close(fd);
    if(!su_entry)return -1;
    if(!su_skip_binding&&rec_entry_bind_startup(su_entry,&su_spec,su_current,ts_validate,su_sink,NULL))return -1;
    return rec_entry_start(su_entry,&asr,0);
}
struct su_edit {const struct cfg *defaults;const char *policy;};
static int su_edit_record(const char *current,char next[CFG_BYTES+1],void *ctx){
    struct su_edit *edit=ctx;
    return rec_record_merge_entry(edit->defaults,current,"fixture_rec",edit->policy,NULL,su_no_model,NULL,next);
}
static int su_edit_guard(void *ctx){(void)ctx;return 0;}
static int su_save_policy(const char *policy){
    int fd=open(APPPERSIST "/demo.sh",O_RDONLY|O_NOFOLLOW|O_CLOEXEC);if(fd<0)return -1;
    struct cfg *defaults=calloc(1,sizeof(*defaults));assert(defaults);
    int valid=ext_read(fd,&schema)==1&&!decl_read_fd(fd,defaults);close(fd);
    if(!valid){free(defaults);return -1;}
    int dir=cfg_store_open(0);assert(dir>=0);
    int lock=openat(dir,".lock",O_WRONLY|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);assert(lock>=0);
    struct su_edit edit={defaults,policy};
    int rc=cfg_store_guarded_locked(dir,lock,"demo.sh",su_edit_record,su_edit_guard,&edit);
    close(lock);close(dir);free(defaults);return rc;
}
#ifdef SU_RUNNER
int main(int argc,char **argv){
    static br_discovery discovery;uh_first_init();
    if(argc==4&&!strcmp(argv[1],"save-policy")) {
        int rc=su_save_policy(argv[2]);fprintf(stderr,"startup save rc=%d\n",rc);
        assert((rc==0)==(atoi(argv[3])==1));puts("PASS original guarded startup policy save");return 0;
    }
    assert(argc==6);
    const char *caps=argv[1],*text=argv[2],*source=argv[3],*fault=argv[4];int expect=atoi(argv[5]);
    su_skip_binding=!strcmp(fault,"no-binding");
    assert(rm_json(&ts_caps_doc,caps)&&br_caps_validate(&ac_snapshot,caps,strlen(caps))==BR_CAPS_OK);
    assert(br_discovery_begin(&discovery,7,100)==1&&br_discovery_authenticated(&discovery,7,100)==1);
    assert(br_caps_accept(&discovery.caps,7,32,caps,strlen(caps))==BR_CAPS_OK);
    discovery.phase=BR_DISC_READY;br_operation_init(&su_operation,&discovery);
    su_spec=(struct rm_effective_spec){.script=APPPERSIST "/demo.sh",.policy_field="fixture_rec",
        .scopes=1U<<(!strcmp(source,"official")?DECL_OFFICIAL:DECL_LOCAL),.validate=ts_plan,.caps_snapshot=&ac_snapshot};
    int opened=-1,polled=-1,taken=-1;struct lx06_listen_outcome out={0};
    int outer=ctl_writer_run(su_capture,(void *)source,NULL,NULL,&opened);if(outer)opened=outer;
    if(!opened){es_text=text;polled=rec_entry_poll(su_entry,10,&out);
        if(!strcmp(fault,"spent")) {
            assert(out.prompt[0]&&rec_entry_prompt_done(su_entry,1,11,3,4)==0);
            es_text="fixed";polled=rec_entry_poll(su_entry,12,&out);
            assert(rec_entry_startup_reply_begin(su_entry,su_play,NULL,13)<0);
        }
        if(!strncmp(fault,"reply:",6)||!strcmp(fault,"reply-cancel")) {
            assert(su_entry->model.preparation.state==PP_NEEDS_REPLY);
            int reply=rec_entry_startup_reply_begin(su_entry,su_play,!strcmp(fault,"reply-cancel")?(void *)1:NULL,11);
            if(!strcmp(fault,"reply-cancel"))assert(reply<0);
            else {
                assert(!reply);es_text=fault+6;int replied=rec_entry_startup_reply_poll(su_entry,21);
                assert(expect==1?replied==1:replied<0);
                assert(rec_entry_startup_reply_begin(su_entry,su_play,NULL,22)<0);
            }
        }
        if(!strcmp(fault,"cancel"))rec_entry_cancel(su_entry,11);
        if(!strcmp(fault,"record")){int fd=open(GE_WORK "/settings/demo.sh.json",O_WRONLY|O_APPEND);assert(fd>=0);assert(write(fd," ",1)==1);close(fd);}
        if(!strcmp(fault,"source")){int fd=open(APPPERSIST "/demo.sh",O_WRONLY|O_APPEND);assert(fd>=0);assert(write(fd,"\n",1)==1);close(fd);}
        taken=rec_entry_take(su_entry,!strcmp(fault,"owner")?8:3,!strcmp(fault,"epoch")?9:4,su_fallback,NULL);
    }
    fprintf(stderr,"startup opened=%d poll=%d status=%d branch=%d take=%d models=%d OPEN=%d legacy=%d pp=%d\n",
        opened,polled,su_entry?su_entry->status:-1,out.branch,taken,su_model_checks,su_deliveries,su_legacy,
        su_entry?su_entry->model.preparation.state:-1);
    if(expect==1){assert(!opened&&polled==1&&out.status==LX06_LISTEN_HIT&&!taken&&su_deliveries==1&&!su_legacy&&su_length>48);
        assert(rec_entry_take(su_entry,3,4,su_fallback,NULL)<0&&su_deliveries==1);printf("OPEN_JSON=%.*s\n",(int)(su_length-48),su_wire+48);}
    else if(expect==2){assert(!opened&&!taken&&su_legacy==1&&!su_deliveries&&!su_length);}
    else {assert((opened||taken<0)&&!su_deliveries&&!su_legacy&&!su_length);}
    assert(!su_model_checks);if(su_entry)rec_entry_close(su_entry);br_operation_abort(&su_operation);
    assert(!es_active&&es_opens==es_closes);puts("PASS original deterministic startup association");return 0;
}
#endif
