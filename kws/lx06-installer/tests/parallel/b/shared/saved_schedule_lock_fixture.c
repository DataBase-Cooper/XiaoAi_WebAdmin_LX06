/* Same real settings root, original retained loader/lock and typed consumer.
 * No scheduler/idle/resource grant is manufactured for these lock tests. */
#define _GNU_SOURCE
#include "app-extension-objects.h"
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <openssl/sha.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

static struct eo_owner *owners[2];
static struct eo_saved_source sources[2];
static const char *root;
static int digest(const void *raw,size_t n,char out[65]){
    unsigned char bytes[32];static const char hex[]="0123456789abcdef";
    assert(SHA256(raw,n,bytes));for(unsigned i=0;i<32;i++){out[2*i]=hex[bytes[i]>>4];out[2*i+1]=hex[bytes[i]&15];}out[64]=0;return 1;
}
static int nfc(void *p,const char *s){(void)p;(void)s;return 1;}
static int load(unsigned slot,int shared,const struct eo_saved_source *donor,int other,int family,uint64_t revision){
    int parent=open(root,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(parent>=0);
    const char *entries[]={"scripts",other?"other-settings":"settings","carriers"};
    const char *names0[]={"first.sh","first.json","first.json"};
    const char *names1[]={"second.sh","second.json","second.json"};
    const char *const *names=slot?names1:names0;
    int directories[3],parents[]={parent,parent,parent};
    for(unsigned i=0;i<3;i++){directories[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(directories[i]>=0);}
    int rc=shared?eo_saved_schedule_load_locked(&sources[slot],owners[slot],directories,parents,entries,names,revision,digest,nfc,NULL,donor):
        family==2?eo_saved_schedule_load(&sources[slot],owners[slot],directories,parents,entries,names,revision,digest,nfc,NULL):
        eo_saved_load(&sources[slot],owners[slot],directories,parents,entries,names,revision,digest,nfc,NULL);
    for(unsigned i=0;i<3;i++)close(directories[i]);close(parent);return rc;
}
static int consume(void *context,const struct eo_view *view,const struct eo_origin *origin){
    (void)origin;struct eo_task task;assert(!eo_task_at(view,0,&task));
    assert(!strcmp(task.id,context));return 1;
}
static void check_consumer(unsigned slot){
    struct eo_clock clock={1,1,INT64_C(1794362400000),100};
    assert(eo_schedule_consume(owners[slot],&owners[slot]->origin,&clock,consume,slot?"second":"first")==1);
}
static void probe_lock(int available){
    char path[2048];assert(snprintf(path,sizeof path,"%s/settings/.lock",root)>0);
    int fd=open(path,O_RDWR|O_NOFOLLOW);assert(fd>=0);
    errno=0;int rc=flock(fd,LOCK_EX|LOCK_NB),saved=errno;
    assert(available?rc==0:(rc==-1&&(saved==EWOULDBLOCK||saved==EAGAIN)));
    close(fd);
}
static void modify(const char *name,int replace){
    char path[2048],old[2048];assert(snprintf(path,sizeof path,"%s/%s",root,name)>0);
    if(replace){assert(snprintf(old,sizeof old,"%s.old",path)>0&&!rename(path,old));}
    int fd=open(path,O_WRONLY|O_APPEND|(replace?O_CREAT|O_EXCL:0),0600);
    assert(fd>=0&&write(fd," ",1)==1&&!close(fd));
}
int main(int argc,char **argv){
    assert(argc==3);root=argv[1];int mode=atoi(argv[2]);
    for(unsigned i=0;i<2;i++){owners[i]=eo_new();assert(owners[i]);}
    assert(!load(0,0,NULL,0,mode==9?1:2,1));probe_lock(0);
    if(mode==1||mode==2||mode==3||mode==4||mode==7||mode==9||mode==10||mode==11){
        struct eo_saved_source fake={0};const struct eo_saved_source *donor=&sources[0];
        struct eo_origin prior={0};
        if(mode==2)donor=&fake;
        if(mode==3)modify("settings/.lock",1);
        if(mode==4)modify("scripts/first.sh",0);
        if(mode==10)donor=NULL;
        if(mode==11){fake=sources[0];donor=&fake;}
        if(mode==7){
            const char *old="{\"version\":1,\"items\":[]}";prior.revision=1;
            digest("old",3,prior.script);digest("{}",2,prior.settings);digest(old,strlen(old),prior.flow);
            assert(!eo_load(owners[1],old,strlen(old),2,&prior,nfc,NULL));
        }
        assert(load(1,1,donor,mode==1,2,mode==7?2:1)==-1&&!sources[1].active&&!owners[1]->schedule_source&&!owners[1]->busy);
        if(mode==7)assert(owners[1]->view&&eo_same(&prior,&owners[1]->origin)&&owners[1]->last==1);
        if(mode!=3&&mode!=4&&mode!=9){assert(eo_saved_current(&sources[0],&owners[0]->origin)==1);check_consumer(0);}
        assert(!eo_saved_close(&sources[0]));probe_lock(1);goto done;
    }
    /* Independent fresh acquisition still refuses the actual incumbent lock. */
    assert(load(1,0,NULL,0,2,1)==-1&&!sources[1].active);
    assert(!load(1,1,&sources[0],0,2,1));
    assert(sources[0].lock!=sources[1].lock&&(fcntl(sources[1].lock,F_GETFD)&FD_CLOEXEC));
    assert(sources[0].lock_stat.st_ino==sources[1].lock_stat.st_ino);
    assert(strcmp(owners[0]->origin.script,owners[1]->origin.script)&&strcmp(owners[0]->origin.settings,owners[1]->origin.settings));
    check_consumer(0);check_consumer(1);probe_lock(0);
    if(mode==6){
        for(unsigned i=0;i<2;i++){
            assert(!eo_hold(owners[i],&owners[i]->origin));
            assert(eo_saved_close(&sources[i])==-1&&sources[i].active&&owners[i]->in_flight);
            assert(eo_revoke(owners[i])==-1);
        }
        probe_lock(0);
        puts("{\"same_settings_root\":true,\"shared_sources\":2,\"held\":2,\"released\":false}");return 0;
    }
    unsigned first=mode==5?1:0,remaining=1-first;
    assert(!eo_saved_close(&sources[first])&&!owners[first]->view);probe_lock(0);
    assert(eo_saved_current(&sources[remaining],&owners[remaining]->origin)==1);check_consumer(remaining);
    assert(!eo_saved_close(&sources[remaining])&&!owners[remaining]->view);probe_lock(1);
    /* Last actual close released the EX lock and retained revision high water. */
    assert(!load(0,0,NULL,0,2,2));probe_lock(0);assert(!eo_saved_close(&sources[0]));probe_lock(1);
done:
    for(unsigned i=0;i<2;i++)eo_free(owners[i]);
    printf("{\"mode\":%d,\"same_settings_root\":true,\"original_new_load_preserved\":true,\"lock_released\":true}\n",mode);return 0;
}
