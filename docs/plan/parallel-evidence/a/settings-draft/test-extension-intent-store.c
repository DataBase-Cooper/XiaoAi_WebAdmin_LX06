#ifndef LX06_EXTENSION_INTENT_STORE_FIXTURE
#error "intent store tests are fixture-only"
#endif
#define main rki_original_helper_main
#include "intent-original-helper.generated.h"
#undef main
#include "keeper_client.h"
#include "intent-types.generated.h"
#include "extension-intent-store.inc"
#include <assert.h>

static int fault,guard_limit,guard_calls,write_calls,test_dir;
static const char *test_script;
int __real_fsync(int fd);
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if((fault==1&&S_ISREG(st.st_mode))||(fault==2&&S_ISDIR(st.st_mode))) {
        errno=EIO;return -1;
    }
    return __real_fsync(fd);
}
ssize_t __real_write(int fd,const void *bytes,size_t n);
ssize_t __wrap_write(int fd,const void *bytes,size_t n) {
    write_calls++;
    if(fault==3) {errno=ENOSPC;return -1;}
    if(fault==5&&write_calls==1) {errno=EINTR;return -1;}
    if(fault==6) {
        if(write_calls==1) return __real_write(fd,bytes,n>1?n/2:n);
        errno=ENOSPC;return -1;
    }
    return __real_write(fd,bytes,n);
}
int __real_renameat(int from,const char *name,int to,const char *dest);
int __wrap_renameat(int from,const char *name,int to,const char *dest) {
    if(fault==4) {errno=EIO;return -1;}
    return __real_renameat(from,name,to,dest);
}
static int test_guard(void *ctx) {
    assert(ctx==&guard_limit);guard_calls++;
    if(guard_limit==-2&&guard_calls==2) {
        char file[80];snprintf(file,sizeof(file),"%s.json",test_script);
        int fd=openat(test_dir,file,O_WRONLY|O_TRUNC|O_CLOEXEC|O_NOFOLLOW);assert(fd>=0);
        const char *raw="{\"model\":\"external\"}";
        assert(__real_write(fd,raw,strlen(raw))==(ssize_t)strlen(raw)&&!close(fd));
    }
    if(guard_limit==-3&&guard_calls==2) {
        assert(!renameat(test_dir,".lock",test_dir,".saved-lock"));
        int fd=openat(test_dir,".lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
        assert(fd>=0&&!close(fd));
    }
    return guard_limit>0&&guard_calls>=guard_limit?-1:0;
}
int rki_test_guard_calls(void) {return guard_calls;}
int rki_test_encode(const struct rkd_intent *v,char *out) {return rki_encode(v,out);}
int rki_test_decode(const char *p,struct rkd_intent *out) {return rki_decode(p,out);}
int rki_test_read(int dir,int lock,const char *script,struct rkd_intent *out,int limit) {
    guard_limit=limit;guard_calls=0;test_dir=dir;test_script=script;
    struct rki_owner owner={dir,lock,script,test_guard,&guard_limit,0,0};
    return rki_reopen(&owner,out);
}
int rki_test_save(int dir,int lock,const char *script,const struct rkd_intent *v,
                  int limit,int injected) {
    fault=injected;guard_limit=limit;guard_calls=0;write_calls=0;test_dir=dir;test_script=script;
    struct rki_owner owner={dir,lock,script,test_guard,&guard_limit,0,0};
    int rc=rki_writer(v,sizeof(*v),&owner);
    assert(owner.attempted&&owner.transaction_result==(rc==0?0:rc==2?1:-1));
    /* Same caller cannot turn a refused/uncertain attempt into a retry. */
    assert(rki_writer(v,sizeof(*v),&owner)==1);
    fault=0;return rc;
}
void rki_test_sample(struct rkd_intent *v) {
    memset(v,0,sizeof(*v));v->version=1;v->deadline_ms=INT64_MAX;
    v->keeper.pid=INT32_MAX;v->keeper.start_ticks=UINT64_MAX;
    v->start.magic=LK_MAGIC;v->start.action=LK_START;
    v->start.flags=LK_LOG_OFF;v->start.argc=5;v->start.timeout_sec=UINT32_MAX;
    strcpy(v->start.name,"ext-synthetic");
    const char *args[]={"/usr/bin/lx06webd","--extension-run","/tmp/example/input.json",
                        "/data/uploads/example.sh","connect"};
    for(int i=0;i<5;i++) strcpy(v->start.argv[i],args[i]);
}
#ifdef RKI_NATIVE
int main(void) {
    char root[]="/tmp/lane-a-intent-store-XXXXXX";assert(mkdtemp(root));
    int dir=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(dir>=0);
    int lock=openat(dir,".lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(lock>=0);
    struct rkd_intent v,read;rki_test_sample(&v);char encoded[CFG_BYTES+1];
    assert(!rki_encode(&v,encoded)&&!rki_decode(encoded,&read)&&!memcmp(&v,&read,sizeof(v)));
    size_t encoded_size=strlen(encoded),truncated=0;
    for(size_t i=0;i<encoded_size;i++) {
        char saved=encoded[i];encoded[i]=0;
        struct rkd_intent sentinel;memset(&sentinel,0xa5,sizeof(sentinel));read=sentinel;
        assert(rki_decode(encoded,&read)<0&&!memcmp(&read,&sentinel,sizeof(read)));
        encoded[i]=saved;truncated++;
    }
    for(int i=0;i<16;i++) {
        assert(!unlinkat(dir,"example.sh.json",0)||errno==ENOENT);
        int rc=rki_test_save(dir,lock,"example.sh",&v,0,i%2?2:0);
        assert(rc==(i%2?2:0));
        assert(rki_test_read(dir,lock,"example.sh",&read,0)==1&&!memcmp(&v,&read,sizeof(v)));
        assert(rki_test_save(dir,lock,"example.sh",&v,0,0)==1);
        encoded[32]=encoded[32]=='0'?'1':'0';
        assert(rki_decode(encoded,&read)<0);encoded[32]=encoded[32]=='0'?'1':'0';
        assert(!rki_encode(&v,encoded));
    }
    assert(!unlinkat(dir,"example.sh.json",0)&&!unlinkat(dir,".lock",0));
    assert(!close(lock)&&!close(dir)&&!rmdir(root));
    printf("intent_store_native=1 cycles=16 durable=8 uncertain=8 replay=0 truncated=%zu\n",truncated);return 0;
}
#endif
