/* HOST ONLY / PROVISIONAL(P-20261113-2110-A). Include after the original
 * helper/ctl-store and mechanically extracted rkd_intent types. No new DB,
 * production registration, replay, retirement, or execution permission. */
#ifndef LX06_EXTENSION_INTENT_STORE_FIXTURE
#error "extension intent store is fixture-only"
#endif
#define RKI_KEY "lx06_extension_intent_v1"
#define RKI_BINARY_CAP (CFG_BYTES/2)

static void rki_wipe(void *p,size_t n) {
    volatile unsigned char *bytes=p;while(n--) *bytes++=0;
}

static uint32_t rki_crc(const unsigned char *p,size_t n) {
    uint32_t crc=UINT32_MAX;
    for(size_t i=0;i<n;i++) {
        crc^=p[i];
        for(int bit=0;bit<8;bit++) crc=(crc>>1)^(0xedb88320U&-(crc&1U));
    }
    return ~crc;
}
struct rki_cursor { unsigned char *p;size_t n,at;int failed; };
static void rki_put(struct rki_cursor *c,uint64_t value,unsigned width) {
    if(width>c->n-c->at) {c->failed=1;return;}
    for(unsigned i=width;i;i--) c->p[c->at++]=(unsigned char)(value>>(8*(i-1)));
}
static uint64_t rki_get(struct rki_cursor *c,unsigned width) {
    uint64_t value=0;
    if(width>c->n-c->at) {c->failed=1;return 0;}
    for(unsigned i=0;i<width;i++) value=(value<<8)|c->p[c->at++];
    return value;
}
static int rki_string_valid(const char *p,size_t cap,int required) {
    size_t n=strnlen(p,cap);
    if(n==cap||(required&&!n)||!cfg_utf8_valid(p,n)) return -1;
    for(size_t i=n;i<cap;i++) if(p[i]) return -1;
    return 0;
}
static int rki_valid(const struct rkd_intent *v) {
    const struct lk_request *q=&v->start;
    if(v->version!=1||v->deadline_ms<=0||v->keeper.pid<=0||
       v->keeper.pid>INT32_MAX||!v->keeper.start_ticks||v->keeper.uid||
       q->magic!=LK_MAGIC||q->action!=LK_START||q->reserved||
       q->flags&~(LK_AUTO|LK_WIDE_VM|LK_LOG_OFF|LK_ROOT)||!q->argc||q->argc>LK_ARGC||
       rki_string_valid(q->name,sizeof(q->name),1)||!settings_name(q->name)||
       !strcmp(q->name,"-")) return -1;
    for(unsigned i=0;i<LK_ARGC;i++) {
        if(rki_string_valid(q->argv[i],LK_ARG_LEN,i<q->argc)) return -1;
        if(i>=q->argc&&q->argv[i][0]) return -1;
    }
    return 0;
}
static void rki_put_string(struct rki_cursor *c,const char *p) {
    size_t n=strlen(p);rki_put(c,n,2);
    if(n>c->n-c->at) {c->failed=1;return;}
    memcpy(c->p+c->at,p,n);c->at+=n;
}
static void rki_get_string(struct rki_cursor *c,char *p,size_t cap) {
    size_t n=(size_t)rki_get(c,2);
    if(c->failed||n>=cap||n>c->n-c->at) {c->failed=1;return;}
    /* Embedded NUL cannot be smuggled past the later canonical check. */
    if(memchr(c->p+c->at,0,n)) {c->failed=1;return;}
    memcpy(p,c->p+c->at,n);c->at+=n;
}
/* Binary integers are big endian; no host layout, padding, or native endian
 * fields are stored. Hex is canonical lower case and requires no JSON escapes.
 * CRC detects corruption only; access control remains the original store DAC. */
