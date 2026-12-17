/* Composition of the original rm_load validator and retained owner mappings.
 * Each input is the SAME source's extension declaration and binding projection;
 * no script discovery, independent parser, settings writer or execution here. */
static int rm_load_registry(struct rm_chain *m,const char *config,
        const struct rm_registry_input *sources,size_t count,const struct rm_io *io,
        uint64_t epoch,uint64_t revision) {
    if(!m||!sources||!count||count>RM_INTENTS)return -1;
    struct rm_writer *joined=calloc(1,sizeof(*joined));
    struct rm_binding *bindings=calloc(RM_INTENTS,sizeof(*bindings));
    xz_json_doc *d=malloc(sizeof(*d));size_t used=0;int emitted=0,rc=-1;
    if(!joined||!bindings||!d)goto done;
    rm_lit(joined,"{\"model_intents\":[");
    for(size_t s=0;s<count;s++) {
        const struct rm_registry_input *in=&sources[s];
        const char *declaration=in->declaration;
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
        if(in->source) {
            if(declaration||!in->script||strcmp(in->script,in->source->name)||!ext_settings_current(in->source))goto done;
            declaration=in->source->schema->json;
        }
#endif
        if(!in->script||!pp_text(in->script,65,0)||!in->bindings||!in->count||
           in->count>RM_INTENTS-used||!rm_json(d,declaration))goto done;
        for(size_t p=0;p<s;p++)if(!strcmp(in->script,sources[p].script))goto done;
        int list=xz_json_object_get(d,0,"model_intents");
        if(list<0||d->tokens[list].type!=XZ_JSON_ARRAY)goto done;
        size_t matched=0;
        for(int t=d->tokens[list].first_child;t>=0;t=d->tokens[t].next_sibling) {
            char id[65];if(!ext_text(d,t,"intent",id,sizeof(id),1))goto done;
            size_t b;for(b=0;b<in->count;b++)
                if(in->bindings[b].intent&&!strcmp(in->bindings[b].intent,id))break;
            if(b==in->count||strcmp(in->bindings[b].plan.script,in->script))goto done;
            if(emitted++)rm_lit(joined,",");
            rm_slice(joined,d,t);matched++;
        }
        if(matched!=in->count)goto done;
        for(size_t b=0;b<in->count;b++) {
            if(strcmp(in->bindings[b].plan.script,in->script))goto done;
            bindings[used++]=in->bindings[b];
        }
    }
    rm_lit(joined,"]}");
    if(joined->bad)goto done;
    /* Atomic: rm_load validates all duplicates, mappings, scopes, schemas and
     * connection permissions before assigning the owned chain. */
    rc=rm_load(m,config,joined->text,bindings,used,io,epoch,revision);
done:
    if(joined){memset(joined,0,sizeof(*joined));free(joined);}
    if(bindings){memset(bindings,0,RM_INTENTS*sizeof(*bindings));free(bindings);}
    if(d){memset(d,0,sizeof(*d));free(d);}return rc;
}
