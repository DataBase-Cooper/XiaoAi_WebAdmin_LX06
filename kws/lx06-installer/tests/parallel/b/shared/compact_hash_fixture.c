/* Actual ec_hash from the complete source TU. Synthetic retained descriptors;
 * allocation instrumentation is test-only and excluded from product budgets. */
#include "extension-objects.c"
#include <assert.h>
#ifndef EC_HASH_OEM
#include <malloc.h>
#endif
#if defined(EC_HASH_EVP)
#include <openssl/crypto.h>
#else
#include "tomcrypt.h"
#endif

enum { NORMAL, SHORT_READ, INTERRUPTED, IO_FAILURE, EARLY_EOF, SOURCE_CHANGED,
       NAMED_REPLACED, HASH_INIT_FAILURE, HASH_UPDATE_FAILURE, HASH_FINAL_FAILURE };
static int fault,read_count,updated,readonly_fd=-1,writable_fd=-1,phase;
static size_t bytes_read,read_largest;
static const char *path;
static struct {void *pointer;size_t requested,usable;int crypto;} allocation[20000];
static size_t live,usable_live,peak,usable_peak,calls,crypto_calls,largest,fail_call;
static int meter;
void *__real_malloc(size_t);void *__real_calloc(size_t,size_t);
void *__real_realloc(void *,size_t);void __real_free(void *);
static void remember(void *p,size_t size,int crypto) {
    if(!p||!meter)return;unsigned i;
    for(i=0;i<20000&&allocation[i].pointer;i++);assert(i<20000);
    size_t usable=
#ifdef EC_HASH_OEM
        size; /* OEM probe reports requested bytes; no usable-size claim. */
#else
        malloc_usable_size(p);
#endif
    allocation[i].pointer=p;allocation[i].requested=size;allocation[i].usable=usable;allocation[i].crypto=crypto;
    live+=size;usable_live+=usable;if(live>peak)peak=live;if(usable_live>usable_peak)usable_peak=usable_live;
    if(size>largest)largest=size;
}
static void forget(void *p) {
    if(!p)return;
    for(unsigned i=0;i<20000;i++)if(allocation[i].pointer==p){
        live-=allocation[i].requested;usable_live-=allocation[i].usable;
        memset(allocation+i,0,sizeof(allocation[i]));return;
    }
}
static int reject_allocation(int crypto) {
    if(!meter)return 0;calls++;if(crypto)crypto_calls++;
    return fail_call&&calls==fail_call;
}
void *__wrap_malloc(size_t size){if(reject_allocation(0))return NULL;void *p=__real_malloc(size);remember(p,size,0);return p;}
void *__wrap_calloc(size_t count,size_t size){if(reject_allocation(0))return NULL;void *p=__real_calloc(count,size);if(size&&count<=SIZE_MAX/size)remember(p,count*size,0);return p;}
void *__wrap_realloc(void *old,size_t size){if(reject_allocation(0))return NULL;void *p=__real_realloc(old,size);if(p||!size){forget(old);remember(p,size,0);}return p;}
void __wrap_free(void *p){forget(p);__real_free(p);}
#if defined(EC_HASH_EVP)
static void *crypto_malloc(size_t size,const char *file,int line){(void)file;(void)line;
    if(reject_allocation(1))return NULL;void *p=__real_malloc(size);remember(p,size,1);return p;}
static void *crypto_realloc(void *old,size_t size,const char *file,int line){(void)file;(void)line;
    if(reject_allocation(1))return NULL;void *p=__real_realloc(old,size);if(p||!size){forget(old);remember(p,size,1);}return p;}
