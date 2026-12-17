#include "roster-selection.h"
#ifdef LX06_ROSTER_MATCHER_COMPOSITION
static int rs_patterns_valid(struct rs_source*);
#endif
static void rs_close(struct rs_source*s) {ext_settings_close(&s->saved);memset(s,0,sizeof(*s));s->saved.dir=-1;}
static int rs_bind(struct rs_source*s,const char*binding,const char*slot) {
    if(!binding||!slot||strlen(binding)>32||strlen(slot)>16){rs_close(s);return -1;}
    struct ext_schema*e=s->saved.schema;const xz_json_doc*d=&e->doc;char source[80],id[33];
    int b=ext_registry_find(e,"default_bindings",binding),slots=xz_json_object_get(d,0,"list_slots"),v=xz_json_object_get(d,slots,slot);
    if(b<0||!ext_text(d,b,"source",source,sizeof(source),1))goto fail;
    s->repeat=-1;
    if(!strncmp(source,"repeat_inputs.",14)) {
        if(v<0) {
            char mode[16];int selection=xz_json_object_get(d,b,"selection");
            if(!*slot||!ext_text(d,selection,"mode",mode,sizeof(mode),0)||(*mode&&strcmp(mode,"single")))goto fail;
        } else if(!ext_text(d,v,"binding",id,sizeof(id),1)||strcmp(id,binding))goto fail;
        s->repeat=ext_registry_find(e,"repeat_inputs",source+14);if(s->repeat<0)goto fail;
    } else if(strncmp(source,"settings.",9)||*slot)goto fail;
    strcpy(s->binding,binding);strcpy(s->slot,slot);s->binding_token=b;s->slot_token=v;
#ifdef LX06_ROSTER_MATCHER_COMPOSITION
    if(rs_patterns_valid(s))goto fail;
#endif
    return 0;
fail:rs_close(s);return -1;
}
static int rs_open(struct rs_source*s,const char*script,const char*binding,const char*slot) {
    memset(s,0,sizeof(*s));s->saved.dir=-1;
    if(ext_settings_open(&s->saved,script))return -1;
    return rs_bind(s,binding,slot);
}
/* Same retained original settings view; only original binding resolution is
 * repeated. No caller JSON, script reparse, roster copy in CTL or new store. */
static int rs_open_view(struct rs_source*s,const struct ext_settings_view*view,const char*binding,const char*slot) {
    if(!s||!view||!view->schema)return -1;
    struct rs_source source={0};source.saved=*view;
    if(rs_retain(s,&source))return -1;
    return rs_bind(s,binding,slot);
}
/* Retain the same captured record, not a new settings read. Both snapshots
 * still use the original identity/current checks; the caller owns the copy. */
