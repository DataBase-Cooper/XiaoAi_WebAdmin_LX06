/* Native ASan/UBSan boundary tests, never compiled by product builds. */
#define _GNU_SOURCE
#include "ctl-config.h"
#include <assert.h>
#include <string.h>
#include <unistd.h>
#include <stdlib.h>
#include <fcntl.h>
#include <errno.h>
#include <sys/stat.h>

/* Linker-wrapped failures are local to this standalone private test process. */
static int write_fault, sync_fault, rename_fault;
ssize_t __real_write(int,const void *,size_t);
int __real_fsync(int);
int __real_renameat(int,const char *,int,const char *);
ssize_t __wrap_write(int fd,const void *p,size_t n) {
    if(write_fault) {
        int fault=write_fault; write_fault=0;
        errno=fault==1?EINTR:EIO; return -1;
    }
    /* Also exercise short successful writes. */
    return __real_write(fd,p,n>3?3:n);
}
int __wrap_fsync(int fd) {
    struct stat st; assert(!fstat(fd,&st));
    if(sync_fault==1 || (sync_fault==2&&S_ISDIR(st.st_mode))) {
        sync_fault=0; errno=EIO; return -1;
    }
    return __real_fsync(fd);
}
int __wrap_renameat(int a,const char *b,int c,const char *d) {
    if(rename_fault) { rename_fault=0; errno=EIO; return -1; }
    return __real_renameat(a,b,c,d);
}

static int edit(const char *raw,char next[CFG_BYTES+1],void *ctx) {
    (void)ctx;
    assert(!strcmp(raw,"{}")||!strcmp(raw,"{\"secret\":\"fixture\"}"));
    strcpy(next,"{\"secret\":\"fixture\"}"); return 0;
}
static int replace(const char *raw,char next[CFG_BYTES+1],void *ctx) {
    assert(!strcmp(raw,"{\"secret\":\"fixture\"}"));
    strcpy(next,(const char *)ctx); return 0;
}
static void check_file(int dir,const char *expected) {
    int fd=openat(dir,"fault.json",O_RDONLY); assert(fd>=0);
    char raw[128]={0}; ssize_t n=read(fd,raw,sizeof(raw)-1); assert(n>0); close(fd);
    assert(!strcmp(raw,expected));
}
int main(void) {
    struct cfg *c=calloc(1,sizeof(*c)),*old=malloc(sizeof(*old)); assert(c&&old);
    const char *h="# LX06-PHONE-APPS: demo,other\n# LX06-DEMO-CTL: 去{query} => go dest={query}\n"
                  "# LX06-EXIT-DEMO: 退出\n# LX06-DEMO-CTL-WINDOW-MS: 12000\n";
    assert(!cfg_parse(h,strlen(h),c)); *old=*c;
    struct cfg_override overrides[]={ {"LX06-DEMO-CTL","后一句 => stop  \n前一句 => start"},
                                      {"LX06-DEMO-CTL-WINDOW-MAX-MS","0"} };
    assert(!cfg_effective(c,overrides,2,c));
    assert(!strcmp(cfg_ctl_row(c,"demo",0),"后一句 => stop  "));
    struct cfg_control v; assert(!cfg_control_view(c,"demo",&v));
    assert(v.start_ms==5000&&v.max_ms==10000&&v.enabled);
    assert(!cfg_require_exit(c,"demo",0));
    assert(cfg_require_exit(c,"demo",1));
    char boundary[CFG_BYTES+2]; memset(boundary,'#',sizeof(boundary));
    assert(cfg_parse(boundary,sizeof(boundary),c)==CFG_CAPACITY);
    /* Exercise every byte prefix, malformed UTF-8, pattern/argument bounds,
     * with a buffer that has no readable byte after its declared length. */
    for(size_t i=0;i<=strlen(h);i++) {
        char *p=malloc(i?i:1); assert(p); memcpy(p,h,i);
        (void)cfg_parse(p,i,c); free(p);
    }
    unsigned seed=2111;
    for(size_t round=0;round<3000;round++) {
        size_t n=round%513; char *p=malloc(n+1); assert(p);
        for(size_t i=0;i<n;i++) { seed=seed*1664525U+1013904223U; p[i]=(char)(seed>>24); }
        p[n]=0;
        struct cfg_row r; (void)cfg_parse_row(p,&r); (void)cfg_parse(p,n,c); free(p);
    }
    *c=*old;
    struct cfg_override invalid={"LX06-DEMO-CTL","去{query} => go"};
    assert(cfg_effective(c,&invalid,1,c)==CFG_INVALID);
    assert(!memcmp(c,old,sizeof(*c)));
    int dir=cfg_store_open(0); assert(dir>=0);
    assert(!cfg_store_transaction(dir,"sanitizer",edit,NULL));
    assert(!cfg_store_transaction(dir,"sanitizer",edit,NULL));
    const char *before="{\"secret\":\"fixture\"}",*after="{\"secret\":\"changed\"}";
    assert(!cfg_store_transaction(dir,"fault",edit,NULL));
    write_fault=2;
    assert(cfg_store_transaction(dir,"fault",replace,(void *)after)==-1); check_file(dir,before);
    sync_fault=1;
    assert(cfg_store_transaction(dir,"fault",replace,(void *)after)==-1); check_file(dir,before);
    rename_fault=1;
    assert(cfg_store_transaction(dir,"fault",replace,(void *)after)==-1); check_file(dir,before);
    write_fault=1; sync_fault=2;
    assert(cfg_store_transaction(dir,"fault",replace,(void *)after)==1); check_file(dir,after);
    close(dir); free(c); free(old); return 0;
}
