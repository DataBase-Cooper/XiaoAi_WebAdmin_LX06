/* Upload-owned Claude Messages codec. Never linked into the frozen firmware.
 * The existing bounded JSON implementation is reused unchanged; all Claude
 * protocol handling is new code here, not a copy of the proprietary CLI.
 */
#define main lx06_existing_provider_main
#include "../provider-codec.c"
#undef main

static int claude_model_id(const char *s) {
    if(!s[0] || strlen(s)>128)return 0;
    for(const unsigned char *p=(const unsigned char *)s;*p;p++)
        if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||strchr("._:-",*p)))return 0;
    return 1;
}
static int claude_request(int argc,char **argv,const xz_json_doc *d) {
    char model[129];
    if(argc!=3||!file_value(argv[2],model,128)||!claude_model_id(model))return 3;
    int input=object_key(d,0,"input"),count=0;size_t total=0;
    if(input<0||d->tokens[input].type!=XZ_JSON_ARRAY)return 3;
    char *content=malloc(TEXT_MAX+1);if(!content)return 3;
    char last[16]="";
    for(int t=d->tokens[input].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char role[16];
        if(++count>65||!decoded(d,object_key(d,t,"role"),role,sizeof(role))||
           (strcmp(role,"user")&&strcmp(role,"assistant"))||
           (count==1&&strcmp(role,"user"))||
           !decoded(d,object_key(d,t,"content"),content,TEXT_MAX+1)||!content[0]) {free(content);return 3;}
        total+=strlen(content);if(total>TEXT_MAX){free(content);return 3;}strcpy(last,role);
    }
    if(!count||strcmp(last,"user")){free(content);return 3;}
    fputs("{\"model\":",stdout);json_quote(stdout,model);
    fputs(",\"max_tokens\":2048,\"stream\":true,\"messages\":[",stdout);int first=1;
    for(int t=d->tokens[input].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char role[16];decoded(d,object_key(d,t,"role"),role,sizeof(role));
        decoded(d,object_key(d,t,"content"),content,TEXT_MAX+1);
        if(!first)putchar(',');
        first=0;
        fputs("{\"role\":",stdout);json_quote(stdout,role);fputs(",\"content\":",stdout);json_quote(stdout,content);putchar('}');
    }
    puts("]}");free(content);return ferror(stdout)?3:0;
}
static int claude_models(const xz_json_doc *d) {
    if(token_is(d,object_key(d,0,"has_more"),"true"))return 3;
    int a=object_key(d,0,"data"),count=0;char ids[64][129],labels[64][257];
    if(a<0||d->tokens[a].type!=XZ_JSON_ARRAY)return 3;
    for(int t=d->tokens[a].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char id[129],label[257];
        if(!decoded(d,object_key(d,t,"id"),id,sizeof(id))||!claude_model_id(id)||
           !decoded(d,object_key(d,t,"display_name"),label,sizeof(label))||!label[0])return 3;
        for(const unsigned char *p=(const unsigned char *)label;*p;p++)if(*p<32||*p==127)return 3;
        int duplicate=0;for(int n=0;n<count;n++)if(!strcmp(ids[n],id)){if(strcmp(labels[n],label))return 3;duplicate=1;break;}
        if(duplicate)continue;
        if(count==64)return 3;
        strcpy(ids[count],id);strcpy(labels[count],label);count++;
    }
    if(!count)return 3;
    fputs("{\"options\":{\"model\":[",stdout);
    for(int n=0;n<count;n++){if(n)putchar(',');fputs("{\"value\":",stdout);json_quote(stdout,ids[n]);fputs(",\"label\":",stdout);json_quote(stdout,labels[n]);putchar('}');}
    puts("]}}");return ferror(stdout)?3:0;
}
struct claude_state {int started,stopped,finish,visible,open,kind,index,tool;size_t output;};
static int claude_index(const xz_json_doc *d,int t,int *out) {
    if(t<0||d->tokens[t].type!=XZ_JSON_PRIMITIVE)return 0;
    size_t n=d->tokens[t].end-d->tokens[t].start;const char *s=d->source+d->tokens[t].start;
    if(!n||n>3||(n>1&&s[0]=='0'))return 0;
    int v=0;for(size_t i=0;i<n;i++){if(s[i]<'0'||s[i]>'9')return 0;v=v*10+s[i]-'0';}
    if(v>255)return 0;
    *out=v;return 1;
}
static int claude_emit(struct claude_state *state,const char *text) {
    size_t n=strlen(text);if(state->output+n>BODY_MAX)return 0;
    if(n){state->visible=1;state->output+=n;fputs("{\"delta\":",stdout);json_quote(stdout,text);puts("}");fflush(stdout);}
    return !ferror(stdout);
}
static int claude_event(const char *event,const char *s,size_t n,struct claude_state *state) {
    xz_json_doc *d=malloc(sizeof(*d));char *text=malloc(EVENT_MAX+1);char type[65];int ok=0,index;
    if(!d||!text||!parse_checked(d,s,n)||!decoded(d,object_key(d,0,"type"),type,sizeof(type)))goto done;
    if(event[0]&&strcmp(event,type))goto done;
    if(!strcmp(type,"ping")){ok=1;goto done;}
    if(state->stopped||!strcmp(type,"error"))goto done;
    if(!strcmp(type,"message_start")) {
        int message=object_key(d,0,"message"),content=object_key(d,message,"content");char role[16],kind[16];
        if(state->started||!decoded(d,object_key(d,message,"role"),role,sizeof(role))||strcmp(role,"assistant")||
           !decoded(d,object_key(d,message,"type"),kind,sizeof(kind))||strcmp(kind,"message")||
           content<0||d->tokens[content].type!=XZ_JSON_ARRAY||d->tokens[content].first_child>=0)goto done;
        state->started=1;state->index=-1;ok=1;goto done;
    }
    if(!state->started)goto done;
    if(!strcmp(type,"content_block_start")) {
        int block=object_key(d,0,"content_block");char kind[33];
        if(state->open||state->finish||!claude_index(d,object_key(d,0,"index"),&index)||index!=state->index+1||
           !decoded(d,object_key(d,block,"type"),kind,sizeof(kind)))goto done;
        if(!strcmp(kind,"text")) {
            state->kind=1;if(!decoded(d,object_key(d,block,"text"),text,EVENT_MAX+1)||!claude_emit(state,text))goto done;
        } else if(!strcmp(kind,"thinking")||!strcmp(kind,"redacted_thinking"))state->kind=2;
        else if(!strcmp(kind,"tool_use")){state->kind=3;state->tool=1;}
        else goto done;
        state->index=index;state->open=1;ok=1;goto done;
    }
    if(!strcmp(type,"content_block_delta")) {
        int delta=object_key(d,0,"delta");char kind[33];
        if(!state->open||!claude_index(d,object_key(d,0,"index"),&index)||index!=state->index||
           !decoded(d,object_key(d,delta,"type"),kind,sizeof(kind)))goto done;
        if(state->kind==1&&!strcmp(kind,"text_delta")) {
            if(!decoded(d,object_key(d,delta,"text"),text,EVENT_MAX+1)||!claude_emit(state,text))goto done;
        } else if(state->kind==2&&(!strcmp(kind,"thinking_delta")||!strcmp(kind,"signature_delta"))) {
            /* Reasoning and signatures are deliberately never sent to TTS. */
        } else if(state->kind==3&&!strcmp(kind,"input_json_delta")) {
            /* No tool execution is implemented or advertised by this script. */
        } else goto done;
        ok=1;goto done;
    }
    if(!strcmp(type,"content_block_stop")) {
        if(!state->open||!claude_index(d,object_key(d,0,"index"),&index)||index!=state->index)goto done;
        state->open=0;ok=1;goto done;
    }
    if(!strcmp(type,"message_delta")) {
        int delta=object_key(d,0,"delta"),reason=object_key(d,delta,"stop_reason");
        if(state->open||state->finish||reason<0)goto done;
        if(token_is(d,reason,"null")){ok=1;goto done;}
        if(!decoded(d,reason,text,EVENT_MAX+1)||
           (strcmp(text,"end_turn")&&strcmp(text,"stop_sequence")&&strcmp(text,"refusal")))goto done;
        state->finish=1;ok=1;goto done;
    }
    if(!strcmp(type,"message_stop")) {
        if(state->open||!state->finish||state->tool||!state->visible)goto done;
        state->stopped=1;ok=1;
    }
done:free(d);free(text);return ok;
}
static int claude_stream(void) {
    char *line=malloc(EVENT_MAX+2),*data=malloc(EVENT_MAX+1),event[65]="";
    if(!line||!data){free(line);free(data);return 3;}
    size_t used=0,total=0;int failed=0;struct claude_state state={0};data[0]=0;
    while(fgets(line,EVENT_MAX+2,stdin)) {
        size_t n=strlen(line);total+=n;
        if(total>4U*1024U*1024U||!n||(line[n-1]!='\n'&&!feof(stdin))){failed=1;break;}
        while(n&&(line[n-1]=='\n'||line[n-1]=='\r'))line[--n]=0;
        if(!n){if(used&&!claude_event(event,data,used,&state)){failed=1;break;}used=0;data[0]=0;event[0]=0;continue;}
        if(!strncmp(line,"event:",6)){const char *p=line+6;if(*p==' ')p++;if(!*p||strlen(p)>=sizeof(event)){failed=1;break;}strcpy(event,p);}
        else if(!strncmp(line,"data:",5)){const char *p=line+5;if(*p==' ')p++;size_t k=strlen(p);if(used+k+1>EVENT_MAX){failed=1;break;}
            if(used)data[used++]='\n';
            memcpy(data+used,p,k);used+=k;data[used]=0;}
    }
    if(ferror(stdin)||used||event[0])failed=1;
    free(line);free(data);
    if(failed||!state.stopped||!state.visible){puts("{\"error\":true}");fflush(stdout);return 3;}
    return 0;
}
int main(int argc,char **argv) {
    if(argc==2&&!strcmp(argv[1],"claude-stream"))return claude_stream();
    if(argc>=2&&(!strcmp(argv[1],"claude-request")||!strcmp(argv[1],"claude-models"))) {
        char *body=malloc(BODY_MAX+1);xz_json_doc *d=malloc(sizeof(*d));size_t n;int rc=3;
        if(body&&d&&read_bounded(stdin,body,BODY_MAX,&n)&&parse_checked(d,body,n))
            rc=!strcmp(argv[1],"claude-request")?claude_request(argc,argv,d):(argc==2?claude_models(d):2);
        free(body);free(d);return rc;
    }
    return lx06_existing_provider_main(argc,argv);
}