static int rs_retain(struct rs_source*out,const struct rs_source*source) {
    if(!out||!source||out==source||!source->saved.schema)return -1;
    struct rs_source next=*source;next.saved.schema=NULL;next.saved.dir=next.saved.owner_lock=-1;
    next.saved.schema=malloc(sizeof(*next.saved.schema));
    if(!next.saved.schema)return -1;
    *next.saved.schema=*source->saved.schema;
    next.saved.schema->doc.source=next.saved.schema->json;
    next.saved.schema->options_doc.source=next.saved.schema->options_json;
    if(source->saved.dir>=0&&(next.saved.dir=fcntl(source->saved.dir,F_DUPFD_CLOEXEC,0))<0) {
        rs_close(&next);return -1;
    }
    if(source->saved.owner_lock>=0&&(next.saved.owner_lock=fcntl(source->saved.owner_lock,F_DUPFD_CLOEXEC,0))<0) {
        rs_close(&next);return -1;
    }
    if(!ext_settings_current(&next.saved)){rs_close(&next);return -1;}
    *out=next;return 0;
}
static size_t rs_chars(const char*s) {size_t n=0;for(;*s;s++)if(((unsigned char)*s&192)!=128)n++;return n;}
/* Separators are literals: trim whitespace, never strip comma punctuation. */
static int rs_separator(const xz_json_doc*d,int token,char out[65]) {
    return ext_separator(d,token,out);
}
static int rs_cell_value(const struct ext_schema*row,int f,const char*value,struct rs_cell*out) {
    if(strlen(value)>256||!ext_value(row,f,value))return 0;
    strcpy(out->value,value);out->type=RS_STRING;
    if(!strcmp(row->fields[f].type,"checkbox"))out->type=RS_BOOL;
    if(!strcmp(row->fields[f].type,"number")) {
        /* Local int conversion is exact and bounded; fractional controls stay
         * strings and must not masquerade as integer caps values. */
        char*end;errno=0;long long v=strtoll(value,&end,10);
        if(!*value||*end||errno||v< -9007199254740991LL||v>9007199254740991LL)return 0;
        out->type=RS_INT;snprintf(out->value,sizeof(out->value),"%lld",v);
    }return 1;
}
static int rs_select_impl(struct rs_source*s,const char*spoken,const char*const*items,size_t item_count,struct rs_values*out) {
    if(!s||!out||!ext_settings_current(&s->saved))return RS_STALE;
    struct ext_schema*e=s->saved.schema;const xz_json_doc*d=&e->doc;
    if(s->repeat<0) {
        if(items)return RS_INVALID;
        struct rs_values value={0};char source[80],raw[2049];
        if(!ext_conditions(e,d,xz_json_object_get(d,s->binding_token,"enabled_conditions"),NULL,-1))return RS_ASK;
        if(!ext_text(d,s->binding_token,"source",source,sizeof(source),1))return RS_INVALID;
        int f=ext_field_index(e,source+9);if(!ext_effective_value(e,f,raw)||!*raw)return RS_ASK;
        int map=xz_json_object_get(d,s->binding_token,"map");struct rs_object*o=&value.rows[0];
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            if(o->count>=RS_FIELDS)return RS_LIMIT;
            struct rs_cell*c=&o->fields[o->count++];
            int target=xz_json_object_get(d,q,"target");
            if(!ext_text(d,target,"name",c->key,sizeof(c->key),1)||
               !ext_text(d,target,"kind",c->kind,sizeof(c->kind),1)||!rs_cell_value(e,f,raw,c))return RS_INVALID;
        }value.count=1;
        if(!ext_settings_current(&s->saved))return RS_STALE;
        *out=value;return RS_READY;
    }
    struct rs_values result={0};struct ext_schema*r=calloc(1,sizeof(*r));int rc=RS_INVALID;
    char id[33],raw[2049],wrapped[2060],display[33],type[33];xz_json_doc rows;
    if(!r||!ext_row_schema(e,s->repeat,r)||!ext_text(d,s->repeat,"id",id,sizeof(id),1)||
       !ext_effective_value(e,ext_field_index(e,id),raw)||!ext_rows_value(e,ext_field_index(e,id),raw))goto done;
    int a=ext_rows_parse(raw,wrapped,&rows);if(a<0)goto done;
    ext_text(d,s->repeat,"display_field",display,sizeof(display),1);ext_text(d,s->repeat,"row_type",type,sizeof(type),1);
    int aliases=xz_json_object_get(d,s->repeat,"alias_fields"),refs=xz_json_object_get(d,s->binding_token,"enabled_conditions");
    int row_tokens[RS_ROWS],count=0;
    for(int t=rows.tokens[a].first_child;t>=0;t=rows.tokens[t].next_sibling) {
        int fs=xz_json_object_get(&rows,t,"fields");
        if(ext_conditions(e,d,refs,&rows,fs))row_tokens[count++]=t;
    }
    int selection=xz_json_object_get(d,s->binding_token,"selection"),min=1,max=1;
    if(selection>=0){(void)xz_json_get_int(d,selection,"minSelected",&min);(void)xz_json_get_int(d,selection,"maxSelected",&max);}
    char separators[16][65];int ns=0,sep=xz_json_object_get(d,s->slot_token,"separators");
    for(int t=sep<0?-1:d->tokens[sep].first_child;t>=0;t=d->tokens[t].next_sibling)if(ns>=16||!rs_separator(d,t,separators[ns++]))goto done;
    char names[RS_ROWS][RS_FIELDS+1][513];int nn[RS_ROWS];
    for(int i=0;i<count;i++) {
        int fs=xz_json_object_get(&rows,row_tokens[i],"fields");char value[2049];nn[i]=0;
        if(!ext_text(&rows,fs,display,value,sizeof(value),1)||!lx06_phrase_normalize(value,names[i][nn[i]++],513))goto done;
        for(int q=aliases<0?-1:d->tokens[aliases].first_child;q>=0;q=d->tokens[q].next_sibling) {
            char field[33];if(nn[i]>RS_FIELDS||decode_string(d,q,field,sizeof(field))||!ext_text(&rows,fs,field,value,sizeof(value),0))goto done;
            if(*value&&!lx06_phrase_normalize(value,names[i][nn[i]++],513))goto done;
        }
        for(int j=0;j<nn[i];j++)for(int k=0;k<ns;k++)if(strstr(names[i][j],separators[k]))goto done;
        for(int j=0;j<nn[i];j++)for(int k=0;k<i;k++)for(int z=0;z<nn[k];z++)if(!strcmp(names[i][j],names[k][z])){rc=RS_AMBIGUOUS;goto done;}
    }
    int chosen[RS_ROWS],nc=0;char norm[513];
    if(items) {
        if(!item_count||item_count>RS_ROWS||s->slot_token<0){rc=RS_LIMIT;goto done;}
        int item_max=64,lo=1,hi=64;
        (void)xz_json_get_int(d,s->slot_token,"itemMaxChars",&item_max);
        (void)xz_json_get_int(d,s->slot_token,"minChars",&lo);
        (void)xz_json_get_int(d,s->slot_token,"maxChars",&hi);
        /* The owner passes the ACTUAL contiguous utterance span. List bounds
         * describe this normalized capture, never a sum/join of names. */
        if(!spoken||strnlen(spoken,513)>512||!lx06_phrase_normalize(spoken,norm,sizeof(norm))||
           rs_chars(norm)<(size_t)lo||rs_chars(norm)>(size_t)hi){rc=RS_LIMIT;goto done;}
        int unknown=0,duplicate=0;const char *cursor=spoken;
        for(size_t n=0;n<item_count;n++) {
            char piece[513];
            if(!items[n]||strnlen(items[n],257)>256||!lx06_phrase_normalize(items[n],piece,sizeof(piece))||
               rs_chars(piece)>(size_t)item_max){rc=RS_LIMIT;goto done;}
            const char *found_text=strstr(cursor,items[n]);
            if(!found_text||(!n&&found_text!=spoken))goto done;
            cursor=found_text+strlen(items[n]);
            /* Same full-name/alias table and exact comparison as text selection.
             * Do not split an item, or concatenate items before comparison. */
            int found=-1;
            for(int i=0;i<count;i++)for(int j=0;j<nn[i];j++)if(!strcmp(piece,names[i][j])) {
                if(found>=0&&found!=i){rc=RS_AMBIGUOUS;goto done;}found=i;
            }
            if(found<0) {
                size_t used=strlen(result.unknown);
                if((used&&!ext_buf(result.unknown,sizeof(result.unknown),&used,"、",3))||
                   !ext_buf(result.unknown,sizeof(result.unknown),&used,piece,strlen(piece)))goto done;
                unknown=1;
            } else {
                for(int k=0;k<nc;k++)if(chosen[k]==found)duplicate=1;
                chosen[nc++]=found;
            }
        }
        if(*cursor)goto done;
        if(unknown){memset(out,0,sizeof(*out));strcpy(out->unknown,result.unknown);rc=RS_UNKNOWN;goto done;}
        if(duplicate){rc=RS_DUPLICATE;goto done;}
    } else if(!spoken||!*spoken) {
        if(count!=1){
            size_t used=0;for(int i=0;i<count;i++) {
                if((i&&!ext_buf(result.choices,sizeof(result.choices),&used,"、",3))||!ext_buf(result.choices,sizeof(result.choices),&used,names[i][0],strlen(names[i][0]))){rc=RS_LIMIT;goto done;}
            }*out=result;rc=RS_ASK;goto done;
        }chosen[nc++]=0;
    } else {
        /* Preserve a terminal declared separator until splitting. Otherwise
         * phrase punctuation trimming would turn an empty last item into a
         * successful partial selection. Each nonempty item is normalized by
         * the same original name comparison below. */
        char protected[515];if(strlen(spoken)>512){rc=RS_LIMIT;goto done;}
        snprintf(protected,sizeof(protected),"%sx",spoken);
        if(!lx06_phrase_normalize(protected,norm,sizeof(norm)))goto done;
        norm[strlen(norm)-1]=0;
        int lo=1,hi=64,item=64;(void)xz_json_get_int(d,s->slot_token,"minChars",&lo);
        (void)xz_json_get_int(d,s->slot_token,"maxChars",&hi);(void)xz_json_get_int(d,s->slot_token,"itemMaxChars",&item);
        if(rs_chars(norm)<(size_t)lo||rs_chars(norm)>(size_t)hi){rc=RS_LIMIT;goto done;}
        char*start=norm,*p=norm;int unknown=0,duplicate=0;
        for(;;) {
            size_t longest=0;for(int k=0;k<ns;k++){size_t n=strlen(separators[k]);if(n>longest&&!strncmp(p,separators[k],n))longest=n;}
            if(!*p||longest) {
                char piece[513],rawpiece[513];size_t n=(size_t)(p-start);if(!n||n>=sizeof(piece))goto done;
                memcpy(rawpiece,start,n);rawpiece[n]=0;
                if(!lx06_phrase_normalize(rawpiece,piece,sizeof(piece)))goto done;
                n=strlen(piece);if(rs_chars(piece)>(size_t)item){rc=RS_LIMIT;goto done;}
                int found=-1;
                for(int i=0;i<count;i++)for(int j=0;j<nn[i];j++)if(!strcmp(piece,names[i][j])){if(found>=0&&found!=i){rc=RS_AMBIGUOUS;goto done;}found=i;}
                if(found<0) {
                    size_t used=strlen(result.unknown);if(used&&!ext_buf(result.unknown,sizeof(result.unknown),&used,"、",3))goto done;
                    if(!ext_buf(result.unknown,sizeof(result.unknown),&used,piece,n))goto done;
                    unknown=1;
                } else {
                    for(int k=0;k<nc;k++)if(chosen[k]==found)duplicate=1;
                    if(nc>=RS_ROWS){rc=RS_LIMIT;goto done;}chosen[nc++]=found;
                }
                if(!*p)break;
                p+=longest;start=p;
            } else p++;
        }
        if(unknown){memset(out,0,sizeof(*out));strcpy(out->unknown,result.unknown);rc=RS_UNKNOWN;goto done;}
        if(duplicate){rc=RS_DUPLICATE;goto done;}
    }
    if(nc<min||nc>max){rc=RS_LIMIT;goto done;}
    int map=xz_json_object_get(d,s->binding_token,"map");
    for(int i=0;i<nc;i++) {
        struct rs_object*o=&result.rows[i];int t=row_tokens[chosen[i]],fs=xz_json_object_get(&rows,t,"fields");
        ext_text(&rows,t,"id",o->id,sizeof(o->id),1);
        for(int q=d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
            char field[33],value[2049],item[33],name[81];int target=xz_json_object_get(d,q,"target");
            if(o->count>=RS_FIELDS||!ext_text(d,q,"field",field,sizeof(field),1)||!ext_text(&rows,fs,field,value,sizeof(value),0))goto done;
            int f=ext_field_index(r,field);
            if(xz_json_object_get(&rows,fs,field)<0&&!ext_effective_value(r,f,value))continue;
            ext_text(d,target,"name",name,sizeof(name),1);ext_text(d,target,"item_field",item,sizeof(item),0);
            struct rs_cell*c=&o->fields[o->count++];strcpy(c->key,*item?item:name);
            if(!ext_text(d,target,"kind",c->kind,sizeof(c->kind),1))goto done;
            if(*item){result.array=1;strcpy(result.target,name);}
            if(!rs_cell_value(r,f,value,c))goto done;
        }
    }
    result.count=(size_t)nc;char check[RS_BYTES+1];if(!rs_json(&result,check)){rc=RS_LIMIT;goto done;}
    if(!ext_settings_current(&s->saved)){rc=RS_STALE;goto done;}
    *out=result;rc=RS_READY;