static int rki_encode(const struct rkd_intent *v,char out[CFG_BYTES+1]) {
    if(!v||!out||rki_valid(v)) {errno=EINVAL;return -1;}
    unsigned char raw[RKI_BINARY_CAP]={0};
    struct rki_cursor c={raw,sizeof(raw),0,0};
    rki_put(&c,0x4c584549U,4); /* LXEI */
    rki_put(&c,1,2);rki_put(&c,0,2);rki_put(&c,0,4); /* total patched below */
    rki_put(&c,(uint64_t)v->deadline_ms,8);
    rki_put(&c,(uint64_t)v->keeper.pid,4);rki_put(&c,v->keeper.start_ticks,8);
    rki_put(&c,v->keeper.uid,4);
    const struct lk_request *q=&v->start;
    rki_put(&c,q->magic,4);rki_put(&c,q->action,4);rki_put(&c,q->flags,4);
    rki_put(&c,q->argc,4);rki_put(&c,q->timeout_sec,4);rki_put(&c,q->reserved,4);
    rki_put_string(&c,q->name);
    for(unsigned i=0;i<q->argc;i++) rki_put_string(&c,q->argv[i]);
    if(c.failed||c.at>sizeof(raw)-4) {rki_wipe(raw,sizeof(raw));errno=E2BIG;return -1;}
    size_t size=c.at+4;
    struct rki_cursor header={raw,sizeof(raw),8,0};rki_put(&header,size,4);
    rki_put(&c,rki_crc(raw,c.at),4);
    static const char hex[]="0123456789abcdef";
    for(size_t i=0;i<size;i++) {out[2*i]=hex[raw[i]>>4];out[2*i+1]=hex[raw[i]&15];}
    out[2*size]=0;rki_wipe(raw,sizeof(raw));return 0;
}
static int rki_unhex(char c) {
    return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;
}
static int rki_decode(const char *hex,struct rkd_intent *out) {
    if(!hex||!out) {errno=EINVAL;return -1;}
    size_t n=strnlen(hex,CFG_BYTES+1);
    if(n<132||n>CFG_BYTES||(n&1)) {errno=EPROTO;return -1;}
    unsigned char raw[RKI_BINARY_CAP]={0};struct rkd_intent v={0};
    int rc=-1,error=EPROTO;
    for(size_t i=0;i<n/2;i++) {
        int a=rki_unhex(hex[2*i]),b=rki_unhex(hex[2*i+1]);
        if(a<0||b<0) goto done;
        raw[i]=(unsigned char)((a<<4)|b);
    }
    struct rki_cursor tail={raw,n/2,n/2-4,0};
    if(rki_get(&tail,4)!=rki_crc(raw,n/2-4)) {error=EBADMSG;goto done;}
    struct rki_cursor c={raw,n/2-4,0,0};
    if(rki_get(&c,4)!=0x4c584549U||rki_get(&c,2)!=1||rki_get(&c,2)||
       rki_get(&c,4)!=n/2) goto done;
    uint64_t deadline=rki_get(&c,8);
    if(deadline>INT64_MAX) goto done;
    v.version=1;v.deadline_ms=(int64_t)deadline;
    v.keeper.pid=(int64_t)rki_get(&c,4);v.keeper.start_ticks=rki_get(&c,8);
    v.keeper.uid=(uint32_t)rki_get(&c,4);
    struct lk_request *q=&v.start;
    q->magic=(uint32_t)rki_get(&c,4);q->action=(uint32_t)rki_get(&c,4);
    q->flags=(uint32_t)rki_get(&c,4);q->argc=(uint32_t)rki_get(&c,4);
    q->timeout_sec=(uint32_t)rki_get(&c,4);q->reserved=(uint32_t)rki_get(&c,4);
    if(q->argc>LK_ARGC) goto done;
    rki_get_string(&c,q->name,sizeof(q->name));
    for(unsigned i=0;i<q->argc;i++) rki_get_string(&c,q->argv[i],LK_ARG_LEN);
    if(c.failed||c.at!=c.n||rki_valid(&v)) goto done;
    *out=v;rc=0;
done:
    rki_wipe(&v,sizeof(v));rki_wipe(raw,sizeof(raw));
    if(rc) errno=error;
    return rc;
}
/* All reads use the original tokenizer/strict flat record policy. Absent key
 * is distinct from malformed envelope. No partial object on any failure. */
