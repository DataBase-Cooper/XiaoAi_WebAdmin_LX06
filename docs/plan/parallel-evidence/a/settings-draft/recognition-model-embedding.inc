/* lx06-scores-v1 is a remote intent scorer, not a raw vector API. This narrow
 * HTTP envelope chooses the saved remote model and embeds the unchanged
 * original intent request. No prompt, field schema, defaults or local rows
 * are sent. The original model engine remains the sole scores validator. */
static int rme_body(const struct rm_connection *target,const char *request,
        xz_json_doc *d,struct rm_writer *body) {
    char task[16];
    if(!target||target->type!=RM_EMBEDDING||target->capabilities!=1||
       !rm_json(d,request)||!rm_keys(d,0,"|version||request_id||task||text||candidates|")||
       xz_json_object_get(d,0,"version")<0||d->tokens[xz_json_object_get(d,0,"version")].type!=XZ_JSON_PRIMITIVE||
       !ext_raw_eq(d,xz_json_object_get(d,0,"version"),"1")||
       !ext_text(d,0,"task",task,sizeof(task),1)||strcmp(task,"intent"))return 0;
    char id[96],text[513];
    if(!ext_text(d,0,"request_id",id,sizeof(id),1)||!id[0]||
       !ext_text(d,0,"text",text,sizeof(text),1)||rec_content(text)!=1)return 0;
    int candidates=xz_json_object_get(d,0,"candidates"),count=0;
    if(candidates<0||d->tokens[candidates].type!=XZ_JSON_ARRAY)return 0;
    for(int t=d->tokens[candidates].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char intent[65];
        if(++count>RM_INTENTS||!rm_keys(d,t,"|intent||examples|")||
           !ext_text(d,t,"intent",intent,sizeof(intent),1)||!rm_id(intent))return 0;
        int examples=xz_json_object_get(d,t,"examples"),seen=0;
        if(examples<0||d->tokens[examples].type!=XZ_JSON_ARRAY)return 0;
        for(int e=d->tokens[examples].first_child;e>=0;e=d->tokens[e].next_sibling) {
            char example[513];
            if(!rm_string(d,e,example,sizeof(example))||rec_content(example)!=1)return 0;
            seen++;
        }
        if(!seen)return 0;
    }
    if(!count)return 0;
    memset(body,0,sizeof(*body));rm_lit(body,"{\"protocol\":\"lx06-scores-v1\",\"model\":");
    rm_quote(body,target->model);rm_lit(body,",\"request\":");rm_slice(body,d,0);rm_lit(body,"}");
    return !body->bad; /* Actual encoded HTTP body, including envelope, <=8192. */
}
static int rme_content(xz_json_doc *d,const char *response,char out[RM_BYTES+1],size_t *size) {
    if(!rm_json(d,response)||!rm_keys(d,0,"|version||request_id||scores|")||
       xz_json_object_get(d,0,"version")<0||xz_json_object_get(d,0,"request_id")<0||
       xz_json_object_get(d,0,"scores")<0)return 0;
    size_t n=strlen(response);if(!n||n>RM_BYTES)return 0;
    memcpy(out,response,n+1);*size=n;return 1;
}
