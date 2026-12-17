/* Synthetic original writer fixture; no HTTP registration or execution. */
static int ddt_fault,ddt_cancel,ddt_consumed,ddt_finished,ddt_copied;
static struct cfg *ddt_cfg;
static struct decl_table *ddt_table;
void ddr_test_fault(int n) {ddt_fault=n;ddt_cancel=0;}
int ddr_test_stat(int n) {
    return n==0?(web_active!=NULL||ddr_active!=NULL):
        n==1?ddt_consumed:n==2?ddt_finished:ddt_copied;
}
size_t ddr_test_size(int n) {return n?sizeof(struct decl_table):sizeof(struct cfg);}
static int ddt_gate(void *ctx) {(void)ctx;return ddt_cancel;}
static int ddt_locked(void) {
    int dir=cfg_store_open(0),lock=dir<0?-1:openat(dir,".lock",O_WRONLY|O_CLOEXEC);
    int rc=lock>=0&&flock(lock,LOCK_EX|LOCK_NB)<0&&errno==EWOULDBLOCK?0:-1;
    if(lock>=0) close(lock);
    if(dir>=0) close(dir);
    return rc;
}
static int ddt_session(const char *script,const char *app,enum cfg_session_kind *kind,void *ctx) {
    (void)script;(void)app;(void)ctx;*kind=CFG_SESSION_COMMAND;return 0;
}
static int ddt_consume(const char *name,const struct cfg *cfg,const struct decl_table *table,
        const char *record,size_t length,void *ctx) {
    (void)name;(void)ctx;
    if(directory_declaration_current()||ddt_locked()||table->source!=cfg||length!=2||memcmp(record,"{}",2)) return -1;
    ddt_consumed++;
    if(ddt_fault==1) return -1;
    if(ddt_cfg) {
        memcpy(ddt_cfg,cfg,sizeof(*cfg));memcpy(ddt_table,table,sizeof(*table));
        ddt_table->source=ddt_cfg;ddt_copied++;
    }
    return 0;
}
static int ddt_finish(void *ctx) {
    (void)ctx;ddt_finished++;
    if(directory_declaration_current()||ddt_locked()) return -1;
    if(ddt_cfg&&ddt_consumed&&ddt_table->source!=ddt_cfg) return -1;
    if(ddt_fault==3) ddt_cancel=1;
    if(ddt_fault==4) {
        struct directory_declaration_summary untouched;
        memset(&untouched,0x5a,sizeof(untouched));
        struct directory_declaration_summary prior=untouched;
        if(!directory_declaration_prepare(2,"nested.sh",NULL,0,ddt_session,ddt_consume,
               ddt_finish,NULL,ddt_gate,NULL,&untouched)||memcmp(&prior,&untouched,sizeof(prior))) abort();
    }
    return ddt_fault==2?-1:0;
}
int ddr_test_attempt(void) {
    struct directory_declaration_summary out;
    memset(&out,0x5a,sizeof(out));struct directory_declaration_summary prior=out;
    const unsigned char raw[]="# LX06-LOCAL-CHANNEL: target\nexit 2\n";
    ddt_consumed=ddt_finished=0;
    int rc=directory_declaration_prepare(1,"audit.sh",raw,sizeof(raw)-1,ddt_session,ddt_consume,
        ddt_finish,NULL,ddt_gate,NULL,&out);
    return rc<0&&!memcmp(&out,&prior,sizeof(out))&&!web_active&&!ddr_active?0:-1;
}
#ifdef DIRECTORY_DECLARATION_REVIEW_RUNNER
#include <assert.h>
static int ddt_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==2);FILE *f=fopen(argv[1],"rb");assert(f);
    assert(!fseek(f,0,SEEK_END));long size=ftell(f);assert(size>0);
    rewind(f);unsigned char *raw=malloc((size_t)size);assert(raw);
    assert(fread(raw,1,(size_t)size,f)==(size_t)size&&!fclose(f));
    ddt_cfg=malloc(sizeof(*ddt_cfg));ddt_table=malloc(sizeof(*ddt_table));assert(ddt_cfg&&ddt_table);
    int before=ddt_fds(),cases=0;
    for(int round=0;round<20;round++) for(int mode=0;mode<4;mode++) {
        ddr_test_fault(mode);ddt_consumed=ddt_finished=0;
        struct directory_declaration_summary out;
        memset(&out,0x5a,sizeof(out));struct directory_declaration_summary prior=out;
        int operation=round%2?2:1;
        int rc=directory_declaration_prepare(operation,"audit.sh",operation==1?raw:NULL,
            operation==1?(size_t)size:0,ddt_session,ddt_consume,ddt_finish,NULL,ddt_gate,NULL,&out);
        /* Empty removal has no consume failure point; finish still runs. */
        int refused=mode>=2||(mode==1&&ddt_consumed);
        assert(rc==(refused?-1:0));
        if(refused) assert(!memcmp(&out,&prior,sizeof(out)));
        else assert(out.projections==(size_t)ddt_consumed);
        assert(!web_active&&!ddr_active&&directory_declaration_current()<0&&ddt_fds()==before);
        assert(access(LOCKFILE,F_OK));cases++;
    }
    ddr_test_fault(4);assert(!ddr_test_attempt());
    free(ddt_cfg);free(ddt_table);free(raw);
    printf("directory preparations=%d; original lock/records; atomic failures; copied loans; FD stable\n",cases);
    return 0;
}
#endif