static int rki_from_record(const char *record,struct rkd_intent *out) {
    xz_json_doc d;
    if(xz_json_parse(&d,record,strlen(record))||d.tokens[0].type!=XZ_JSON_OBJECT||
       !flat_record(record)) {errno=EPROTO;return -1;}
    for(int k=d.tokens[0].first_child;k>=0;) {
        int v=d.tokens[k].next_sibling;char key[33];
        if(decode_string(&d,k,key,sizeof(key))) return -1;
        if(!strcmp(key,RKI_KEY)) {
            char encoded[CFG_BYTES+1];
            /* Require exactly canonical on-disk hex, not escaped aliases. */
            int rc=-1;
            if(!decode_string(&d,v,encoded,sizeof(encoded))&&
               (size_t)(d.tokens[v].end-d.tokens[v].start)==strlen(encoded)&&
               !memcmp(record+d.tokens[v].start,encoded,strlen(encoded)))
                rc=rki_decode(encoded,out)?-1:1;
            rki_wipe(encoded,sizeof(encoded));return rc;
        }
        k=d.tokens[v].next_sibling;
    }
    return 0;
}
struct rki_owner {
    int dir,lock;
    const char *script; /* original checked settings record name, not job name */
    cfg_record_guard guard;
    void *guard_ctx;
    int attempted,transaction_result;
};
struct rki_edit { struct rki_owner *owner;char encoded[CFG_BYTES+1]; };
static int rki_guard(void *ctx) {
    struct rki_edit *edit=ctx;struct rki_owner *o=edit->owner;
    return o->guard(o->guard_ctx)||cfg_store_lock_valid(o->dir,o->lock)?-1:0;
}
static int rki_merge(const char *current,char next[CFG_BYTES+1],void *ctx) {
    struct rki_edit *edit=ctx;struct rkd_intent existing;
    /* Even a byte-identical existing record is pending responsibility. Never
     * use a no-op write to manufacture permission to repeat START. */
    int found=rki_from_record(current,&existing);rki_wipe(&existing,sizeof(existing));
    if(found) {errno=found>0?EBUSY:EPROTO;return -1;}
    size_t n=strlen(current),end=n;
    while(end&&strchr(" \t\r\n",current[end-1])) end--;
    if(!end||current[end-1]!='}') return -1;
    xz_json_doc d;if(xz_json_parse(&d,current,n)) return -1;
    const char *comma=d.tokens[0].first_child>=0?",":"";
    size_t add=strlen(comma)+strlen(RKI_KEY)+strlen(edit->encoded)+5;
    if(n+add>CFG_BYTES) {errno=E2BIG;return -1;}
    memcpy(next,current,end-1);
    int wrote=snprintf(next+end-1,CFG_BYTES+1-(end-1),"%s\"%s\":\"%s\"",
                       comma,RKI_KEY,edit->encoded);
    if(wrote<0||(size_t)wrote!=add) return -1;
    memcpy(next+end-1+add,current+end-1,n-end+2);return 0;
}
/* Exact rkd_writer signature. A caller must ALREADY hold the original lock
 * and supply its dependency guard. No directory creation or second lock.
 * 0=durable; 1=refused before rename; 2=renamed, durability/receipt uncertain. */
static int rki_writer(const void *snapshot,size_t bytes,void *ctx) {
    struct rki_owner *o=ctx;
    if(!o||!snapshot||bytes!=sizeof(struct rkd_intent)||!o->guard||o->attempted)
        return 1;
    o->attempted=1;o->transaction_result=-1;
    struct rki_edit *edit=calloc(1,sizeof(*edit));if(!edit) return 1;
    edit->owner=o;
    int rc=-1;
    if(!rki_encode(snapshot,edit->encoded)&&!o->guard(o->guard_ctx))
        rc=cfg_store_guarded_locked(o->dir,o->lock,o->script,rki_merge,rki_guard,edit);
    rki_wipe(edit,sizeof(*edit));free(edit);o->transaction_result=rc;
    return rc==0?0:rc==1?2:1;
}
/* Reopen and decode under the ORIGINAL lock. Presence only: never resolves a
 * prior UNCERTAIN into START permission, and never exposes a replay API. */
static int rki_reopen(struct rki_owner *o,struct rkd_intent *out) {
    if(!o||!out||!o->guard||!o->script||!settings_name(o->script)||
       cfg_store_lock_valid(o->dir,o->lock)||o->guard(o->guard_ctx)) return -1;
    char record[CFG_BYTES+1],after[CFG_BYTES+1];struct rkd_intent v;
    int read=cfg_store_read(o->dir,o->script,record);
    int rc=read<0?-1:rki_from_record(record,&v);
    if(cfg_store_lock_valid(o->dir,o->lock)||o->guard(o->guard_ctx)) rc=-1;
    int final=cfg_store_read(o->dir,o->script,after);
    if(read<0||final!=read||strcmp(record,after)||cfg_store_lock_valid(o->dir,o->lock)) rc=-1;
    if(rc==1) *out=v;
    rki_wipe(&v,sizeof(v));rki_wipe(record,sizeof(record));rki_wipe(after,sizeof(after));return rc;
}
