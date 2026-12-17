/* Read-only, finite /dev/kmsg cursor. It never opens /proc/kmsg, writes to the
 * kernel, seeks/clears the ring, starts a thread, forks, or opens a socket.
 * Each read is a whole kmsg record; even one malformed record means incomplete
 * evidence. Event counters in after mode include only seq > the trusted cursor.
 */
#define _GNU_SOURCE
#include "kmsg-numeric.h"
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static int decimal(const char *s,size_t n,uint64_t *out){
 if(!n)return -1;
 uint64_t value=0;
 for(size_t i=0;i<n;i++){
  if(s[i]<'0'||s[i]>'9')return -1;
  unsigned d=(unsigned)(s[i]-'0');if(value>(UINT64_MAX-d)/10)return -1;
  value=value*10+d;
 }
 *out=value;return 0;
}
struct record{uint64_t seq,us;const char *body;size_t bytes;int kernel;};
static int parse(const char *p,size_t n,struct record *r){
 const char *semi=memchr(p,';',n<128?n:128);if(!semi)return -1;
 const char *a=memchr(p,',',(size_t)(semi-p));if(!a)return -1;
 const char *b=memchr(a+1,',',(size_t)(semi-a-1));if(!b)return -1;
 const char *c=memchr(b+1,',',(size_t)(semi-b-1));if(!c||c+1==semi)return -1;
 uint64_t pri;
 if(decimal(p,(size_t)(a-p),&pri)||pri>191||
    decimal(a+1,(size_t)(b-a-1),&r->seq)||decimal(b+1,(size_t)(c-b-1),&r->us))return -1;
 /* Flags and future header extensions are bounded printable metadata. */
 for(const char *x=c+1;x<semi;x++)if((unsigned char)*x<33||(unsigned char)*x>126)return -1;
 r->kernel=(pri>>3)==0;r->body=semi+1;r->bytes=n-(size_t)(r->body-p);
 if(memchr(r->body,0,r->bytes))return -1;
 return 0;
}
static int contains(const struct record *r,const char *needle,int digit){
 size_t n=strlen(needle);if(n>r->bytes)return 0;
 for(size_t i=0;i<=r->bytes-n;i++)if(!memcmp(r->body+i,needle,n)){
  if(!digit||(i+n<r->bytes&&r->body[i+n]>='0'&&r->body[i+n]<='9'))return 1;
 }
 return 0;
}
static void classify(struct kn_result *s,const struct record *r){
 s->oom_invoked+=contains(r,"invoked oom-killer:",0)||contains(r,"oom-kill:",0);
 s->oom_killed+=contains(r,"Killed process ",1);
 s->kernel_fault+=contains(r,"BUG:",0)||contains(r,"Oops:",0)||
  contains(r,"Unable to handle kernel",0)||contains(r,"Unable to handle paging request",0)||
  contains(r,"Internal error:",0)||contains(r,"kernel BUG at ",0)||contains(r,"general protection fault",0);
 s->panic+=contains(r,"Kernel panic - not syncing:",0)||contains(r,"Kernel panic:",0);
}
void kn_init(struct kn_result *s,const struct kn_options *o){
 memset(s,0,sizeof(*s));s->schema=1;s->mode=o->after;
 s->after_seq=o->after_seq;s->clock_anchor_present=o->clock_anchor;s->after_monotonic_us=o->after_us;
}
void kn_scan(struct kn_result *s,const struct kn_options *o,struct kn_io *io){
 char buffer[KN_RECORD_MAX];uint64_t start=0,now=0,previous=0,previous_us=0;int have=0;
 if(io->clock_us(io->context,&start)){s->clock_error=1;return;}
 for(;;){
  if(io->clock_us(io->context,&now)||now<start){s->clock_error=1;break;}
  s->elapsed_us=now-start;
  if(s->elapsed_us>=(uint64_t)o->max_ms*1000||s->scanned_records>=o->max_records){s->limit_reached=1;break;}
  ssize_t n=io->read_record(io->context,buffer,sizeof(buffer));
  if(n<0){
   int error=errno;
   if(error==EAGAIN||error==EWOULDBLOCK){s->reached_end=1;break;}
   if(error==EINTR){s->interrupted_reads++;continue;}
   s->last_errno=(unsigned)error;
   s->read_errors++;
   if(error==EPIPE){s->epipe++;if(s->read_errors<4)continue;}
   if(error==EINVAL||error==EMSGSIZE)s->oversized++;
   break;
  }
  if(n==0){s->read_errors++;break;} /* kmsg end is EAGAIN, not EOF. */
  s->scanned_records++;
  if((size_t)n>sizeof(buffer)){s->oversized++;break;}
  struct record r;
  if(parse(buffer,(size_t)n,&r)){s->malformed++;break;}
  if(!have)s->scan_first_seq=r.seq;
  else if(r.seq<=previous||r.us<previous_us)s->nonmonotonic++;
  uint64_t lower=have?previous:0;
  int gap_check=have;
  if(o->after&&(!have||lower<o->after_seq)){lower=o->after_seq;gap_check=1;}
  if(gap_check&&r.seq>lower&&r.seq-lower>1){s->gap+=r.seq-lower-1;s->gap_events++;}
  s->scan_last_seq=r.seq;previous=r.seq;previous_us=r.us;have=1;
  if(o->after&&r.seq<=o->after_seq){s->ignored_records++;continue;}
  if(o->after&&o->clock_anchor&&r.us<o->after_us)s->timestamp_reset++;
  if(!s->records){s->first_seq=r.seq;s->monotonic_min_us=r.us;s->monotonic_max_us=r.us;}
  s->records++;s->last_seq=r.seq;s->last_monotonic_us=r.us;
  if(r.us<s->monotonic_min_us)s->monotonic_min_us=r.us;
  if(r.us>s->monotonic_max_us)s->monotonic_max_us=r.us;
  if(r.kernel)classify(s,&r);else s->non_kernel_records++;
 }
 if(!io->clock_us(io->context,&now)&&now>=start)s->elapsed_us=now-start;
 else s->clock_error=1;
 s->empty_source=!have;
 if(o->after&&have&&s->scan_last_seq<o->after_seq)s->sequence_reset=1;
 s->complete=s->source_opened&&s->reached_end&&!s->limit_reached&&!s->read_errors&&
  !s->gap_events&&!s->malformed&&!s->oversized&&!s->nonmonotonic&&!s->sequence_reset&&
  !s->timestamp_reset&&!s->clock_error&&!s->empty_source;
}
void kn_print(const struct kn_result *s){
 int comma=0;putchar('{');
#define FIELD(name) do{printf("%s\"" #name "\":%" PRIu64,comma?",":"",s->name);comma=1;}while(0)
 FIELD(schema);FIELD(mode);FIELD(after_seq);FIELD(clock_anchor_present);FIELD(after_monotonic_us);
 FIELD(first_seq);FIELD(last_seq);FIELD(monotonic_min_us);FIELD(monotonic_max_us);FIELD(last_monotonic_us);
 FIELD(scan_first_seq);FIELD(scan_last_seq);FIELD(records);FIELD(scanned_records);FIELD(ignored_records);FIELD(non_kernel_records);
 FIELD(read_errors);FIELD(interrupted_reads);FIELD(last_errno);FIELD(gap);FIELD(gap_events);FIELD(epipe);
 FIELD(malformed);FIELD(oversized);FIELD(nonmonotonic);FIELD(sequence_reset);FIELD(timestamp_reset);
 FIELD(source_opened);FIELD(reached_end);FIELD(limit_reached);FIELD(clock_error);FIELD(empty_source);
 FIELD(elapsed_us);FIELD(complete);FIELD(argument_error);FIELD(oom_invoked);FIELD(oom_killed);FIELD(kernel_fault);FIELD(panic);
#undef FIELD
 puts("}");
}
int kn_status(const struct kn_result *s){
 if(!s->complete||s->argument_error)return 2;
 return s->mode&&(s->oom_invoked||s->oom_killed||s->kernel_fault||s->panic)?1:0;
}
#ifndef KN_NO_MAIN
static ssize_t device_read(void *p,void *out,size_t n){return read(*(int*)p,out,n);}
static int device_clock(void *p,uint64_t *out){
 (void)p;struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec<0)return -1;
 *out=(uint64_t)t.tv_sec*1000000+(uint64_t)t.tv_nsec/1000;return 0;
}
int main(int argc,char **argv){
 struct kn_options o={0,0,0,0,KN_SCAN_RECORDS,KN_SCAN_MS};int bad=0,mode=0;
 for(int i=1;i<argc;i++){
  if(!strcmp(argv[i],"--baseline")&&!mode){mode=1;continue;}
  if(!strcmp(argv[i],"--after-seq")&&!mode&&i+1<argc){mode=1;o.after=1;i++;bad|=decimal(argv[i],strlen(argv[i]),&o.after_seq)!=0;continue;}
  if(!strcmp(argv[i],"--after-monotonic-us")&&!o.clock_anchor&&i+1<argc){o.clock_anchor=1;i++;bad|=decimal(argv[i],strlen(argv[i]),&o.after_us)!=0;continue;}
  uint64_t value;
  if(!strcmp(argv[i],"--max-records")&&i+1<argc){i++;if(decimal(argv[i],strlen(argv[i]),&value)||!value||value>KN_SCAN_RECORDS)bad=1;else o.max_records=(unsigned)value;continue;}
  if(!strcmp(argv[i],"--max-ms")&&i+1<argc){i++;if(decimal(argv[i],strlen(argv[i]),&value)||!value||value>500)bad=1;else o.max_ms=(unsigned)value;continue;}
  bad=1;
 }
 struct kn_result s;kn_init(&s,&o);
 if(bad||!mode||(o.clock_anchor&&!o.after)){s.argument_error=1;kn_print(&s);return 2;}
 int fd=open("/dev/kmsg",O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);
 if(fd<0){s.read_errors=1;s.last_errno=(unsigned)errno;kn_print(&s);return 2;}
 s.source_opened=1;struct kn_io io={device_read,device_clock,&fd};kn_scan(&s,&o,&io);close(fd);kn_print(&s);return kn_status(&s);
}
#endif
