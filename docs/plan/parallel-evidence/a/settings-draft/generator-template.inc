/* Complete template export from an ORIGINAL retained source. Header comments,
 * lifecycle markers, interpreter and executable tail remain exact source
 * bytes. This does not invent a bridge entry, install, or grant runtime caps. */
static int gen_template_bytes(struct gen_source *s,const char **raw,size_t *length) {
    if(!raw||!length||gen_source_current(s))return CFG_INVALID;
    const struct ctl_revision *script=s->source->script;
    if(script->size>CFG_DECL_BYTES)return CFG_CAPACITY;
    /* The existing extension runner invokes /bin/sh. This API exports only
     * its original POSIX shell form and never rewrites an interpreter. */
    if(script->size<10||memcmp(script->bytes,"#!/bin/sh\n",10)||
       !cfg_utf8_valid(script->bytes,script->size)||memchr(script->bytes,0,script->size)||gen_source_current(s))return CFG_INVALID;
    *raw=script->bytes;*length=script->size;return CFG_OK;
}
static int gen_template_verify(struct gen_source *s,int fd,const char *app,
        const struct gen_field *fields,size_t field_count,
        const struct gen_candidate *candidates,size_t candidate_count,struct gen_summary *out) {
    if(!out)return CFG_INVALID;
    const char *original=NULL;size_t size=0;
    int rc=gen_template_bytes(s,&original,&size);if(rc)return rc;
    SETTINGS_STAT before,after;
    if(SETTINGS_FSTAT(fd,&before)||!S_ISREG(before.st_mode)||before.st_size!=(off_t)size)return CFG_INVALID;
    struct gen_summary next;
    /* Preserve the ORIGINAL placeholder/caps/declaration/schema verifier and
     * its complete-FD capacity. Complete body export grants no new permit. */
    rc=gen_source_verify_artifact(s,fd,app,fields,field_count,candidates,candidate_count,&next);
    if(rc)return rc;
    char *raw=malloc(size?size:1);if(!raw)return CFG_CAPACITY;
    size_t used=0;rc=CFG_INVALID;
    while(used<size) {
        ssize_t got=pread(fd,raw+used,size-used,(off_t)used);
        if(got<0&&errno==EINTR)continue;
        if(got<=0||(size_t)got>size-used)goto done;
        used+=(size_t)got;
    }
    if(memcmp(raw,original,size)||SETTINGS_FSTAT(fd,&after)||
       !ext_settings_identity(&before,&after)||gen_source_current(s))goto done;
    *out=next;rc=CFG_OK;
done:memset(raw,0,size);free(raw);return rc;
}
