/* HOST ONLY / PROVISIONAL(P-20261113-2205-A). Storage half of the same-call
 * job association. Include after the original rki store. The caller MUST
 * supply the validated same-START job and original locked source guard.
 * No phase registration, job discovery, replay, execution or retirement. */
#ifndef LX06_EXTENSION_JOB_STORE_FIXTURE
#error "extension job store is fixture-only"
#endif
struct rkj_record { struct rkd_intent intent;struct lk_job_info job; };

static int rkj_job_valid(const struct rkd_intent *v,const struct lk_job_info *j) {
    return rki_valid(v)||j->pid<=1||j->pid>INT32_MAX||!j->start_ticks||
        j->rss_kb||j->members||rki_string_valid(j->name,sizeof(j->name),1)||
        strcmp(v->start.name,j->name)||((v->start.flags&LK_ROOT)?j->uid!=0:
            (j->uid<LK_UID_BASE||j->uid>=LK_UID_BASE+LK_MAX_SLOTS))?-1:0;
}
/* Version 2 wraps the ORIGINAL version-1 binary, then the minimal job tuple.
 * It does not duplicate START parsing or persist native layout/counters. */
static int rkj_encode(const struct rkj_record *v,char out[CFG_BYTES+1]) {
    if(!v||!out||rkj_job_valid(&v->intent,&v->job)) {errno=EINVAL;return -1;}
    char *inner=calloc(1,CFG_BYTES+1);if(!inner) return -1;
    unsigned char raw[RKI_BINARY_CAP]={0};int rc=-1;
    if(rki_encode(&v->intent,inner)) goto done;
    size_t size=strlen(inner)/2;
    if(size>sizeof(raw)-34) {errno=E2BIG;goto done;}
    struct rki_cursor c={raw,sizeof(raw),0,0};
    rki_put(&c,0x4c584549U,4);rki_put(&c,2,2);rki_put(&c,0,2);
    rki_put(&c,size+34,4);rki_put(&c,size,2);
    for(size_t i=0;i<size;i++)
        rki_put(&c,(unsigned)((rki_unhex(inner[2*i])<<4)|rki_unhex(inner[2*i+1])),1);
    rki_put(&c,(uint64_t)v->job.pid,4);rki_put(&c,v->job.start_ticks,8);
    rki_put(&c,v->job.uid,4);rki_put(&c,rki_crc(raw,c.at),4);
    if(c.failed||c.at!=size+34) {errno=E2BIG;goto done;}
    static const char hex[]="0123456789abcdef";
    for(size_t i=0;i<c.at;i++) {out[2*i]=hex[raw[i]>>4];out[2*i+1]=hex[raw[i]&15];}
    out[2*c.at]=0;rc=0;
done:
    rki_wipe(raw,sizeof(raw));rki_wipe(inner,CFG_BYTES+1);free(inner);return rc;
}
static int rkj_decode(const char *hex,struct rkj_record *out) {
    if(!hex||!out) {errno=EINVAL;return -1;}
    size_t n=strnlen(hex,CFG_BYTES+1);
    if(n<200||n>CFG_BYTES||(n&1)) {errno=EPROTO;return -1;}
    unsigned char raw[RKI_BINARY_CAP]={0};
    struct rkj_record *v=calloc(1,sizeof(*v));char *inner=calloc(1,CFG_BYTES+1);
    int rc=-1,error=EPROTO;if(!v||!inner) {error=ENOMEM;goto done;}
    for(size_t i=0;i<n/2;i++) {
        int a=rki_unhex(hex[2*i]),b=rki_unhex(hex[2*i+1]);
        if(a<0||b<0) goto done;
        raw[i]=(unsigned char)((a<<4)|b);
    }
    struct rki_cursor tail={raw,n/2,n/2-4,0};
    if(rki_get(&tail,4)!=rki_crc(raw,n/2-4)) {error=EBADMSG;goto done;}
    struct rki_cursor c={raw,n/2-4,0,0};
    if(rki_get(&c,4)!=0x4c584549U||rki_get(&c,2)!=2||rki_get(&c,2)||
       rki_get(&c,4)!=n/2) goto done;
    size_t size=(size_t)rki_get(&c,2);
    if(c.failed||size>RKI_BINARY_CAP-34||size+34!=n/2) goto done;
    static const char digits[]="0123456789abcdef";
    for(size_t i=0;i<size;i++) {inner[2*i]=digits[raw[c.at+i]>>4];inner[2*i+1]=digits[raw[c.at+i]&15];}
    c.at+=size;
    if(rki_decode(inner,&v->intent)) goto done;
    v->job.pid=(int64_t)rki_get(&c,4);v->job.start_ticks=rki_get(&c,8);
    v->job.uid=(uint32_t)rki_get(&c,4);strcpy(v->job.name,v->intent.start.name);
    if(c.failed||c.at!=c.n||rkj_job_valid(&v->intent,&v->job)) goto done;
    *out=*v;rc=0;
done:
    if(v) {rki_wipe(v,sizeof(*v));free(v);}
    if(inner) {rki_wipe(inner,CFG_BYTES+1);free(inner);}
    rki_wipe(raw,sizeof(raw));if(rc) errno=error;return rc;
}
/* Same original flat-record tokenizer, including canonical key/hex policy. */
static int rkj_from_record(const char *record,struct rkj_record *out) {
    xz_json_doc d;
    if(!record||strnlen(record,CFG_BYTES+1)>CFG_BYTES||
       xz_json_parse(&d,record,strlen(record))||d.tokens[0].type!=XZ_JSON_OBJECT||
       !flat_record(record)) {errno=EPROTO;return -1;}
    for(int k=d.tokens[0].first_child;k>=0;) {
        int v=d.tokens[k].next_sibling;char key[33];
        if(decode_string(&d,k,key,sizeof(key))) return -1;
        if(!strcmp(key,RKI_KEY)) {
            char encoded[CFG_BYTES+1];int rc=-1;
            if(!decode_string(&d,v,encoded,sizeof(encoded))&&
               (size_t)(d.tokens[v].end-d.tokens[v].start)==strlen(encoded)&&
               !memcmp(record+d.tokens[v].start,encoded,strlen(encoded)))
                rc=rkj_decode(encoded,out)?-1:1;
            rki_wipe(encoded,sizeof(encoded));return rc;
        }
        k=d.tokens[v].next_sibling;
    }
    return 0;
}
struct rkj_owner {
    struct rki_owner store;
    const char *expected; /* complete same-owner v1 record, not a fresh lookup */
    const struct rkd_intent *intent;
    const struct lk_job_info *same_call_job; /* trusted original capture only */
    int attempted,transaction_result;
};
struct rkj_edit {
    struct rkj_owner *owner;
    char expected[CFG_BYTES+1],encoded[CFG_BYTES+1];
};
static int rkj_guard(void *ctx) {
    struct rkj_edit *edit=ctx;struct rki_owner *s=&edit->owner->store;
    char actual[CFG_BYTES+1];
    int bad=cfg_store_lock_valid(s->dir,s->lock)||s->guard(s->guard_ctx)||
        cfg_store_lock_valid(s->dir,s->lock)||cfg_store_read(s->dir,s->script,actual)!=1||
        strcmp(actual,edit->expected);
    rki_wipe(actual,sizeof(actual));if(bad) errno=ESTALE;return bad?-1:0;
}
static int rkj_merge(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct rkj_edit *edit=ctx;
    if(strcmp(current,edit->expected)) {errno=ESTALE;return -1;}
    xz_json_doc d;if(xz_json_parse(&d,current,strlen(current))) return -1;
    for(int k=d.tokens[0].first_child;k>=0;) {
        int v=d.tokens[k].next_sibling;char key[33];
        if(decode_string(&d,k,key,sizeof(key))) return -1;
        if(!strcmp(key,RKI_KEY)) {
            size_t begin=d.tokens[v].start,end=d.tokens[v].end;
            size_t size=strlen(current),replacement=strlen(edit->encoded);
            if(size-(end-begin)+replacement>CFG_BYTES) {errno=E2BIG;return -1;}
            memcpy(next,current,begin);memcpy(next+begin,edit->encoded,replacement);
            memcpy(next+begin+replacement,current+end,size-end+1);return 0;
        }
        k=d.tokens[v].next_sibling;
    }
    errno=EPROTO;return -1;
}
/* One-way v1 intent -> v2 associated identity. The guard is a trusted seam,
 * not proof that a caller-supplied tuple actually came from START. */