done:free(r);return rc;
}
static int rs_select(struct rs_source*s,const char*spoken,struct rs_values*out) {
    return rs_select_impl(s,spoken,NULL,0,out);
}
static int rs_select_items(struct rs_source*s,const char*span,const char*const*items,size_t count,struct rs_values*out) {
    if(!items)return RS_INVALID;
    return rs_select_impl(s,span,items,count,out);
}
static int rs_json(const struct rs_values*v,char out[RS_BYTES+1]) {
    size_t used=0;if(!ext_buf(out,RS_BYTES+1,&used,"[",1))return 0;
    for(size_t i=0;i<v->count;i++) {
        if((i&&!ext_buf(out,RS_BYTES+1,&used,",",1))||!ext_buf(out,RS_BYTES+1,&used,"{",1))return 0;
        for(size_t j=0;j<v->rows[i].count;j++) {
            const struct rs_cell*c=&v->rows[i].fields[j];
            if((j&&!ext_buf(out,RS_BYTES+1,&used,",",1))||!ext_quote(out,RS_BYTES+1,&used,c->key)||!ext_buf(out,RS_BYTES+1,&used,":",1))return 0;
            if(c->type==RS_STRING){if(!ext_quote(out,RS_BYTES+1,&used,c->value))return 0;}
            else if(!ext_buf(out,RS_BYTES+1,&used,c->value,strlen(c->value)))return 0;
        }if(!ext_buf(out,RS_BYTES+1,&used,"}",1))return 0;
    }return ext_buf(out,RS_BYTES+1,&used,"]",1);
}
#ifdef LX06_ROSTER_MATCHER_COMPOSITION
static int rs_patterns_valid(struct rs_source*s) {
    const xz_json_doc*d=&s->saved.schema->doc;int selection=xz_json_object_get(d,s->binding_token,"selection");
    struct expr_program*p=calloc(1,sizeof(*p));if(!p)return -1;int rc=-1;
    const char*keys[]={"answer_patterns","all_patterns"};
    for(int kind=0;kind<2;kind++) {
        int a=xz_json_object_get(d,selection,keys[kind]);
        for(int q=a<0?-1:d->tokens[a].first_child;q>=0;q=d->tokens[q].next_sibling) {
            char pattern[2049];if(!ext_text(d,q,"pattern",pattern,sizeof(pattern),1)||lx06_expr_compile(pattern,strlen(pattern),p))goto done;
            if(kind?p->slots!=0:p->slots!=1||!p->lists[0]||strcmp(p->names[0],s->slot))goto done;
        }
    }rc=0;
done:free(p);return rc;
}
/* Included in the original matcher TU. Reuse its compiler, normalized raw
 * spans, branch evaluator and recursive walker; no second text matcher. */
