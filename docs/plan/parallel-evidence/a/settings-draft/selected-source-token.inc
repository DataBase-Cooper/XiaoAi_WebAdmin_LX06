/* Included inside the ORIGINAL selected source owner, after its private
 * profile declaration; no caller-constructed identity or duplicate parser. */
#include "selected-source-process.h"
struct selected_source_token {
 struct selected_source_token *next;
 struct eo_saved_source *source;struct eo_owner *objects;
 struct selected_script_profile *profile;
 const void *transport_owner,*consumer;
 uint64_t profile_incarnation;
 struct eo_origin origin;
 struct selected_source_state state;
 int dispatch_invalid;
};
_Static_assert(sizeof(struct selected_source_token)<1024,"bounded original source observer");
static void selected_source_profile_closed(struct selected_script_profile *p,int clean){
 if(!p||!selected_source_local(p->source))return;
 for(struct selected_source_token *t=p->source->tokens;t;t=t->next)
  if(t->profile==p&&t->profile_incarnation==p->profile_incarnation){
   t->state.ca_descriptor=clean?SELECTED_SOURCE_CLOSED:SELECTED_SOURCE_UNKNOWN;
   t->state.retired=1;t->state.dispatch_current=0;t->dispatch_invalid=1;t->profile=NULL;
  }
}
static void selected_source_disposed(struct eo_saved_source *s,int clean){
 if(!selected_source_local(s))return;
 struct selected_source_token *t=s->tokens;
 while(t){struct selected_source_token *next=t->next;
  t->state.source_descriptors=clean?SELECTED_SOURCE_CLOSED:SELECTED_SOURCE_UNKNOWN;
  t->state.original_hold=clean?0:-1;t->state.retired=1;t->state.dispatch_current=0;
  t->dispatch_invalid=1;t->source=NULL;t->profile=NULL;t->next=NULL;t=next;
 }
 s->tokens=NULL;s->token_count=0;
}
struct selected_source_token *selected_script_token_open(struct selected_script_profile *p,
 const void *transport_owner,uint64_t run,uint64_t epoch,const void *consumer){
 if(!p||!consumer||!transport_owner||!run||!epoch||!p->attached||
  !p->capture_incarnation||p->capture_run!=run||p->capture_epoch!=epoch||
  !selected_source_local(p->source)||p->source->family!=1||p->source->token_count>=16||
  selected_script_current(p)!=1)return NULL;
 uint64_t incarnation=selected_source_next();if(!incarnation)return NULL;
 struct selected_source_token *t=calloc(1,sizeof(*t));if(!t)return NULL;
 struct eo_saved_source *s=p->source;t->source=s;t->objects=s->owner;t->profile=p;
 t->transport_owner=transport_owner;t->consumer=consumer;t->profile_incarnation=p->profile_incarnation;t->origin=p->origin;
 t->state.issuer_pid=s->token_process;t->state.source_incarnation=s->token_incarnation;
 t->state.capture_incarnation=p->capture_incarnation;t->state.token_incarnation=incarnation;
 t->state.run=run;t->state.epoch=epoch;t->state.revision=p->origin.revision;
 memcpy(t->state.script_sha256,p->origin.script,65);memcpy(t->state.settings_sha256,p->origin.settings,65);memcpy(t->state.carrier_sha256,p->origin.flow,65);
 t->state.source_descriptors=SELECTED_SOURCE_OPEN;t->state.ca_descriptor=SELECTED_SOURCE_OPEN;t->state.original_hold=1;
 t->next=s->tokens;s->tokens=t;s->token_count++;return t;
}
void selected_script_tokens_retire(struct selected_script_profile *p,const void *transport_owner,uint64_t run,uint64_t epoch){
 if(!p||!selected_source_local(p->source))return;
 for(struct selected_source_token *t=p->source->tokens;t;t=t->next)
  if(t->profile==p&&t->profile_incarnation==p->profile_incarnation&&
   t->transport_owner==transport_owner&&t->state.run==run&&t->state.epoch==epoch){
   t->state.retired=1;t->state.dispatch_current=0;t->dispatch_invalid=1;
  }
}
int selected_source_token_inspect(struct selected_source_token *t,const void *consumer,struct selected_source_state *out){
 if(!t||!consumer||!out||consumer!=t->consumer||t->state.issuer_pid!=(int64_t)getpid()||
  !selected_source_process_current())return -1;
 if(t->source){struct eo_saved_source *s=t->source;
  int original=selected_source_local(s)&&s->token_incarnation==t->state.source_incarnation&&s->owner==t->objects&&eo_same(&s->owner->origin,&t->origin);
  t->state.original_hold=original?!!s->owner->in_flight:-1;
  struct selected_script_profile *p=s->selected;
  int current=original&&!t->state.retired&&!t->dispatch_invalid&&p&&p==t->profile&&
   p->profile_incarnation==t->profile_incarnation&&p->capture_incarnation==t->state.capture_incarnation&&
   p->capture_run==t->state.run&&p->capture_epoch==t->state.epoch&&selected_script_current(p)==1;
  if(!current)t->dispatch_invalid=1;t->state.dispatch_current=current;
 }
 *out=t->state;return 1;
}
int selected_source_token_free(struct selected_source_token *t,const void *consumer){
 if(!t||!consumer||consumer!=t->consumer||t->state.issuer_pid!=(int64_t)getpid()||
  !selected_source_process_current())return -1;
 if(t->source){struct eo_saved_source *s=t->source;
  if(!selected_source_local(s)||s->token_incarnation!=t->state.source_incarnation||!s->token_count)return -1;
  struct selected_source_token **at=&s->tokens;while(*at&&*at!=t)at=&(*at)->next;if(!*at)return -1;
  *at=t->next;s->token_count--;
 }
 eo_zero(t,sizeof(*t));free(t);return 0;
}
