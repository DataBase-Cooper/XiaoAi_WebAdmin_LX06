/* Optional upload-owned codec, never linked into the frozen rc23 firmware.
 *
 * Provider scripts carry this small ARM executable in a checked compressed
 * payload. It only translates bounded JSON/SSE; it has no network, credentials,
 * audio or account storage access. The script owns HTTP success and emits done
 * only after both transport and codec succeeded. A partial stream is not success.
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#define XZ_JSON_MAX_TOKENS 8192
#include "../../doubao/src/json.c"

#define BODY_MAX (256U * 1024U)
#define EVENT_MAX (64U * 1024U)
#define TEXT_MAX (128U * 1024U)

static int read_bounded(FILE *f, char *out, size_t cap, size_t *n) {
    size_t used = fread(out, 1, cap, f);
    if (ferror(f) || (used == cap && fgetc(f) != EOF) || memchr(out, 0, used)) return 0;
    out[used] = 0; *n = used; return 1;
}
static int file_value(const char *path, char *out, size_t cap) {
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (fd < 0) return 0;
    FILE *f = fdopen(fd, "r");
    if (!f) { close(fd); return 0; }
    size_t n; int ok = read_bounded(f, out, cap, &n); fclose(f);
    return ok && n && !strpbrk(out, "\r\n\t");
}
static void json_quote(FILE *out, const char *s) {
    fputc('"', out);
    for (const unsigned char *p = (const unsigned char *)s; *p; p++) {
        if (*p == '"' || *p == '\\') { fputc('\\', out); fputc(*p, out); }
        else if (*p < 32) fprintf(out, "\\u%04x", *p);
        else fputc(*p, out);
    }
    fputc('"', out);
}
/* Decode real Unicode scalar values, including valid surrogate pairs. NUL,
 * invalid UTF-8 and lone surrogates must not truncate shell values/keys. */
