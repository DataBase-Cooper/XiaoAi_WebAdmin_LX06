/* Actual original session/Wire/TASK delivery and private durable inbox.
 * Discovery authentication is a fixture seam, not a TLS/device attestation.
 * No receipt boolean: only the new adapter queries original persisted rows.
 * Missing resource authority is represented by reaped=0, never fabricated. */
#define _GNU_SOURCE
#include "../../../../runtime/dialogue-core/command_owner.h"
#include "../../../../runtime/dialogue-core/bridge/result_delivery.h"
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

typedef struct {
    br_command_owner owner;
    br_session session;br_discovery discovery;br_inbox inbox;br_store store;br_delivery delivery;
    int closes,reaps,proof,fault,associations,reentries,revoked;
} fixture;
static const char command[]="01939000-0000-7000-8000-000000000001";
static const char request[]="{\"action\":\"demo.search\",\"epoch\":7,\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"script_id\":\"fixture\",\"wake_source\":\"local\",\"params\":{\"query\":\"test\"}}";
static int reaped(void *p,uint64_t run,uint64_t epoch,const char *c,const char *task){
    fixture *f=p;assert(run==1&&epoch==7&&!strcmp(c,command)&&!strcmp(task,"task-1"));f->reaps++;return 0;
}
static void closed(void *p,uint64_t run,uint64_t epoch){fixture *f=p;assert(run==1&&epoch==7);f->closes++;}
static int associate(void *p,const br_result *r){
    fixture *f=p;f->associations++;
    if(f->proof){int fault=f->fault;f->fault=0;
        switch(fault){
        case 1:br_caps_forget(&f->discovery.caps);break;
        case 2:f->discovery.describing=1;break;
        case 3:f->discovery.epoch=8;break;
        case 4:f->session.generation++;break;
        case 5:f->session.tickets[0].generation++;break;
        case 6:f->session.tickets[0].task[0]='X';break;
        case 7:f->inbox.rows[0].result.text[0]='X';break;
        case 8:f->store.poisoned=1;break;
        case 9:f->reentries=br_command_owner_receipt(&f->owner,1,7,command,"task-1");break;
        case 10:for(unsigned i=0;i<f->discovery.caps.document.count;i++){
            if(br_json_is(&f->discovery.caps.document,i,"keep")){
                br_text t=br_json_text(&f->discovery.caps.document,i);
                ((unsigned char *)t.data)[0]='K';break;
            }
        }break;
        case 11:f->owner.session=NULL;break;
        case 12:f->inbox.rows[1]=f->inbox.rows[0];f->inbox.count=2;break;
        }
    }
    return !f->revoked&&r->origin==0&&r->epoch==7&&!strcmp(r->command_id,command)&&
        !strcmp(r->task_id,"task-1")&&!strcmp(r->app_version,"fixture-app")&&
        !strcmp(r->hook_version,"fixture-hook");
}
static int sync_associate(void *p,const br_result *r){
    (void)p;return (r->origin==1||r->origin==2)&&r->epoch==7&&!strcmp(r->command_id,command)&&
        !strcmp(r->local.script,"fixture")&&!strcmp(r->local.task,"scheduled")&&r->local.serial==1;
}
static int policy(void *p,const br_result *r,int *audible,unsigned *ttl){
    if(associate(p,r)!=1)return 0;
    *audible=0;*ttl=86400;return 1;
}
static size_t packet(unsigned char wire[8240],unsigned type,uint64_t epoch,uint64_t generation,const char *body){
    size_t n=strlen(body);assert(n<=8192);memset(wire,0,48);wire[0]='D';wire[1]='C';wire[2]='G';wire[3]='1';wire[4]=1;
    wire[6]=(unsigned char)type;wire[8]=(unsigned char)n;wire[9]=(unsigned char)(n>>8);
    for(unsigned i=0;i<8;i++){wire[16+i]=(unsigned char)(epoch>>(8*i));wire[24+i]=(unsigned char)(generation>>(8*i));}
    memcpy(wire+48,body,n);return 48+n;
}
static fixture *start(const char *directory,const char *capsfile,int ack){
    fixture *f=calloc(1,sizeof *f);assert(f);f->store.directory=f->store.lock=-1;
    int fd=open(directory,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(fd>=0);
    assert(br_store_open(&f->store,fd)==0);close(fd);
    assert(br_inbox_open_sync(&f->inbox,&f->store,associate,sync_associate,f)==0);
    unsigned char wire[8240];char caps[8193]={0};FILE *file=fopen(capsfile,"rb");assert(file);
    size_t n=fread(caps,1,8192,file);assert(n>0&&!ferror(file));fclose(file);
    assert(br_discovery_begin(&f->discovery,7,100)==1);
    assert(br_discovery_authenticated(&f->discovery,7,100)==1);
    n=packet(wire,BR_WIRE_READY,7,0,caps);
    assert(br_discovery_receive(&f->discovery,7,100,wire,n)==BR_DISC_CAPS);
    f->owner.session=&f->session;f->owner.inbox=&f->inbox;
    assert(br_session_begin(&f->session,&f->discovery,1,100,(br_session_io){f,br_command_owner_receipt,reaped,closed})==1);
    /* owner is the first member; original io.context and receipt state share
     * that exact address. Other callbacks retain their original fixture owner. */
    size_t written=0;
    assert(br_session_prepare(&f->session,1,7,5,100,request,sizeof request-1,wire,sizeof wire,&written)==1);
    if(ack){
        n=packet(wire,BR_WIRE_GRANT,7,5,"{\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"task_id\":\"task-1\",\"state\":\"started\"}");
        assert(br_session_receive(&f->session,1,7,101,wire,n)==BR_OP_ACK);
    }
    return f;
}
static void result(fixture *f){
    unsigned char wire[8240];
    const char body[]="{\"kind\":\"result\",\"command_id\":\"01939000-0000-7000-8000-000000000001\",\"task_id\":\"task-1\",\"epoch\":7,\"app_version\":\"fixture-app\",\"hook_version\":\"fixture-hook\",\"code\":\"quota_exhausted\",\"text\":\"今日额度已用完\"}";
    size_t n=packet(wire,BR_WIRE_TASK,7,0,body);
    assert(br_session_receive(&f->session,1,7,102,wire,n)==BR_OP_TASK);
    assert(!f->session.terminal&&f->session.owned&&f->session.operation.pending);
    assert(br_delivery_accept(&f->delivery,&f->session.operation,&f->inbox,1000,1,policy,f)==BR_DELIVERY_COMPLETE);
    assert(f->delivery.report.durable==1&&f->inbox.count==1);
    assert(f->inbox.rows[0].result.origin==0&&!strcmp(f->inbox.rows[0].result.text,"今日额度已用完"));
    assert(!f->session.terminal&&f->session.operation.pending); /* TASK alone is not terminal */
}
static void clean(fixture *f){
    const unsigned char *p=(const unsigned char *)&f->owner.scratch;
    for(size_t i=0;i<sizeof f->owner.scratch;i++)assert(!p[i]);
    assert(!f->owner.busy);
}
static void finish(fixture *f){clean(f);br_store_close(&f->store);memset(f,0,sizeof *f);free(f);}
static void absent_then_receipt(const char *dir,const char *caps){
    fixture *f=start(dir,caps,1);
    assert(br_session_ledger(&f->session,1,7,102)==0);assert(!f->session.terminal&&!f->closes&&!f->reaps);clean(f);
    result(f);br_result_row saved=f->inbox.rows[0];f->proof=1;
    assert(br_session_ledger(&f->session,1,7,103)==1);clean(f);
    assert(f->session.terminal&&f->session.owned&&f->session.operation.completed&&!f->session.operation.pending);
    assert(f->inbox.count==1&&!memcmp(&saved,&f->inbox.rows[0],sizeof saved));
    assert(br_session_release(&f->session,1,7,104)==0&&f->session.owned&&f->reaps==1);
    unsigned char wire[8240];size_t n=99;
    assert(br_session_prepare(&f->session,1,7,6,104,request,sizeof request-1,wire,sizeof wire,&n)==BR_OP_INVALID);
    assert(!f->closes&&f->inbox.count==1);puts("original TASK persisted; exact oneway receipt adopted; resource ownership remains held");finish(f);
}
static void proof_fault(const char *dir,const char *caps,int fault){
    fixture *f=start(dir,caps,1);result(f);f->proof=1;f->fault=fault;
    int rc=br_session_ledger(&f->session,1,7,103);
    if(fault==9){assert(rc==1&&f->reentries==BR_INVALID);}
    else{assert(rc==BR_OP_CLOSED&&!f->session.live&&f->session.owned&&!f->session.terminal&&f->closes==1);}
    f->owner.session=&f->session;finish(f);
}
static void local_row(const char *dir,const char *caps,int notice){
    fixture *f=start(dir,caps,1);br_result local={.epoch=7,.origin=1};strcpy(local.command_id,command);
    strcpy(local.local.script,"fixture");strcpy(local.local.task,"scheduled");local.local.serial=1;
    memset(local.local.revision,'a',64);
    int rc=notice?br_inbox_timeout(&f->inbox,&local,1000,1,1,86400):br_inbox_sync_receive(&f->inbox,&local,1000,1,0,86400);
    assert(rc==BR_ACCEPTED||rc==BR_ACCEPTED_SILENT);assert(f->inbox.count==1);
    if(notice){br_result selected;assert(br_inbox_take(&f->inbox,1000,1,1,&selected)==1);assert(br_inbox_finish(&f->inbox,&selected,BR_DONE)==0);}
    f->proof=1;assert(br_session_ledger(&f->session,1,7,103)==0);
    assert(!f->session.terminal&&f->session.owned&&!f->closes&&!f->reaps);finish(f);
}
static void blocked_or_revoked(const char *dir,const char *caps,int blocked){
    fixture *f=start(dir,caps,1);result(f);f->proof=1;
    if(blocked)f->store.poisoned=1;else f->revoked=1;
    assert(br_session_ledger(&f->session,1,7,103)==BR_OP_CLOSED&&f->session.owned&&!f->session.terminal);
    assert(f->closes==1&&!f->reaps);finish(f);
}
static void restored(const char *dir,const char *caps){
    fixture *f=start(dir,caps,1);result(f);br_store_close(&f->store);memset(&f->inbox,0,sizeof f->inbox);
    int fd=open(dir,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(fd>=0);assert(br_store_open(&f->store,fd)==0);close(fd);
    assert(br_inbox_open_sync(&f->inbox,&f->store,associate,sync_associate,f)==0&&f->inbox.count==1);
    f->proof=1;assert(br_session_ledger(&f->session,1,7,103)==1&&f->session.terminal&&f->session.owned);finish(f);
}
static void bad_identity(const char *dir,const char *caps,int fault){
    fixture *f=start(dir,caps,1);result(f);f->proof=1;
    switch(fault){
    case 1:f->inbox.rows[0].result.epoch=8;break;
    case 2:f->inbox.rows[1]=f->inbox.rows[0];f->inbox.count=2;break;
    case 3:f->inbox.count=BR_INBOX_ROWS+1;break;
    case 4:f->inbox.rows[0].result.app_version[0]='X';break;
    case 5:br_store_close(&f->store);break;
    }
    assert(br_session_ledger(&f->session,1,7,103)==BR_OP_CLOSED);
    assert(f->session.owned&&!f->session.terminal&&!f->reaps&&f->closes==1);finish(f);
}
int main(int argc,char **argv){
    assert(argc==4);const char *mode=argv[1],*dir=argv[2],*caps=argv[3];
    if(!strcmp(mode,"receipt"))absent_then_receipt(dir,caps);
    else if(!strcmp(mode,"restore"))restored(dir,caps);
    else if(!strcmp(mode,"local"))local_row(dir,caps,0);
    else if(!strcmp(mode,"notice"))local_row(dir,caps,1);
    else if(!strcmp(mode,"blocked"))blocked_or_revoked(dir,caps,1);
    else if(!strcmp(mode,"revoked"))blocked_or_revoked(dir,caps,0);
    else if(!strncmp(mode,"identity-",9))bad_identity(dir,caps,atoi(mode+9));
    else if(!strncmp(mode,"fault-",6))proof_fault(dir,caps,atoi(mode+6));
    else if(!strcmp(mode,"unacked")){
        fixture *f=start(dir,caps,0);assert(br_session_ledger(&f->session,1,7,102)==BR_OP_INVALID);
        assert(br_command_owner_receipt(&f->owner,1,7,command,"task-1")==BR_INVALID);finish(f);
    }else assert(0);
    puts("PASS original command-bound durable receipt consumer");return 0;
}