static int rs_pattern_program(struct rs_source*s,const struct expr_program*p,struct expr_runtime*r,
    const char*norm,const struct raw_map*map,unsigned*budget,struct expr_runtime_hit*out) {
    memset(r,0,sizeof(*r));r->program=p;r->norm=norm;r->map=map;r->remaining=budget;
    r->bytes=(int)strlen(norm);r->best.fixed=r->best.branch=-1;
    int min=1,max=64;const xz_json_doc*d=&s->saved.schema->doc;
    (void)xz_json_get_int(d,s->slot_token,"minChars",&min);(void)xz_json_get_int(d,s->slot_token,"maxChars",&max);
    for(unsigned b=0;b<p->branches;b++) {
        if(lx06_expr_branch(p,b,&r->branch))return -1;
        for(unsigned c=0;c<r->branch.count;c++) {
            if(expr_lower(p,&r->branch.conditions[c],&r->pats[c]))return -1;
            for(int i=0;i<r->pats[c].segs;i++) {
                struct lx06_seg*seg=&r->pats[c].seg[i];
                if(seg->var&&!strcmp(seg->name,s->slot))for(unsigned j=0;j<p->slots;j++)
                    if(p->lists[j]&&!strcmp(p->names[j],seg->name)){seg->vmin=min;seg->vmax=max;}
            }
        }
        int score=r->best.fixed;expr_runtime_condition(r,0);
        if(r->exhausted)return -1;if(r->best.fixed>score)r->best.branch=(int)b;
    }*out=r->best;return 0;
}
static int rs_pattern(struct rs_source*s,const char*pattern,const char*text,struct lx06_match_result*out,int*branch) {
    struct expr_program*p=calloc(1,sizeof(*p));struct expr_runtime*r=calloc(1,sizeof(*r));
    struct expr_runtime_hit hit={0};struct raw_map map;char norm[513];int rc=-1;unsigned budget=EXPR_MATCH_STEPS;
    if(!p||!r||!ext_settings_current(&s->saved)||lx06_expr_compile(pattern,strlen(pattern),p)||!mapped_normalize(text,norm,&map))goto done;
    for(unsigned i=0;i<p->slots;i++)if(p->lists[i]&&strcmp(p->names[i],s->slot))goto done;
    if(rs_pattern_program(s,p,r,norm,&map,&budget,&hit)||hit.fixed<0||!ext_settings_current(&s->saved))goto done;
    memset(out,0,sizeof(*out));out->kind=p->slots||p->syntax?LX06_MATCH_TEMPLATE:LX06_MATCH_EXACT;
    out->var_count=hit.var_count;memcpy(out->vars,hit.vars,sizeof(hit.vars));*branch=p->slots||p->syntax?hit.branch:-1;rc=0;
done:free(p);free(r);return rc;
}
static int rs_answer_paths(struct rs_source*s,const char*text,struct rs_values*out,unsigned paths) {
    const struct ext_schema*e=s->saved.schema;const xz_json_doc*d=&e->doc;
    int selection=xz_json_object_get(d,s->binding_token,"selection"),found=0;struct rs_values selected={0};
    if(s->repeat>=0&&s->slot_token<0&&selection<0)
        return paths&1U?rs_select(s,text,out):RS_INVALID;
    const char*keys[]={"answer_patterns","all_patterns"};
    for(int kind=0;kind<2;kind++) {
        int a=xz_json_object_get(d,selection,keys[kind]);
        for(int q=a<0?-1:d->tokens[a].first_child;q>=0;q=d->tokens[q].next_sibling) {
            char pattern[2049];struct lx06_match_result hit;int branch;
            if(!ext_text(d,q,"pattern",pattern,sizeof(pattern),1)||rs_pattern(s,pattern,text,&hit,&branch))continue;
            if(!(paths&(hit.kind==LX06_MATCH_EXACT?1U:2U)))continue;
            struct rs_values next={0};int rc=RS_INVALID;
            if(!kind) {
                for(int j=0;j<hit.var_count;j++)if(!strcmp(hit.vars[j].name,s->slot))rc=rs_select(s,hit.vars[j].value,&next);
            } else {
                char id[33],value[2049],wrapped[2060],display[33],names[513]="",separator[65];xz_json_doc rows;
                ext_text(d,s->repeat,"id",id,sizeof(id),1);ext_text(d,s->repeat,"display_field",display,sizeof(display),1);
                int separators=xz_json_object_get(d,s->slot_token,"separators");
                if(separators<0)separator[0]=0;
                else if(!rs_separator(d,d->tokens[separators].first_child,separator))return RS_INVALID;
                if(!ext_effective_value(e,ext_field_index(e,id),value))return RS_INVALID;
                int arows=ext_rows_parse(value,wrapped,&rows),n=0;size_t used=0;
                for(int t=arows<0?-1:rows.tokens[arows].first_child;t>=0;t=rows.tokens[t].next_sibling) {
                    int fs=xz_json_object_get(&rows,t,"fields");char name[257];
                    if(!ext_conditions(e,d,xz_json_object_get(d,s->binding_token,"enabled_conditions"),&rows,fs))continue;
                    if(n&&!separator[0])return RS_LIMIT;
                    if(!ext_text(&rows,fs,display,name,sizeof(name),1)||(n++&&!ext_buf(names,sizeof(names),&used,separator,strlen(separator)))||!ext_buf(names,sizeof(names),&used,name,strlen(name)))return RS_LIMIT;
                }
                int expected=0;if(xz_json_object_get(d,q,"expected_count")>=0&&(xz_json_get_int(d,q,"expected_count",&expected)||expected!=n))return RS_LIMIT;
                if(n)rc=rs_select(s,names,&next);
            }
            if(rc!=RS_READY){if(rc==RS_UNKNOWN)*out=next;return rc;}
            if(found&&memcmp(&selected,&next,sizeof(next)))return RS_AMBIGUOUS;
            selected=next;found=1;
        }
    }
    if(!found)return RS_INVALID;*out=selected;return RS_READY;
}
static int rs_answer(struct rs_source*s,const char*text,struct rs_values*out) {return rs_answer_paths(s,text,out,3);}
#endif
