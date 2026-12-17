#include "dispatch-draft.h"
#include <stdio.h>
#include <string.h>
static int init(struct wt1_dispatch *r,const char *text,const char *source,uint64_t owner,uint64_t epoch) {
    char saved[513],normalized[513],saved_source[9];
    if(!r)return -1;
    if(!text || strlen(text)>512 || !owner || !epoch || !source ||
       (strcmp(source,"local") && strcmp(source,"official")) ||
       !lx06_phrase_normalize(text,normalized,sizeof(normalized))) {
        memset(r,0,sizeof(*r));r->match.index=-1;return -1;
    }
    /* A caller may retire/reuse its previous value in place. */
    strcpy(saved,text);strcpy(saved_source,source);
    memset(r,0,sizeof(*r));r->match.index=-1;
    r->owner=owner;r->epoch=epoch;strcpy(r->source,saved_source);strcpy(r->text,saved);return 0;
}
static int script_set(struct wt1_dispatch *r,const char *s) {
    if(!s || !*s || strlen(s)>64 || strspn(s,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")!=strlen(s) || s[0]=='.')return -1;
    strcpy(r->script,s);return 0;
}
int wt1_dispatch_result(struct wt1_dispatch *r,const char *text,const struct lx06_match_candidate *c,int n,const struct lx06_match_result *match,const char *source,uint64_t owner,uint64_t epoch) {
    /* Save before init, including when the caller borrows r->match. */
    struct lx06_match_result copy;
    if(!match) {if(r)init(r,text,source,owner,epoch);return -1;}
    copy=*match;
    if(init(r,text,source,owner,epoch))return -1;
    if(n<0 || n>WT1_DISPATCH_CANDIDATES || (n && !c) || copy.var_count<0 || copy.var_count>4)return -1;
    if(copy.kind!=LX06_MATCH_EXACT && copy.kind!=LX06_MATCH_TEMPLATE) {r->match=copy;return 0;}
    if(copy.index<0 || copy.index>=n || script_set(r,c[copy.index].script))return -1;
    for(int i=0;i<copy.var_count;i++)
        if(!memchr(copy.vars[i].name,0,sizeof(copy.vars[i].name)) ||
           !memchr(copy.vars[i].value,0,sizeof(copy.vars[i].value))) {r->script[0]=0;return -1;}
    r->match=copy;
    r->line=c[r->match.index].line;return 0;
}
int wt1_dispatch_match(struct wt1_dispatch *r,const char *text,const struct lx06_match_candidate *c,int n,const char *source,uint64_t owner,uint64_t epoch) {
    struct lx06_match_result match;
    /* Clear an earlier HIT even on matcher/input failure. */
    if(init(r,text,source,owner,epoch))return -1;
    if(lx06_template_match(text,c,n,&match))return -1;
    return wt1_dispatch_result(r,text,c,n,&match,source,owner,epoch);
}
int wt1_dispatch_legacy(struct wt1_dispatch *r,const char *script,const char *text,const char *source,uint64_t owner,uint64_t epoch) {
    if(init(r,text,source,owner,epoch) || script_set(r,script))return -1;
    r->legacy=1;r->match.kind=LX06_MATCH_EXACT;return 0;
}
int wt1_dispatch_take(struct wt1_dispatch *r,uint64_t owner,uint64_t epoch,int (*execute)(void *,const struct wt1_dispatch *),void *ctx) {
    if(!r || !owner || !epoch || r->owner!=owner || r->epoch!=epoch || r->consumed || !execute || !r->script[0] ||
        (r->match.kind!=LX06_MATCH_EXACT && r->match.kind!=LX06_MATCH_TEMPLATE))return -1;
    /* Consume before entering the existing sink, so reentrant/late delivery cannot launch twice. */
    r->consumed=1;return execute(ctx,r);
}
