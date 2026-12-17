#include "test-extension-mutation-gate.c"
#include "extension-mutation-advance.inc"
int rka_test_save(const struct rkm_view *v,const char *next,size_t n,int injected,
                   struct rka_receipt *receipt) {
    fault=injected;write_calls=0;
    int rc=rka_save(v,next,n,receipt);fault=0;return rc;
}
int rka_test_active(void) {return rka_active!=NULL;}
#ifdef RKA_NATIVE
#include <dirent.h>
static int advance_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int count=0;
    while(readdir(d)) count++;
    assert(!closedir(d));return count;
}
static int advance_dir,advance_lock,advance_fault;
static int advance_guard(void *ctx) {assert(ctx==&advance_dir);return 0;}
static int advance_mutate(const struct rkm_view *v,void *ctx) {
    assert(ctx==&advance_dir&&!v->current(v));
    const char *next="{\"model\":\"new\",\"opaque\":\"kept\"}";
    struct rka_receipt r={0};
    int rc=rka_test_save(v,next,strlen(next),advance_fault,&r);
    assert(r.attempted);
    if(advance_fault&&advance_fault!=5) {
        assert(rc==-1&&!r.advanced&&r.writer_result==(advance_fault==2?1:-1));
        assert(v->current(v)<0);
        struct rka_receipt sentinel={77,77,77};
        assert(rka_test_save(v,next,strlen(next),0,&sentinel)<0&&sentinel.attempted==77);
    } else {
        assert(!rc&&!r.writer_result&&r.advanced&&!v->current(v));
        /* A second intentional save consumes the exact advanced postimage. */
        next="{\"model\":\"third\"}";
        assert(!rka_test_save(v,next,strlen(next),0,&r)&&r.advanced&&!v->current(v));
    }
    return advance_fault==2?1:advance_fault&&advance_fault!=5?-7:0;
}
int main(void) {
    char root[]="/tmp/lane-a-advance-XXXXXX";assert(mkdtemp(root));
    advance_dir=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(advance_dir>=0);
    advance_lock=openat(advance_dir,".lock",O_WRONLY|O_CREAT|O_CLOEXEC,0600);assert(advance_lock>=0);
    int count=0,before=advance_fds();
    for(int cycle=0;cycle<80;cycle++) for(int injected=0;injected<=6;injected++) {
        const char *old="{\"model\":\"old\"}";
        char path[4096];snprintf(path,sizeof(path),"%s/example.sh.json",root);
        int fd=open(path,O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,0600);assert(fd>=0);
        assert(__real_write(fd,old,strlen(old))==(ssize_t)strlen(old)&&!close(fd));
        struct rkm_source source={advance_dir,advance_lock,1,"example.sh",old,advance_guard,&advance_dir};
        struct rkm_receipt r={0};advance_fault=injected;
        assert(!rkm_run(&source,RKM_UPLOAD,advance_mutate,&advance_dir,&r));
        assert(r.entered&&r.result==(advance_fault==2?1:advance_fault&&advance_fault!=5?-7:0));
        assert(!rkm_active&&!rka_active&&advance_fds()==before);count++;
    }
    assert(!unlinkat(advance_dir,"example.sh.json",0)&&!unlinkat(advance_dir,".lock",0));
    assert(!close(advance_lock)&&!close(advance_dir)&&!rmdir(root));
    printf("advance_native cycles=%d exact_success=1 uncertain_stops=1 retries=0\n",count);return 0;
}
#endif