static int decoded(const xz_json_doc *d, int t, char *out, size_t cap) {
    if (t < 0 || d->tokens[t].type != XZ_JSON_STRING) return 0;
    size_t used = 0, i = d->tokens[t].start, end = d->tokens[t].end;
    while (i < end) {
        unsigned c = (unsigned char)d->source[i++];
        if (c == '\\') {
            if (i == end) return 0;
            c = (unsigned char)d->source[i++];
            if (c == 'u') {
                unsigned cp;
                if (end - i < 4 || hex4(d->source + i, &cp)) return 0;
                i += 4;
                if (cp >= 0xd800 && cp <= 0xdbff) {
                    unsigned low;
                    if (end - i < 6 || d->source[i] != '\\' || d->source[i+1] != 'u' ||
                        hex4(d->source + i + 2, &low) || low < 0xdc00 || low > 0xdfff) return 0;
                    i += 6; cp = 0x10000 + ((cp - 0xd800) << 10) + low - 0xdc00;
                } else if (cp >= 0xdc00 && cp <= 0xdfff) return 0;
                if (!cp || append_utf8(out, cap, &used, cp)) return 0;
                continue;
            }
            if (c == 'b') c = '\b'; else if (c == 'f') c = '\f';
            else if (c == 'n') c = '\n'; else if (c == 'r') c = '\r';
            else if (c == 't') c = '\t';
            else if (c != '"' && c != '\\' && c != '/') return 0;
        } else if (c >= 128) {
            unsigned cp; size_t more;
            if (c >= 0xc2 && c <= 0xdf) { cp = c & 31; more = 1; }
            else if (c >= 0xe0 && c <= 0xef) { cp = c & 15; more = 2; }
            else if (c >= 0xf0 && c <= 0xf4) { cp = c & 7; more = 3; }
            else return 0;
            if (end - i < more) return 0;
            for (size_t n = 0; n < more; n++) {
                unsigned b = (unsigned char)d->source[i++];
                if ((b & 0xc0) != 0x80) return 0;
                cp = (cp << 6) | (b & 63);
            }
            if ((more == 1 && cp < 128) || (more == 2 && cp < 2048) ||
                (more == 3 && cp < 65536) || cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff) ||
                append_utf8(out, cap, &used, cp)) return 0;
            continue;
        }
        if (!c || used + 1 >= cap) return 0;
        out[used++] = (char)c;
    }
    out[used] = 0; return 1;
}
static int number_valid(const char *p, size_t n) {
    size_t i = 0;
    if (i < n && p[i] == '-') i++;
    if (i == n) return 0;
    if (p[i] == '0') i++;
    else { if (p[i] < '1' || p[i] > '9') return 0; while (i < n && isdigit((unsigned char)p[i])) i++; }
    if (i < n && p[i] == '.') { i++; size_t begin=i; while (i<n && isdigit((unsigned char)p[i])) i++; if(i==begin)return 0; }
    if (i < n && (p[i]=='e' || p[i]=='E')) { i++;if(i<n&&(p[i]=='+'||p[i]=='-'))i++;size_t begin=i;while(i<n&&isdigit((unsigned char)p[i]))i++;if(i==begin)return 0; }
    return i == n;
}
static int parse_checked(xz_json_doc *d, const char *s, size_t n) {
    if (xz_json_parse(d, s, n)) return 0;
    char *a = malloc(BODY_MAX+1), *b = malloc(BODY_MAX+1);
    if (!a || !b) { free(a);free(b);return 0; }
    int ok = 1;
    for (int t=0;ok && t<d->token_count;t++) {
        xz_json_token *v=&d->tokens[t];
        if(v->type==XZ_JSON_STRING && !decoded(d,t,a,BODY_MAX+1))ok=0;
        if(v->type==XZ_JSON_PRIMITIVE) {
            size_t k=v->end-v->start; const char *p=s+v->start;
            if (!((k==4 && (!memcmp(p,"true",4)||!memcmp(p,"null",4))) ||
                  (k==5 && !memcmp(p,"false",5)) || number_valid(p,k)))ok=0;
        }
        if(v->type==XZ_JSON_OBJECT) {
            for(int key=v->first_child;ok && key>=0;) {
                int value=d->tokens[key].next_sibling;
                if(value<0 || !decoded(d,key,a,BODY_MAX+1)){ok=0;break;}
                for(int previous=v->first_child;previous!=key;) {
                    if(!decoded(d,previous,b,BODY_MAX+1)||!strcmp(a,b)){ok=0;break;}
                    previous=d->tokens[d->tokens[previous].next_sibling].next_sibling;
                }
                key=d->tokens[value].next_sibling;
            }
        }
    }
    free(a);free(b);return ok;
}
static int object_key(const xz_json_doc *d,int object,const char *key) {
    if(object<0||d->tokens[object].type!=XZ_JSON_OBJECT)return -1;
    char buf[256];
    for(int k=d->tokens[object].first_child;k>=0;) {
        int v=d->tokens[k].next_sibling;
        if(v<0)return -1;
        if(decoded(d,k,buf,sizeof(buf))&&!strcmp(buf,key))return v;
        k=d->tokens[v].next_sibling;
    }
    return -1;
}
static int at_path(const xz_json_doc *d,const char *path) {
    size_t len=strlen(path);
    if(!len||len>255||path[0]=='.'||path[len-1]=='.'||strstr(path,".."))return -1;
    int t=d->root;char copy[256];strcpy(copy,path);char *save=NULL;
    for(char *p=strtok_r(copy,".",&save);p;p=strtok_r(NULL,".",&save)) {
        if(t<0)return -1;
        if(d->tokens[t].type==XZ_JSON_ARRAY) {
            if(!p[0]||strspn(p,"0123456789")!=strlen(p)||strlen(p)>4)return -1;
            unsigned index=(unsigned)strtoul(p,NULL,10); t=d->tokens[t].first_child;
            while(index-- && t>=0)t=d->tokens[t].next_sibling;
        } else t=object_key(d,t,p);
    }
    return t;
}
static int token_is(const xz_json_doc *d,int t,const char *value) {
    return t>=0 && d->tokens[t].end-d->tokens[t].start==strlen(value) &&
        !memcmp(d->source+d->tokens[t].start,value,strlen(value));
}
static int gemini_request(int argc,char **argv,const xz_json_doc *d) {
    if(argc!=6)return 2;
    char model[129],project[257],prompt[129],session[129];
    if(!file_value(argv[2],model,128)||!file_value(argv[3],project,256)||
       !file_value(argv[4],prompt,128)||!file_value(argv[5],session,128))return 3;
    int input=object_key(d,0,"input"), count=0;
    if(input<0||d->tokens[input].type!=XZ_JSON_ARRAY)return 3;
    /* Validate before writing a body; a half-valid history cannot be sent. */
    char *content=malloc(TEXT_MAX+1);if(!content)return 3;
    for(int t=d->tokens[input].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char role[16];
        if(++count>65 || !decoded(d,object_key(d,t,"role"),role,sizeof(role)) ||
           (strcmp(role,"user")&&strcmp(role,"assistant")) ||
           !decoded(d,object_key(d,t,"content"),content,TEXT_MAX+1) || !content[0]) {free(content);return 3;}
    }
    if(!count){free(content);return 3;}
    fputs("{\"model\":",stdout);json_quote(stdout,model);fputs(",\"project\":",stdout);json_quote(stdout,project);
    fputs(",\"user_prompt_id\":",stdout);json_quote(stdout,prompt);fputs(",\"request\":{\"session_id\":",stdout);json_quote(stdout,session);
    fputs(",\"contents\":[",stdout);int first=1;
    for(int t=d->tokens[input].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char role[16];decoded(d,object_key(d,t,"role"),role,sizeof(role));decoded(d,object_key(d,t,"content"),content,TEXT_MAX+1);
        if(!first)putchar(',');
        first=0;fputs("{\"role\":",stdout);json_quote(stdout,!strcmp(role,"assistant")?"model":"user");
        fputs(",\"parts\":[{\"text\":",stdout);json_quote(stdout,content);fputs("}]}",stdout);
    }
    puts("]}}");free(content);return ferror(stdout)?3:0;
}
struct stream_state { int stopped,visible;size_t output; };
static int gemini_event(const char *s,size_t n,struct stream_state *state) {
    xz_json_doc *d=malloc(sizeof(*d));char *text=malloc(EVENT_MAX+1);int ok=0;
    if(!d||!text||!parse_checked(d,s,n))goto done;
    int error=object_key(d,0,"error"), candidates=at_path(d,"response.candidates");
    int response=object_key(d,0,"response");
    int feedback=object_key(d,response,"promptFeedback");
    if(error>=0 || object_key(d,response,"error")>=0 || object_key(d,feedback,"blockReason")>=0)goto done;
    if(candidates<0) { ok=object_key(d,0,"response")>=0;goto done; }
    if(d->tokens[candidates].type!=XZ_JSON_ARRAY)goto done;
    int candidate=d->tokens[candidates].first_child;
    if(candidate<0){ok=1;goto done;}
    /* The request does not ask for multiple candidates. Never merge choices. */
    if(d->tokens[candidate].next_sibling>=0)goto done;
    int parts=object_key(d,object_key(d,candidate,"content"),"parts");
    if(parts>=0) {
        if(d->tokens[parts].type!=XZ_JSON_ARRAY)goto done;
        for(int p=d->tokens[parts].first_child;p>=0;p=d->tokens[p].next_sibling) {
            if(token_is(d,object_key(d,p,"thought"),"true"))continue;
            int t=object_key(d,p,"text");if(t<0)continue;
            if(state->stopped || !decoded(d,t,text,EVENT_MAX+1))goto done;
            size_t len=strlen(text); if(!len)continue;
            if(state->output+len>BODY_MAX)goto done;
            state->output+=len;state->visible=1;
            fputs("{\"delta\":",stdout);json_quote(stdout,text);puts("}");fflush(stdout);
            if(ferror(stdout))goto done;
        }
    }
    int finish=object_key(d,candidate,"finishReason");
    if(finish>=0) {
        if(!decoded(d,finish,text,EVENT_MAX+1)||strcmp(text,"STOP"))goto done;
        state->stopped=1;
    }
    ok=1;
done:free(d);free(text);return ok;
}
static int gemini_stream(void) {
    char *line=malloc(EVENT_MAX+2),*data=malloc(EVENT_MAX+1);
    if(!line||!data){free(line);free(data);return 3;}
    size_t used=0,total=0;int failed=0;struct stream_state state={0};
    while(fgets(line,EVENT_MAX+2,stdin)) {
        size_t n=strlen(line);total+=n;
        if(total>4U*1024U*1024U || (!n) || (line[n-1]!='\n'&&!feof(stdin))){failed=1;break;}
        while(n&&(line[n-1]=='\n'||line[n-1]=='\r'))line[--n]=0;
        if(!n) {
            if(used && !gemini_event(data,used,&state)){failed=1;break;}used=0;continue;
        }
        if(!strncmp(line,"data:",5)) {
            const char *p=line+5;if(*p==' ')p++;size_t k=strlen(p);
            if(used+k+1>EVENT_MAX){failed=1;break;}
            if(used)data[used++]='\n';
            memcpy(data+used,p,k);used+=k;data[used]=0;
        }
    }
    if(ferror(stdin))failed=1;
    /* EOF does not dispatch an unfinished SSE event, even if JSON looks valid. */
    if(used)failed=1;
    free(line);free(data);
    if(failed||!state.stopped||!state.visible) {puts("{\"error\":true}");fflush(stdout);return 3;}
    return 0;
}
static int gemini_models(const xz_json_doc *d) {
    int a=object_key(d,0,"buckets"),count=0;char models[64][129];
    if(a<0||d->tokens[a].type!=XZ_JSON_ARRAY)return 3;
    for(int t=d->tokens[a].first_child;t>=0;t=d->tokens[t].next_sibling) {
        char id[129];if(!decoded(d,object_key(d,t,"modelId"),id,sizeof(id))||!id[0])continue;
        if(strpbrk(id,"\t\r\n")||strlen(id)>128)return 3;
        int duplicate=0;for(int i=0;i<count;i++)if(!strcmp(models[i],id))duplicate=1;
        if(duplicate)continue;
        if(count==64)return 3;
        strcpy(models[count++],id);
    }
    if(!count)return 3;
    fputs("{\"options\":{\"model\":[",stdout);
    for(int i=0;i<count;i++){if(i)putchar(',');fputs("{\"value\":",stdout);json_quote(stdout,models[i]);fputs(",\"label\":",stdout);json_quote(stdout,models[i]);putchar('}');}
    printf("]},\"message\":\"平台配额接口返回 %d 个模型；不保证包含全部可用模型。\"}\n",count);return 0;
}
/* Tencent's normal web protocol uses a server conversation, not an OpenAI
 * history array. The script owns that one voice session's ID; send only the
 * final complete user turn after validating the bounded incoming history. */
