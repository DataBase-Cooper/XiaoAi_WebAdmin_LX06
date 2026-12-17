/* Actual retained loader, current/typed consumers and original shared lock. */
#define _GNU_SOURCE
#include "app-extension-objects.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <openssl/sha.h>
#include <sys/file.h>
#include <unistd.h>
static int digest(const void *raw,size_t n,char out[65]){
    unsigned char bytes[32];static const char hex[]="0123456789abcdef";
    assert(SHA256(raw,n,bytes));for(unsigned i=0;i<32;i++){out[2*i]=hex[bytes[i]>>4];out[2*i+1]=hex[bytes[i]&15];}out[64]=0;return 1;
}
static int nfc(void *p,const char *s){(void)p;(void)s;return 1;}
static int consumed;
static int consume(void *context,const struct eo_view *view,const struct eo_origin *origin){
    (void)origin;int flow=*(int *)context;
    if(flow)assert(view->flows>=0);
    else {struct eo_task task;assert(!eo_task_at(view,0,&task)&&!strcmp(task.id,"one"));}
    consumed++;return 1;
}
static void probe(int dir,int available){
    int fd=openat(dir,".lock",O_RDWR|O_NOFOLLOW);assert(fd>=0);errno=0;
    int rc=flock(fd,LOCK_EX|LOCK_NB);assert(available?rc==0:(rc==-1&&(errno==EAGAIN||errno==EWOULDBLOCK)));close(fd);
}
int main(int argc,char **argv){
    assert(argc==7);int mode=atoi(argv[5]),reject=atoi(argv[6]),flow=mode==1;
    int parent=open(argv[1],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts","settings","carriers"},*names[]={argv[2],argv[3],argv[4]};
    int directories[3],parents[]={parent,parent,parent};for(unsigned i=0;i<3;i++){directories[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(directories[i]>=0);}
    struct eo_saved_source source={0},donor={0};struct eo_owner *owner=eo_new(),*prior=eo_new();assert(owner&&prior);
    struct eo_origin before={.revision=1};const char *empty="{\"version\":1,\"items\":[]}";
    digest("old",3,before.script);digest("{}",2,before.settings);digest(empty,strlen(empty),before.flow);
    if(reject)assert(!eo_load(owner,empty,strlen(empty),2,&before,nfc,NULL));
    if(mode==2){const char *oldnames[]={"donor.sh","donor.json","donor.json"};assert(!eo_saved_schedule_load(&donor,prior,directories,parents,entries,oldnames,1,digest,nfc,NULL));}
    int rc=mode==2?eo_saved_schedule_load_locked(&source,owner,directories,parents,entries,names,2,digest,nfc,NULL,&donor):
        flow?eo_saved_load(&source,owner,directories,parents,entries,names,2,digest,nfc,NULL):
        eo_saved_schedule_load(&source,owner,directories,parents,entries,names,2,digest,nfc,NULL);
    if(reject){assert(rc==-1&&!source.active&&!owner->busy&&owner->view&&eo_same(&owner->origin,&before)&&owner->last==1);probe(directories[1],1);}
    else {
        assert(!rc&&eo_saved_current(&source,&owner->origin)==1);probe(directories[1],0);
        for(unsigned i=0;i<3;i++)assert(!strcmp(source.name[i],names[i]));
        if(mode==2){assert(!eo_saved_close(&donor));probe(directories[1],0);}
        struct eo_clock clock={1,1,INT64_C(1794362400000),100};
        assert((flow?eo_consume(owner,&owner->origin,consume,&flow):eo_schedule_consume(owner,&owner->origin,&clock,consume,&flow))==1&&consumed==1);
        int fd=openat(directories[1],names[1],O_WRONLY|O_APPEND|O_NOFOLLOW);assert(fd>=0&&write(fd," ",1)==1&&!close(fd));
        assert(eo_saved_current(&source,&owner->origin)==0);
        if(!flow)assert(eo_schedule_consume(owner,&owner->origin,&clock,consume,&flow)==-1&&consumed==1);
        assert(!eo_saved_close(&source));probe(directories[1],1);
    }
    printf("{\"name_lengths\":[%zu,%zu,%zu],\"family\":%d,\"shared\":%s,\"rejected\":%s,\"typed_consumed\":%d,\"stale_refused\":%s}\n",strlen(names[0]),strlen(names[1]),strlen(names[2]),flow?1:2,mode==2?"true":"false",reject?"true":"false",consumed,reject?"false":"true");
    eo_free(owner);eo_free(prior);for(unsigned i=0;i<3;i++)close(directories[i]);close(parent);return 0;
}
