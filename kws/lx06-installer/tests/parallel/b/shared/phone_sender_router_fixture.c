/* Host-only platform boundaries: keeper executes its original typed argv,
 * /data paths map into a private namespace root, and ASR is synthetic. The
 * complete original router/Webd handlers and normal core execute unchanged. */
#define _GNU_SOURCE
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>
#include <dirent.h>
#include <sys/stat.h>
#include "../../../../hooks/robust/keeper_client.h"
static int sender_keeper(const struct lk_request *,struct lk_reply *,int);
#define lk_call sender_keeper
#ifdef SENDER_OFFICIAL
#define main original_router_main
#include "../../../../hooks/xiaoai/official-router.c"
#undef main
#else
#include "../../../../hooks/webd/webd.c"
#endif
#undef lk_call

static const char *mapped(const char *path,char buffer[4096]) {
    const char *root=getenv("LX06_PHONE_DATA_ROOT");
    const char *vfs=getenv("LX06_SENDER_VFS");
    if(!strcmp(path,"/")&&vfs)return vfs;
    if(root&&!strncmp(path,"/data/lx06",10)&&(path[10]=='/'||!path[10])) {
        if(snprintf(buffer,4096,"%s%s",root,path+10)>=4096)_exit(98);
        return buffer;
    }
    return path;
}
int __real_open(const char *,int,...);
int __wrap_open(const char *path,int flags,...) {
    mode_t mode=0;if(flags&O_CREAT){va_list a;va_start(a,flags);mode=va_arg(a,int);va_end(a);}
    char buffer[4096];return __real_open(mapped(path,buffer),flags,mode);
}
DIR *__real_opendir(const char *);
DIR *__wrap_opendir(const char *path){char buffer[4096];return __real_opendir(mapped(path,buffer));}
static int sender_keeper(const struct lk_request *q,struct lk_reply *r,int timeout) {
    (void)timeout;memset(r,0,sizeof *r);r->magic=LK_MAGIC;
    if(q->action==LK_STATUS) {
        if(getenv("LX06_SENDER_RESIDENT")){r->jobs=1;strcpy(r->job[0].name,"fixture.sh");r->job[0].pid=getpid();}
        return 0;
    }
    if(q->action!=LK_START){errno=EPROTO;return -1;}
    const char *record=getenv("LX06_SENDER_ARGV");FILE *f=record?fopen(record,"w"):NULL;
    if(!f)_exit(96);fprintf(f,"%u\n",q->argc);
    for(unsigned i=0;i<q->argc;i++)fprintf(f,"%s\n",q->argv[i]);
    if(fclose(f))_exit(96);
    char *args[LK_ARGC+1],paths[LK_ARGC][4096];
    for(unsigned i=0;i<q->argc;i++)args[i]=(char *)mapped(q->argv[i],paths[i]);
    args[q->argc]=NULL;execvp(args[0],args);_exit(127);
}
int main(int argc,char **argv) {
    if(argc!=3)return 2;
#ifdef SENDER_OFFICIAL
    (void)argv[1];registry();struct route *r=match(argv[2]),temporary;
    if(!r&&template_resolve(argv[2],&temporary)==1)r=&temporary;
    if(!r)return 3;
    return dispatch(*r,argv[2],"");
#else
    if(!strcmp(argv[1],"local")) {
        ww_word_t word={0};strcpy(word.name,"合成入口");strcpy(word.link,"fixture.sh");word.enabled=1;
        ww_dispatch(&word,"synthetic 0 0\n");
        long long end=lk_now_ms()+2000;while(lx06_listen_alive()&&lk_now_ms()<end)usleep(1000);
        lx06_listen_reap();return 0;
    }
    if(!strcmp(argv[1],"bad-result")) {
        const char *result=getenv("LX06_SENDER_RESULT");if(!result)return 2;
        FILE *f=fopen(LX06_LISTEN_RESULT,"w");if(!f)return 2;fputs(result,f);fclose(f);
        lx06_listen_reap();return 0;
    }
    return lx06_launch_script("fixture.sh",argv[2],!strcmp(argv[1],"missing")?NULL:argv[1])?4:0;
#endif
}