static int tencent_request(int argc,char **argv,const xz_json_doc *d) {
    if(argc!=4)return 2;
    char model[129],agent[129],role[16];
    if(!file_value(argv[2],model,128)||!file_value(argv[3],agent,128))return 3;
    int input=object_key(d,0,"input"),last=-1,count=0;
    char *content=malloc(TEXT_MAX+1);if(!content)return 3;
    if(input<0||d->tokens[input].type!=XZ_JSON_ARRAY)goto bad;
    for(int t=d->tokens[input].first_child;t>=0;t=d->tokens[t].next_sibling) {
        if(++count>65||!decoded(d,object_key(d,t,"role"),role,sizeof(role))||
           (strcmp(role,"user")&&strcmp(role,"assistant"))||
           !decoded(d,object_key(d,t,"content"),content,TEXT_MAX+1)||!content[0])goto bad;
        last=t;
    }
    if(last<0||strcmp(role,"user"))goto bad;
    fputs("{\"model\":\"gpt_175B_0404\",\"prompt\":",stdout);json_quote(stdout,content);
    fputs(",\"displayPrompt\":",stdout);json_quote(stdout,content);
    fputs(",\"plugin\":\"Adaptive\",\"agentId\":",stdout);json_quote(stdout,agent);
    fputs(",\"version\":\"v2\",\"chatModelId\":",stdout);json_quote(stdout,model);puts("}");
    free(content);return ferror(stdout)?3:0;
bad:free(content);return 3;
}
static int tencent_models(const xz_json_doc *d) {
    int code=object_key(d,0,"code"),error=object_key(d,0,"error");
    if(code>=0&&!token_is(d,code,"0"))return 3;
    if(error>=0&&!token_is(d,object_key(d,error,"code"),"0"))return 3;
    int a=object_key(d,0,"modelList");if(a<0)a=at_path(d,"data.modelList");
    if(a<0||d->tokens[a].type!=XZ_JSON_ARRAY)return 3;
    char ids[64][129],labels[64][257];int count=0,stack[65],depth=0;
    stack[depth++]=d->tokens[a].first_child;
    while(depth) {
        int t=stack[--depth];
        for(;t>=0;t=d->tokens[t].next_sibling) {
            int child=object_key(d,t,"subModelList");
            if(child>=0) {
                if(d->tokens[child].type!=XZ_JSON_ARRAY||depth>=64)return 3;
                if(d->tokens[child].first_child>=0)stack[depth++]=d->tokens[child].first_child;
            }
            int key=object_key(d,t,"chatModelId");if(key<0)continue;
            char id[129],label[257];
            if(!decoded(d,key,id,sizeof(id))||!id[0]||strpbrk(id,"\r\n\t"))return 3;
            int duplicate=0;for(int i=0;i<count;i++)if(!strcmp(ids[i],id))duplicate=1;
            if(duplicate)continue;
            if(count>=64)return 3;
            int name=object_key(d,t,"modelName");
            if(name<0)strcpy(label,id);
            else if(!decoded(d,name,label,sizeof(label))||!label[0]||strpbrk(label,"\r\n\t"))return 3;
            strcpy(ids[count],id);strcpy(labels[count++],label);
        }
    }
    if(!count)return 3;
    fputs("{\"options\":{\"model\":[",stdout);
    for(int i=0;i<count;i++){if(i)putchar(',');fputs("{\"value\":",stdout);json_quote(stdout,ids[i]);fputs(",\"label\":",stdout);json_quote(stdout,labels[i]);putchar('}');}
    printf("]},\"message\":\"平台返回 %d 个模型；请从列表选择。额度请到官网查看。\"}\n",count);return ferror(stdout)?3:0;
}
struct tencent_state {int stopped,visible,mode;size_t output;};
static int tencent_event(const char *event,const char *s,size_t n,struct tencent_state *state) {
    if(state->stopped)return 0;
    if(!strcmp(event,"error")||!strcmp(event,"message_revoke")||!strcmp(event,"message_cutoff"))return 0;
    if(!strcmp(event,"speech_type")) {
        /* Plain visible text can follow these official response modes. Their
         * thought/reasoner/tool payloads are never spoken: only type=text. */
        const char *modes[]={"text","card","deep_think","reasoner","thought","ReAct"};
        state->mode=0;
        for(size_t i=0;i<sizeof(modes)/sizeof(modes[0]);i++)if(!strcmp(s,modes[i]))state->mode=1;
        return 1;
    }
    if(strcmp(event,"message"))return 1;
    if(n==6&&!memcmp(s,"[DONE]",6)){state->stopped=1;return state->visible;}
    if(s[0]=='[') {
        if((!strncmp(s,"[TRACEID:",9)||!strncmp(s,"[MSGINDEX:",10)||!strncmp(s,"[plugin:",8))&&n>2&&s[n-1]==']')return 1;
        return 0; /* SENSITIVE/LENGTH and unknown sentinels are not success. */
    }
    xz_json_doc *d=malloc(sizeof(*d));char *text=malloc(EVENT_MAX+1);int ok=0;
    if(!d||!text||!parse_checked(d,s,n))goto done;
    char type[65];
    if(object_key(d,0,"error")>=0||!decoded(d,object_key(d,0,"type"),type,sizeof(type)))goto done;
    if((!strcmp(type,"moderation")&&token_is(d,object_key(d,0,"sensitive"),"true"))||
       (!strcmp(type,"meta")&&token_is(d,object_key(d,0,"revokeQAPair"),"true")))goto done;
    if(!strcmp(type,"text")) {
        if(token_is(d,object_key(d,0,"mask"),"2")||token_is(d,object_key(d,0,"mask"),"3")){ok=1;goto done;}
        if(!state->mode||!decoded(d,object_key(d,0,"msg"),text,EVENT_MAX+1))goto done;
        /* The web renderer appends each msg and replaces [ENTRY] with LF. */
        char *p=text,*q=text;
        while(*p){if(!strncmp(p,"[ENTRY]",7)){*q++='\n';p+=7;}else *q++=*p++;}*q=0;
        size_t len=strlen(text);if(state->output+len>BODY_MAX)goto done;
        if(len){state->output+=len;state->visible=1;fputs("{\"delta\":",stdout);json_quote(stdout,text);puts("}");fflush(stdout);if(ferror(stdout))goto done;}
    }
    ok=1;
done:free(d);free(text);return ok;
}
static int tencent_stream(void) {
    char *line=malloc(EVENT_MAX+2),*data=malloc(EVENT_MAX+1);char event[65]="message";
    if(!line||!data){free(line);free(data);return 3;}
    size_t used=0,total=0;int failed=0;struct tencent_state state={0};data[0]=0;
    while(fgets(line,EVENT_MAX+2,stdin)) {
        size_t n=strlen(line);total+=n;
        if(total>4U*1024U*1024U||!n||(line[n-1]!='\n'&&!feof(stdin))){failed=1;break;}
        while(n&&(line[n-1]=='\n'||line[n-1]=='\r'))line[--n]=0;
        if(!n) {
            if((used||strcmp(event,"message"))&&!tencent_event(event,data,used,&state)){failed=1;break;}
            used=0;data[0]=0;strcpy(event,"message");continue;
        }
        if(!strncmp(line,"event:",6)) {
            const char *p=line+6;if(*p==' ')p++;
            if(!*p||strlen(p)>=sizeof(event)){failed=1;break;}strcpy(event,p);
        } else if(!strncmp(line,"data:",5)) {
            const char *p=line+5;if(*p==' ')p++;size_t k=strlen(p);
            if(used+k+1>EVENT_MAX){failed=1;break;}
            if(used)data[used++]='\n';
            memcpy(data+used,p,k);used+=k;data[used]=0;
        }
    }
    if(ferror(stdin)||used||strcmp(event,"message"))failed=1;
    free(line);free(data);
    if(failed||!state.stopped||!state.visible){puts("{\"error\":true}");fflush(stdout);return 3;}
    return 0;
}
int main(int argc,char **argv) {
    if(argc==2&&!strcmp(argv[1],"gemini-stream"))return gemini_stream();
    if(argc==2&&!strcmp(argv[1],"tencent-stream"))return tencent_stream();
    if(argc<2)return 2;
    char *body=malloc(BODY_MAX+1);xz_json_doc *d=malloc(sizeof(*d));size_t n;int rc=3;
    if(!body||!d||!read_bounded(stdin,body,BODY_MAX,&n)||!parse_checked(d,body,n))goto done;
    if(argc==3&&!strcmp(argv[1],"get")) {
        int t=at_path(d,argv[2]);if(t<0){rc=4;goto done;}
        if(d->tokens[t].type==XZ_JSON_STRING) {char *text=malloc(BODY_MAX+1);if(!text)goto done;
            if(decoded(d,t,text,BODY_MAX+1)){fputs(text,stdout);rc=0;}free(text);
        } else {fwrite(body+d->tokens[t].start,1,d->tokens[t].end-d->tokens[t].start,stdout);rc=0;}
    } else if(!strcmp(argv[1],"gemini-request"))rc=gemini_request(argc,argv,d);
    else if(argc==2&&!strcmp(argv[1],"gemini-models"))rc=gemini_models(d);
    else if(!strcmp(argv[1],"tencent-request"))rc=tencent_request(argc,argv,d);
    else if(argc==2&&!strcmp(argv[1],"tencent-models"))rc=tencent_models(d);
done:free(body);free(d);return rc;
}
