/* Test-only adapter selection. Original HTTP, bundle and writer stay intact. */
static struct rec_upload_owner ru_owner;
static int ru_available=1,ru_prompt_mode,ru_calls;
static int ru_ready(void *ctx,int scope,const struct rec_channel *ch) {
    (void)ctx;(void)scope;(void)ch;ru_calls++;return ru_available;
}
static int ru_resolve(void *ctx,int scope,const char *id,const char *override,char *out) {
    (void)ctx;(void)scope;ru_calls++;
    if(strcmp(id,"example")||ru_prompt_mode==1) return -1;
    strcpy(out,ru_prompt_mode==2?"changed prompt":rec_content(override)?override:"default prompt");
    return 0;
}
void ru_config(int available,int prompt) {ru_available=available;ru_prompt_mode=prompt;ru_calls=0;}
int ru_stat(void) {return ru_calls;}
void wb_config(const struct web_review_bundle_owner *owner) {
    ru_original_config(owner);
    ru_owner=(struct rec_upload_owner){.bundle=*owner,.field="fixture_rec",
        .resolve=ru_resolve,.ready=ru_ready};
}
void uh_set_review(web_writer_review review,void *ctx) {
    if(review==web_upload_review_header&&ctx) {
        ru_owner.bundle.plan.header=*(struct web_upload_header_owner *)ctx;
        wb_original_set_review(rec_web_upload_review,&ru_owner);
    } else wb_original_set_review(review,ctx);
}
int ru_guard(void) {return rec_upload_bytes!=NULL;}
int ru_schema_field(void) {return ext_field_index(&schema,"fixture_rec");}
int ru_reenter(void) {
    if(!web_active) return -2;
    return rec_web_upload_review(web_active->scope,1,web_active->name,
        web_active->data,web_active->length,&ru_owner);
}
