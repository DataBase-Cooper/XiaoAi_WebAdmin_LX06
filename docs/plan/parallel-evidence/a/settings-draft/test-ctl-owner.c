/* Private host fixture: fault injection and native sanitizer exercise. */
#define _GNU_SOURCE
#ifndef LX06_SETTINGS_DRAFT_FIXTURE
#error "T24 fixture-only"
#endif
#include "ctl-config.h"
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
struct ctl_revision;
typedef int (*ctl_candidate_audit)(const char *,void *);
typedef int (*ctl_owner_gate)(void *);
typedef int (*ctl_declaration_audit)(const struct cfg *,void *);
int ctl_owner_load(int,const char *,struct ctl_revision **,char *);
int ctl_owner_apply(int,const char *,const struct ctl_revision *,const char *,size_t,int,
                    ctl_candidate_audit,void *,char *);
int ctl_owner_apply_guarded(int,const char *,const struct ctl_revision *,const char *,size_t,int,
                           ctl_candidate_audit,void *,ctl_owner_gate,void *,char *);
int ctl_owner_apply_reviewed(int,const char *,const struct ctl_revision *,const char *,size_t,int,
                            ctl_candidate_audit,void *,ctl_owner_gate,void *,
                            ctl_declaration_audit,void *,char *);
void ctl_owner_release(struct ctl_revision *);
static int fault,script_dir,audits;
static int gate_stopped,gates;
static const char *script_name;
int __real_fsync(int);
int __real_renameat(int,const char *,int,const char *);
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    if(S_ISREG(st.st_mode)) {
        if(fault==5) gate_stopped=1;
        if(fault==1) { errno=EIO; return -1; }
        if(fault==4) {
            /* A reupload after audit, while the temp candidate is being
             * fsynced: the final pre-rename revision guard must catch it. */
            int f=openat(script_dir,script_name,O_WRONLY|O_APPEND|O_NOFOLLOW);
            assert(f>=0); assert(write(f,"#",1)==1); close(f); fault=0;
        }
    }
    if(fault==3&&S_ISDIR(st.st_mode)) { errno=EIO; return -1; }
    if(fault==8&&S_ISDIR(st.st_mode)) { gate_stopped=1; errno=EIO; return -1; }
    return __real_fsync(fd);
}
int __wrap_renameat(int a,const char *b,int c,const char *d) {
    if(fault==2) { errno=EIO; return -1; }
    return __real_renameat(a,b,c,d);
}
static int audit(const char *candidate,void *ctx) {
    (void)ctx; audits++;
    if(fault==6) gate_stopped=1;
    assert(strstr(candidate,"offline_unverified"));
    assert(!strstr(candidate,"fixture_opaque"));
    return 0; /* C harness exercises ownership; real validation is in Python. */
}
static int gate(void *ctx) { (void)ctx; gates++; return gate_stopped?-1:0; }
static int declarations(const struct cfg *candidate,void *ctx) {
    int *calls=ctx; (*calls)++;
    struct cfg_bridge_app view;
    assert(!cfg_bridge_app_view(candidate,"demo",CFG_SESSION_COMMAND,&view));
    assert(!strcmp(view.app,"demo"));
    assert(!strcmp(cfg_bridge_app_name(candidate,0),"demo"));
    assert(!strcmp(cfg_bridge_app_name(candidate,1),"other"));
    assert(!cfg_bridge_app_name(candidate,2));
    assert(!cfg_bridge_app_name(candidate,SIZE_MAX));
    assert(!cfg_bridge_app_name(NULL,0));
    assert(!strcmp(cfg_ctl_row(candidate,"demo",0),"go => stop"));
    /* The private pointer is borrowed only for this synchronous call. */
    return *calls==2?-1:0;
}
int main(int argc,char **argv) {
    assert(argc==4); script_dir=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    assert(script_dir>=0); script_name=argv[2];
    int mode=atoi(argv[3]); char out[CFG_BYTES+1]; struct ctl_revision *r=NULL;
    assert(!ctl_owner_load(script_dir,script_name,&r,out)); assert(r);
    const char *request="{\"version\":1,\"values\":{\"LX06-DEMO-CTL\":\"go => stop\"}}";
    if(mode>=5) {
        if(mode==6) {
            /* Preseed the SAME value: no-op still runs its final gate. */
            assert(!ctl_owner_apply(script_dir,script_name,r,request,strlen(request),0,audit,NULL,out));
            audits=0;
        }
        if(mode==7) gate_stopped=1;
        fault=mode; memset(out,'x',sizeof(out));
        int rc=ctl_owner_apply_guarded(script_dir,script_name,r,request,strlen(request),0,
                                       audit,NULL,gate,NULL,out);
        assert(rc==(mode==8?1:-4));
        assert(audits==(mode==7?0:1)); assert(gates==(mode==7?1:2));
        for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    } else if(mode) {
        memset(out,'x',sizeof(out)); fault=mode;
        int rc=ctl_owner_apply(script_dir,script_name,r,request,strlen(request),0,audit,NULL,out);
        assert(rc==(mode==3?1:mode==4?-2:-1)); assert(audits==1);
        for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    } else {
        /* Every request truncation fails before owner audit and preserves the
         * output. No truth from a prior candidate is reusable as a receipt. */
        for(size_t n=0;n<strlen(request);n++) {
            memset(out,'x',sizeof(out));
            assert(ctl_owner_apply(script_dir,script_name,r,request,n,0,audit,NULL,out)<0);
            for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
        }
        assert(audits==0);
        for(int i=0;i<20;i++) {
            assert(!ctl_owner_apply(script_dir,script_name,r,request,strlen(request),0,audit,NULL,out));
            assert(strstr(out,"go => stop"));
            ctl_owner_release(r); r=NULL;
            assert(!ctl_owner_load(script_dir,script_name,&r,out));
        }
        assert(audits==20);
        int calls=0;
        assert(!ctl_owner_apply_reviewed(script_dir,script_name,r,request,strlen(request),0,
                                         audit,NULL,NULL,NULL,declarations,&calls,out));
        /* A rejected declaration review on the same no-op must still fail
         * atomically, rather than reuse the successful earlier report. */
        memset(out,'x',sizeof(out));
        assert(ctl_owner_apply_reviewed(script_dir,script_name,r,request,strlen(request),0,
                                        audit,NULL,NULL,NULL,declarations,&calls,out)==-3);
        assert(calls==2);
        for(size_t i=0;i<sizeof(out);i++) assert(out[i]=='x');
    }
    ctl_owner_release(r); close(script_dir); return 0;
}