static void crypto_free(void *p,const char *file,int line){(void)file;(void)line;forget(p);__real_free(p);}
#else
int __real_sha256_init(hash_state *);
int __real_sha256_process(hash_state *,const unsigned char *,unsigned long);
int __real_sha256_done(hash_state *,unsigned char *);
int __wrap_sha256_init(hash_state *s){return fault==HASH_INIT_FAILURE?CRYPT_ERROR:__real_sha256_init(s);}
int __wrap_sha256_process(hash_state *s,const unsigned char *p,unsigned long n){return fault==HASH_UPDATE_FAILURE?CRYPT_ERROR:__real_sha256_process(s,p,n);}
int __wrap_sha256_done(hash_state *s,unsigned char *out){return fault==HASH_FINAL_FAILURE?CRYPT_ERROR:__real_sha256_done(s,out);}
#endif
ssize_t __real_pread(int,void *,size_t,off_t);
ssize_t __wrap_pread(int fd,void *buffer,size_t bytes,off_t offset) {
    if(fd==readonly_fd){
        read_count++;if(bytes>read_largest)read_largest=bytes;
        if(fault==INTERRUPTED&&read_count==1){errno=EINTR;return -1;}
        if(fault==IO_FAILURE&&offset>=4096){errno=EIO;return -1;}
        if(fault==EARLY_EOF&&offset>=4096)return 0;
        if(fault==SHORT_READ&&bytes>97)bytes=97;
        if(fault==SOURCE_CHANGED&&!updated&&offset>=4096){assert(pwrite(writable_fd,"X",1,0)==1);updated=1;}
        if(fault==NAMED_REPLACED&&!updated&&offset>=4096){
            char other[2048];assert(snprintf(other,sizeof(other),"%s.replacement",path)>0);
            int next=open(other,O_CREAT|O_EXCL|O_WRONLY,0600);assert(next>=0);
            assert(write(next,"replaced",8)==8&&!close(next)&&!rename(other,path));updated=1;
        }
    }
    ssize_t n=__real_pread(fd,buffer,bytes,offset);if(fd==readonly_fd&&n>0)bytes_read+=(size_t)n;return n;
}
static void begin(int next_fault) {
    fault=next_fault;updated=read_count=0;bytes_read=read_largest=0;peak=live;usable_peak=usable_live;
    calls=crypto_calls=largest=0;meter=1;
}
static void hash_hex(const unsigned char *value,char out[65]) {
    static const char digits[]="0123456789abcdef";
    for(unsigned i=0;i<32;i++){out[2*i]=digits[value[i]>>4];out[2*i+1]=digits[value[i]&15];}out[64]=0;
}
static void observe(const char *name,int ok,const unsigned char *digest,size_t baseline) {
    char hex[65];hash_hex(digest,hex);
    printf("%s{\"phase\":\"%s\",\"ok\":%d,\"digest\":\"%s\",\"read_calls\":%d,\"read_bytes\":%zu,\"largest_read\":%zu,\"malloc_calls\":%zu,\"crypto_calls\":%zu,\"live\":%zu,\"peak\":%zu,\"added_peak\":%zu,\"usable_peak\":%zu,\"largest_allocation\":%zu}",
        phase++?",":"",name,ok,hex,read_count,bytes_read,read_largest,calls,crypto_calls,live,peak,peak-baseline,usable_peak,largest);
}
int main(int argc,char **argv) {
    assert(argc==5);path=argv[1];unsigned index=(unsigned)atoi(argv[2]);int requested=atoi(argv[3]);
    assert(index==0||index==2);
#if defined(EC_HASH_EVP)
    assert(CRYPTO_set_mem_functions(crypto_malloc,crypto_realloc,crypto_free)==1);
#endif
    writable_fd=open(path,O_RDWR|O_NOFOLLOW);readonly_fd=open(path,O_RDONLY|O_NOFOLLOW);assert(writable_fd>=0&&readonly_fd>=0);
    struct eo_compact_schedule_root root={.uid=geteuid()};
    struct eo_compact_schedule_source source={.root=&root};
    const char *name=strrchr(path,'/');assert(name&&strlen(name+1)<sizeof(source.name));strcpy(source.name,name+1);
    if(index){size_t n=strlen(source.name);assert(n>5&&!strcmp(source.name+n-5,".json"));source.name[n-5]=0;}
    char directory[2048];size_t n=(size_t)(name-path);assert(n<sizeof(directory));memcpy(directory,path,n);directory[n]=0;
    root.directory[index]=open(directory,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);assert(root.directory[index]>=0);
    source.file[index]=readonly_fd;assert(ec_stamp_fd(readonly_fd,&source.captured[index],index?root.uid:0,index?0077:0022,1));
    static union eo_compact_schedule_work storage;ec_work *work=(ec_work *)storage.bytes;
    unsigned char digest[32];memset(digest,0xa5,sizeof(digest));assert(lseek(readonly_fd,17,SEEK_SET)==17);
    printf("{\"work_bytes\":%zu,\"ec_work_bytes\":%zu,\"hash_context_bytes\":%zu,\"observations\":[",sizeof(storage),sizeof(*work),
#if defined(EC_HASH_EVP)
        (size_t)0
#else
        sizeof(hash_state)
#endif
    );
    fail_call=(size_t)strtoul(argv[4],NULL,10);begin(requested);size_t baseline=live;
    int ok=ec_hash(work,&source,index,digest);observe("first",ok,digest,baseline);
    assert(lseek(readonly_fd,0,SEEK_CUR)==17);
    for(size_t i=0;i<sizeof(work->cache);i++)assert(!work->cache[i]);
    if(!requested&&!fail_call&&ok){begin(NORMAL);baseline=live;ok=ec_hash(work,&source,index,digest);observe("steady",ok,digest,baseline);}
    printf("],\"hash_ok\":%d",ok);
#if defined(EC_HASH_EVP)
    OPENSSL_cleanup();
#endif
    printf(",\"remaining\":%zu}\n",live);
    close(readonly_fd);close(writable_fd);close(root.directory[index]);return 0;
}
