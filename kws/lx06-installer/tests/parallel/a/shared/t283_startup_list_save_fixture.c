/* Exercise the source-owned original transaction before entering the already
 * frozen ORIGINAL startup matcher/WINDOW/typed rows/OPEN consumer. */
#ifdef SLS_RUNNER
#define SR_RUNNER 1
#define main sls_consume_main
#include "t283_startup_formal_rows_fixture.c"
#undef main
int main(int argc,char **argv) {
    assert(argc==10);uh_first_init();
    const char *request=argv[6],*fault=argv[9];int expected=atoi(argv[8]);
    struct gen_source *s=gs_native_open_startup_for("demo.sh","demo");assert(s);
    if(!strcmp(fault,"source")||!strcmp(fault,"record")) {
        int fd=open(!strcmp(fault,"source")?APPPERSIST "/demo.sh":GE_WORK "/settings/demo.sh.json",O_WRONLY|O_APPEND);
        assert(fd>=0&&write(fd," ",1)==1);close(fd);
    }
    char public[CFG_BYTES+1];memset(public,0x51,sizeof(public));
    int rc=gen_source_save(s,request,strlen(request),atoi(argv[7]),public);
    fprintf(stderr,"startup list original save=%d expected=%d\n",rc,expected);
    assert(expected<0?rc<0:rc==expected);
    if(rc<0)for(size_t i=0;i<sizeof(public);i++)assert(public[i]==0x51);
    else assert(public[0]=='{'&&strstr(public,"offline_unverified"));
    if(!strcmp(fault,"changed"))assert(gen_source_current(s)<0);
    gen_source_close(s);
    if(!strcmp(fault,"source")||!strcmp(fault,"record"))return 0;
    return sls_consume_main(6,argv);
}
#else
#include "t283_startup_formal_rows_fixture.c"
#endif
