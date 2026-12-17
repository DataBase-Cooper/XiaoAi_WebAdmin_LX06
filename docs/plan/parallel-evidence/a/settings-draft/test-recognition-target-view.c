/* Synthetic public allocation fault and wipe check, plus native read stress.
 * No Python reviewer, product HTTP route or real device owner. */
#include <assert.h>
#include <dirent.h>
static int rtv_fail,rtv_live,rtv_allocations;
static size_t rtv_live_bytes;
void rtv_test_fault(int fail) {rtv_fail=fail;rtv_allocations=0;}
int rtv_test_live(void) {return rtv_live;}
size_t rtv_test_bytes(void) {return rtv_live_bytes;}
void *rtv_test_alloc(size_t bytes) {
    rtv_allocations++;
    if(rtv_fail) return NULL;
    void *p=malloc(bytes);
    if(p) {rtv_live++;rtv_live_bytes+=bytes;}
    return p;
}
void rtv_test_free(void *data,size_t bytes) {
    const unsigned char *p=data;
    for(size_t i=0;i<bytes;i++) assert(!p[i]);
    assert(rtv_live>0&&rtv_live_bytes>=bytes);
    rtv_live--;rtv_live_bytes-=bytes;free(data);
}
#ifdef RTV_RUNNER
static int rtv_native_gate(void *ctx) {return ctx?-1:0;}
static int rtv_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int count=0;
    while(readdir(d)) count++;
    assert(!closedir(d));return count;
}
int main(int argc,char **argv) {
    assert(argc==2);int dir=open(argv[1],O_DIRECTORY|O_RDONLY|O_CLOEXEC);assert(dir>=0);
    const char *entry=strrchr(argv[1],'/');assert(entry&&entry[1]);entry++;
    char parent_path[4096];assert(strlen(argv[1])<sizeof(parent_path));
    snprintf(parent_path,sizeof(parent_path),"%.*s",(int)(entry-argv[1]-1),argv[1]);
    int parent=open(parent_path,O_DIRECTORY|O_RDONLY|O_CLOEXEC);assert(parent>=0);
    struct ctl_store_root *root=ctl_path_root_open(argv[1],dir);assert(root);
    int initial=rtv_fds();size_t exact=0;
    for(int i=0;i<20;i++) {
        struct rtv_snapshot *s=NULL;
        assert(!recognition_target_view_load(dir,parent,entry,"target.sh",root,
                    rtv_native_gate,NULL,GSV_BYTES,&s));
        size_t bytes=0;const char *data=recognition_target_view_data(s,&bytes);
        assert(data&&bytes>CFG_BYTES&&strlen(data)==bytes&&data[bytes]==0);
        assert(!strstr(data,"synthetic_private")&&!strstr(data,"opaque_body"));
        exact=bytes;assert(rtv_live==1&&rtv_live_bytes==bytes+1);
        recognition_target_view_close(s);s=NULL;
        assert(!recognition_target_view_load(dir,parent,entry,"target.sh",root,
                    rtv_native_gate,NULL,exact,&s));
        recognition_target_view_close(s);s=NULL;
        assert(recognition_target_view_load(dir,parent,entry,"target.sh",root,
                    rtv_native_gate,NULL,exact-1,&s)&&!s);
        assert(recognition_target_view_load(dir,parent,entry,"target.sh",root,
                    rtv_native_gate,(void *)1,GSV_BYTES,&s)==-4&&!s);
        rtv_test_fault(1);
        assert(recognition_target_view_load(dir,parent,entry,"target.sh",root,
                    rtv_native_gate,NULL,GSV_BYTES,&s)&&!s);
        rtv_test_fault(0);
        assert(!rtv_live&&!rtv_live_bytes&&initial==rtv_fds());
    }
    ctl_store_root_release(root);assert(!close(dir)&&!close(parent));
    printf("{\"loops\":20,\"full_reads\":40,\"refusals\":60,\"public_bytes\":%zu,"
           "\"fd_stable\":true,\"wiped\":true}\n",exact);
    return 0;
}
#endif
