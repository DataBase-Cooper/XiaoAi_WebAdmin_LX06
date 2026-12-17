/* Actual directory and compact revision consumers; reuse only fault/memory
 * instrumentation from the retained-FD fixture, never a replacement hash. */
#define main retained_fd_fixture_main
#include "compact_hash_fixture.c"
#undef main
#include "app-schedule-directory-scan.h"
#include "../../../../runtime/dialogue-core/bridge/object_schedule_compact.c"
static int accept_anchor(void *context,unsigned index){(void)context;return index<3;}
int main(int argc,char **argv){
    assert(argc==5);int requested=atoi(argv[3]);unsigned char digest[32];char hex[65];
    memset(digest,0xa5,sizeof digest);int ok=0;size_t encoded=0;
    if(!strcmp(argv[1],"revision")){
        struct eo_compact_schedule_source source={.active=1,.revision=UINT64_C(0x0102030405060708)};
        for(unsigned i=0;i<3;i++)for(unsigned j=0;j<32;j++)source.digest[i][j]=(unsigned char)(i*32+j);
        struct eo_origin origin;memset(hex,0,sizeof hex);begin(requested);
        ok=compact_revision(&source,&origin,hex);meter=0;
    }else{
        assert(!strcmp(argv[1],"directory"));unsigned index=(unsigned)atoi(argv[4]);assert(index<3);
        struct directory_access access={.anchor=accept_anchor};
        static const char *names[]={"scripts","settings","carrier"};
        for(unsigned i=0;i<3;i++){char full[2048];assert(snprintf(full,sizeof full,"%s/%s",argv[2],names[i])>0);
            access.directory[i]=open(full,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(access.directory[i]>=0);}
        begin(requested);ok=directory_scan_snapshot(&access,index,digest,NULL,&encoded);meter=0;hash_hex(digest,hex);
        for(unsigned i=0;i<3;i++)assert(!close(access.directory[i]));
    }
    printf("{\"ok\":%d,\"digest\":\"%s\",\"encoded\":%zu,\"allocations\":%zu,\"peak\":%zu,\"remaining\":%zu}\n",
        ok,hex,encoded,calls,peak,live);return 0;
}
