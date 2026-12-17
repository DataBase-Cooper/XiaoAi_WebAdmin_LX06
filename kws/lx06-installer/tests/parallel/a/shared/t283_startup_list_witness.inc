/* Inspect the actual original WINDOW result and exact declared list program.
 * A separate generic-call refusal proves scoped approval did not open the
 * legacy scalar matcher, including when a fixed row would otherwise win. */
static void sl_match_witness(struct rec_entry *entry,const char *text,const struct lx06_listen_outcome *out) {
    size_t count=entry->record->table.count[entry->scope];
    struct lx06_match_candidate *candidates=calloc(count,sizeof(*candidates));assert(candidates);
    for(size_t i=0;i<count;i++)assert(!decl_candidate(&entry->record->table,entry->scope,i,"demo.sh",&candidates[i]));
    struct lx06_match_result blocked,before;memset(&blocked,0x5a,sizeof(blocked));before=blocked;int branch=73;
    assert(lx06_expr_template_match(text,candidates,(int)count,&blocked,&branch,EXPR_MATCH_STEPS)==EXPR_LIST_PENDING);
    assert(!memcmp(&blocked,&before,sizeof(blocked))&&branch==73);
    if(out->status==LX06_LISTEN_HIT) {
        assert(entry->status==REC_DETERMINISTIC&&out->match.index>=0&&(size_t)out->match.index<count);
        struct expr_program *p=malloc(sizeof(*p));struct expr_branch selected;assert(p);
        assert(!lx06_expr_compile(candidates[out->match.index].phrase,strlen(candidates[out->match.index].phrase),p));
        assert(!lx06_expr_branch(p,out->branch<0?0:(unsigned)out->branch,&selected));
        if(selected.list_mask) {
            assert(out->match.kind==LX06_MATCH_TEMPLATE&&out->branch>=0&&out->match.var_count>0);
            assert(!memcmp(&entry->model.delivery.match,&out->match,sizeof(out->match)));
            struct rm_writer wire={0};char prefix[80];snprintf(prefix,sizeof(prefix),"{\"branch\":%d,\"list_mask\":%u,\"captures\":{",out->branch,selected.list_mask);
            rm_lit(&wire,prefix);
            for(int i=0;i<out->match.var_count;i++) {
                if(i)rm_lit(&wire,",");rm_quote(&wire,out->match.vars[i].name);rm_lit(&wire,":");rm_quote(&wire,out->match.vars[i].value);
            }
            rm_lit(&wire,"}}");assert(!wire.bad);printf("LIST_MATCH=%s\n",wire.text);
        }
        free(p);
    }
    free(candidates);
}
