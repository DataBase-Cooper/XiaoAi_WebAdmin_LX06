/* Pure synthetic per-record read/clock fixture. No source path is accepted. */
#include "src/kmsg-numeric.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>

struct step{const char *text;int error;};
struct fixture{struct step steps[8];unsigned used,at;uint64_t clock,clock_step;int clock_failure;};
static ssize_t read_fixture(void *v,void *out,size_t n){
 struct fixture *f=v;
 if(f->at>=f->used){errno=EAGAIN;return -1;}
 const struct step *s=&f->steps[f->at++];
 if(s->error){errno=s->error;return -1;}
 if(!s->text)return 0;
 size_t z=strlen(s->text);if(z>n){errno=EINVAL;return -1;}
 memcpy(out,s->text,z);return (ssize_t)z;
}
static int clock_fixture(void *v,uint64_t *out){
 struct fixture *f=v;if(f->clock_failure)return -1;
 f->clock+=f->clock_step;*out=f->clock;return 0;
}
static void add(struct fixture *f,const char *p){f->steps[f->used++]=(struct step){p,0};}
static void error(struct fixture *f,int e){f->steps[f->used++]=(struct step){0,e};}
int main(int argc,char **argv){
 if(argc!=2)return 9;
 unsigned which=(unsigned)strtoul(argv[1],0,10);
 struct fixture f={0};f.clock=1000000;f.clock_step=10;
 struct kn_options o={12,120,1,1,KN_SCAN_RECORDS,KN_SCAN_MS};
 switch(which){
 case 0:o.after=0;o.clock_anchor=0;
  add(&f,"4,10,100,-;fixture invoked oom-killer: example\n");
  add(&f,"3,11,110,-;Killed process 123 (fixture)\n");add(&f,"6,12,120,-;normal\n");break;
 case 1:
  add(&f,"4,10,100,-;fixture invoked oom-killer: example\n");
  add(&f,"3,11,110,-;Killed process 123 (fixture)\n");
  add(&f,"6,12,120,-;normal\n");add(&f,"6,13,130,-;normal\n");break;
 case 2:add(&f,"6,12,120,-;normal\n");
  add(&f,"4,13,130,-;fixture invoked oom-killer: example\n");add(&f,"3,14,140,-;Killed process 999 (fixture)\n");break;
 case 3:add(&f,"6,15,150,-;normal\n");break;
 case 4:o.after=0;o.clock_anchor=0;add(&f,"6,10,100,-;normal\n");add(&f,"6,12,120,-;normal\n");break;
 case 5:error(&f,EPIPE);add(&f,"6,13,130,-;normal\n");break;
 case 6:add(&f,"6,12,120,-;normal\n");add(&f,"bad header\n");break;
 case 7:error(&f,EINVAL);break;
 case 8:error(&f,EACCES);break;
 case 9:o.max_records=1;add(&f,"6,12,120,-;normal\n");add(&f,"6,13,130,-;normal\n");break;
 case 10:f.clock_step=300000;add(&f,"6,13,130,-;normal\n");break;
 case 11:add(&f,"6,1,10,-;normal\n");add(&f,"6,2,20,-;normal\n");break;
 case 12:add(&f,"6,13,100,-;normal\n");break;
 case 13:error(&f,EINTR);add(&f,"6,12,120,-;normal\n");add(&f,"6,13,130,-;normal\n");break;
 case 14:break;
 case 15:add(&f,"6,13,130,-;normal\n");add(&f,"6,13,140,-;normal\n");break;
 case 16:add(&f,"6,13,130,-;normal\n");add(&f,"6,14,129,-;normal\n");break;
 case 17:add(&f,"4,13,130,-;BUG: synthetic\n");add(&f,"0,14,140,-;Kernel panic - not syncing: synthetic\n");break;
 case 18:add(&f,"6,13,130,-;Killed process nope invoked oom fake\n");break;
 case 19:add(&f,"6,13,130,-,future=1;normal\n");break;
 case 20:add(&f,"6,18446744073709551616,130,-;normal\n");break;
 case 21:add(&f,"6,13,,-;normal\n");break;
 case 22:add(&f,"6,13,130,-;Killed process 999 (fixture without timestamp in body)\n");break;
 case 23:add(&f,"6,11,110,-;Killed process 999 (fixture without timestamp in body)\n");add(&f,"6,12,120,-;normal\n");break;
 case 24:error(&f,EMSGSIZE);break;
 case 25:add(&f,0);break;
 case 26:f.clock_failure=1;break;
 case 27:add(&f,"6,10,100,-;normal\n");add(&f,"6,12,120,-;normal\n");add(&f,"6,13,130,-;normal\n");break;
 case 28:add(&f,"6,12,120,-;normal\n");add(&f,"6,14,140,-;normal\n");break;
 case 29:error(&f,EPIPE);error(&f,EPIPE);error(&f,EPIPE);error(&f,EPIPE);break;
 case 30:{static char large[KN_RECORD_MAX+20];memset(large,'x',sizeof(large));large[sizeof(large)-1]=0;add(&f,large);break;}
 case 31:{static char header[200];memset(header,'1',sizeof(header));header[sizeof(header)-1]=0;add(&f,header);break;}
 case 32:add(&f,"6,13,130,;normal\n");break;
 case 33:add(&f,"14,13,130,-;Killed process 999 (userspace text)\n");break;
 case 34:add(&f,"191,13,130,-;BUG: userspace quoted text\n");break;
 default:return 9;
 }
 struct kn_result s;kn_init(&s,&o);s.source_opened=1;
 struct kn_io io={read_fixture,clock_fixture,&f};kn_scan(&s,&o,&io);kn_print(&s);return kn_status(&s);
}
