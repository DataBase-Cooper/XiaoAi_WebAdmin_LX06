#define _GNU_SOURCE
#define XZ_JSON_MAX_TOKENS 8192
#define XZ_JSON_ENABLE_EVENTS
#include "runtime/doubao/src/json.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int baseline_parse(xz_json_doc *,const char *,size_t);
int baseline_get_string(const xz_json_doc *,int,const char *,char *,size_t);
typedef struct {
    xz_json_doc *reference;int fd,valid,count,closures,fail,abort_token,abort_close,stopped;
    size_t length,cache_start,cache_size,reads;
    unsigned char cache[64];int parents[XZ_JSON_MAX_TOKENS];
} observer;
typedef struct {char *bytes;size_t cap,used;} decoder_output;
static int decoded(void *p,const char *bytes,size_t n){
    decoder_output *s=p;if(n>=s->cap-s->used)return -1;
    memcpy(s->bytes+s->used,bytes,n);s->used+=n;return 0;
}
static int read_byte(void *p,size_t offset){
    observer *o=p;assert(!o->stopped);if(o->fail>=0&&offset>=(size_t)o->fail)return -1;
    if(offset<o->cache_start||offset>=o->cache_start+o->cache_size){
        o->cache_start=offset;ssize_t z=pread(o->fd,o->cache,sizeof(o->cache),(off_t)offset);assert(z>=0);
        o->cache_size=(size_t)z;o->reads++;
    }
    return offset<o->cache_start+o->cache_size?o->cache[offset-o->cache_start]:-1;
}
static int observe_token(void *p,int i,xz_json_type kind,size_t start,size_t end,int parent){
    observer *o=p;assert(!o->stopped);o->count++;
    if(i==o->abort_token){o->stopped=1;return -1;}
    if(o->valid){const xz_json_token *t=o->reference->tokens+i;
        assert(i<o->reference->token_count&&t->type==kind&&t->start==start&&o->parents[i]==parent);
        assert(end==((kind==XZ_JSON_OBJECT||kind==XZ_JSON_ARRAY)?start:t->end));}
    return 0;
}
static int observe_close(void *p,int i,size_t end){
    observer *o=p;assert(!o->stopped);o->closures++;
    if(i==o->abort_close){o->stopped=1;return -1;}
    if(o->valid)assert(o->reference->tokens[i].end==end);return 0;
}
int main(int argc,char **argv){
    assert(argc==5);observer *o=calloc(1,sizeof(*o));assert(o);
    o->fd=open(argv[1],O_RDONLY|O_NOFOLLOW);assert(o->fd>=0);off_t size=lseek(o->fd,0,SEEK_END);assert(size>=0);
    o->length=(size_t)size;o->fail=atoi(argv[2]);o->abort_token=atoi(argv[3]);o->abort_close=atoi(argv[4]);
    char *raw=calloc(o->length+1,1);xz_json_doc *reference=calloc(1,sizeof(*reference)),*current=calloc(1,sizeof(*current));assert(raw&&reference&&current);
    assert(pread(o->fd,raw,o->length,0)==(ssize_t)o->length);o->reference=reference;
    int before=baseline_parse(reference,raw,o->length),now=xz_json_parse(current,raw,o->length);assert(before==now);
    assert(reference->token_count==current->token_count&&reference->root==current->root);
    assert(!memcmp(reference->tokens,current->tokens,sizeof(reference->tokens)));o->valid=before==0;
    for(int i=0;i<XZ_JSON_MAX_TOKENS;i++)o->parents[i]=-1;
    for(int i=0;i<reference->token_count;i++)for(int k=reference->tokens[i].first_child;k>=0;k=reference->tokens[k].next_sibling)o->parents[k]=i;
    xz_json_events events={o,read_byte,observe_token,observe_close};int streamed=xz_json_visit(&events,o->length);
    if(o->fail>=0||o->abort_token>=0||o->abort_close>=0)assert(streamed==-1);
    else {assert(streamed==before);if(!streamed)assert(o->count==reference->token_count);}
    unsigned decoded_count=0;
    if(!before&&o->fail<0&&o->abort_token<0&&o->abort_close<0){
        size_t capacity=o->length+8;char *key=calloc(capacity,1),*a=malloc(capacity),*b=malloc(capacity),*d=malloc(capacity);assert(key&&a&&b&&d);
        for(int i=0;i<reference->token_count;i++)if(reference->tokens[i].type==XZ_JSON_OBJECT){
            for(int k=reference->tokens[i].first_child;k>=0;){
                int v=reference->tokens[k].next_sibling;assert(v>=0);
                if(reference->tokens[v].type==XZ_JSON_STRING){
                    size_t n=reference->tokens[k].end-reference->tokens[k].start;memcpy(key,raw+reference->tokens[k].start,n);key[n]=0;
                    const size_t caps[]={1,2,3,5,capacity};
                    for(unsigned x=0;x<sizeof(caps)/sizeof(*caps);x++){
                        memset(a,0xcc,capacity);memset(b,0xcc,capacity);memset(d,0xcc,capacity);
                        int ar=baseline_get_string(reference,i,key,a,caps[x]),br=xz_json_get_string(current,i,key,b,caps[x]);
                        assert(ar==br&&!memcmp(a,b,capacity));
                        decoder_output sink={d,caps[x],0};size_t used=99;
                        int dr=xz_json_decode_visit(&events,reference->tokens[v].start,reference->tokens[v].end,0,decoded,&sink,&used);
                        if(!dr)d[sink.used]=0;
                        assert(ar==dr&&!memcmp(a,d,capacity));if(!dr)assert(used==sink.used);
                    }
                    decoder_output sink={d,capacity,0};size_t used=0;
                    int strict=xz_json_decode_visit(&events,reference->tokens[v].start,reference->tokens[v].end,1,decoded,&sink,&used);
                    int forbidden=0;for(size_t z=reference->tokens[v].start;z+5<reference->tokens[v].end;z++){
                        if(raw[z]=='\\'&&raw[z+1]=='u'){char hex[5];memcpy(hex,raw+z+2,4);hex[4]=0;unsigned long cp=strtoul(hex,NULL,16);
                            if(!cp||(cp>=0xd800&&cp<=0xdfff))forbidden=1;}
                        if(raw[z]=='\\')z++;
                    }
                    assert(forbidden?strict==-1:strict==0);decoded_count++;
                }
                k=reference->tokens[v].next_sibling;
            }
        }
        free(key);free(a);free(b);free(d);
    }
    printf("{\"legacy_equal\":true,\"syntax_result\":%d,\"stream_result\":%d,\"tokens\":%d,\"events\":%d,\"read_chunks\":%zu,\"reader_buffer\":%zu,\"decoded_strings\":%u}\n",before,streamed,reference->token_count,o->count,o->reads,sizeof(o->cache),decoded_count);
    close(o->fd);free(raw);free(reference);free(current);free(o);return 0;
}