static int rkj_associate(struct rkj_owner *o) {
    if(!o||o->attempted) return 1;
    o->attempted=1;o->transaction_result=-1;
    if(!o->expected||!o->intent||!o->same_call_job||!o->store.guard||
       strnlen(o->expected,CFG_BYTES+1)>CFG_BYTES) return 1;
    struct rkj_edit *edit=calloc(1,sizeof(*edit));
    struct rkj_record *v=calloc(1,sizeof(*v));
    struct rkd_intent *prior=calloc(1,sizeof(*prior));
    char *canonical=calloc(1,CFG_BYTES+1),*observed=calloc(1,CFG_BYTES+1);
    int rc=-1;
    if(!edit||!v||!prior||!canonical||!observed) goto done;
    edit->owner=o;strcpy(edit->expected,o->expected);v->intent=*o->intent;v->job=*o->same_call_job;
    /* Compare canonical encoded fields, never host padding. Unknown/v2/corrupt
     * records fail closed; neither no-op association nor overwrite exists. */
    if(rki_from_record(edit->expected,prior)!=1||rki_encode(prior,observed)||
       rki_encode(&v->intent,canonical)||strcmp(observed,canonical)||
       rkj_encode(v,edit->encoded)||rkj_guard(edit)) goto done;
    rc=cfg_store_guarded_locked(o->store.dir,o->store.lock,o->store.script,rkj_merge,rkj_guard,edit);
done:
    if(edit) {rki_wipe(edit,sizeof(*edit));free(edit);}
    if(v) {rki_wipe(v,sizeof(*v));free(v);}
    if(prior) {rki_wipe(prior,sizeof(*prior));free(prior);}
    if(canonical) {rki_wipe(canonical,CFG_BYTES+1);free(canonical);}
    if(observed) {rki_wipe(observed,CFG_BYTES+1);free(observed);}
    o->transaction_result=rc;return rc==0?0:rc==1?2:1;
}
/* Reopen is observation only. It never converts UNCERTAIN into durable,
 * reattaches a phase, resets a deadline, sends STOP or retires responsibility. */
static int rkj_reopen(struct rki_owner *o,struct rkj_record *out) {
    if(!o||!out||!o->guard||!o->script||!settings_name(o->script)||
       cfg_store_lock_valid(o->dir,o->lock)||o->guard(o->guard_ctx)) return -1;
    char record[CFG_BYTES+1],after[CFG_BYTES+1];struct rkj_record *v=calloc(1,sizeof(*v));
    if(!v) return -1;
    int read=cfg_store_read(o->dir,o->script,record);
    int rc=read<0?-1:rkj_from_record(record,v);
    if(cfg_store_lock_valid(o->dir,o->lock)||o->guard(o->guard_ctx)) rc=-1;
    int final=cfg_store_read(o->dir,o->script,after);
    if(read<0||final!=read||strcmp(record,after)||cfg_store_lock_valid(o->dir,o->lock)) rc=-1;
    if(rc==1) *out=*v;
    rki_wipe(v,sizeof(*v));free(v);rki_wipe(record,sizeof(record));rki_wipe(after,sizeof(after));return rc;
}
