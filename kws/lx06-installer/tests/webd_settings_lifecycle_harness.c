/* Actual webd TU and handlers in a disposable chroot. Synthetic keeper speaks
 * the original socket protocol; no daemon entry or script is executed. */
#include "../hooks/webd/webd.c"
#include <assert.h>
#ifdef NDEBUG
#error "Lifecycle assertions must remain enabled"
#endif

static const char *scenario;
static int committed, failed, sized_files, keeper_pid;
static size_t upload_size;
static const char *upload_body="#!/bin/sh\n# synthetic lifecycle template\nexit 0\n";
int __real_renameat(int,const char *,int,const char *);
int __wrap_renameat(int a,const char *from,int b,const char *to) {
    if(!strncmp(from,".webd-deploy-",13)) {
        if(!strcmp(scenario,"rename-failure")){errno=EIO;failed=1;return -1;}
        int rc=__real_renameat(a,from,b,to);if(!rc)committed=1;return rc;
    }
    return __real_renameat(a,from,b,to);
}
int __real_fsync(int);
int __wrap_fsync(int fd) {
    struct stat st;assert(!fstat(fd,&st));
    if(S_ISREG(st.st_mode)&&st.st_size==(off_t)upload_size&&upload_size) {
        ++sized_files;
        if(sized_files==2&&!strcmp(scenario,"lock-replaced")) {
            assert(!unlink(LX06_SETTINGS_DIR "/.lock"));
            int lock=open(LX06_SETTINGS_DIR "/.lock",O_WRONLY|O_CREAT|O_EXCL,0600);assert(lock>=0);close(lock);
        }
        if(sized_files==2&&!strcmp(scenario,"pause-upload")) {
            puts("source-commit-pending");fflush(stdout);
            assert(getchar()=='x');
        }
    }
    if(committed&&!failed&&!strcmp(scenario,"directory-fsync-failure")&&S_ISDIR(st.st_mode)) {
        struct stat apps;assert(!stat(APPPERSIST,&apps));
        if(st.st_dev==apps.st_dev&&st.st_ino==apps.st_ino){failed=1;errno=EIO;return -1;}
    }
    return __real_fsync(fd);
}
static void start_keeper(void) {
    int fd=socket(AF_UNIX,SOCK_SEQPACKET,0);assert(fd>=0);
    struct sockaddr_un address={.sun_family=AF_UNIX};strcpy(address.sun_path,LK_SOCKET);
    unlink(LK_SOCKET);assert(!bind(fd,(struct sockaddr *)&address,sizeof(address)));assert(!listen(fd,8));
    keeper_pid=fork();assert(keeper_pid>=0);
    if(!keeper_pid) {
        for(;;) {
            int peer=accept(fd,NULL,NULL);if(peer<0)_exit(3);
            struct lk_request request={0};struct lk_reply reply={.magic=LK_MAGIC};
            ssize_t got=recv(peer,&request,sizeof(request),0);
            assert(got>0 && (size_t)got==lk_request_size(&request));
            assert(request.magic==LK_MAGIC);
            /* Observe the actual handoff without granting execution. */
            assert(request.action==LK_STATUS||request.action==LK_FORGET||
                   (request.action==LK_START&&!strcmp(scenario,"handoff-refuses")));
            if(request.action==LK_START) {
                int dir=settings_dir(0);assert(dir>=0);
                int lock=settings_lock_acquire(dir);assert(lock>=0);
                close(lock);close(dir);
                char holder[128];assert(deploy_lock_active(holder,sizeof(holder))&&!strcmp(holder,"demo.sh"));
                assert(deploy_lock_take("other.sh")<0&&errno==EEXIST);
                int source=open(APPPERSIST "/demo.sh",O_RDONLY);assert(source>=0);
                char data[256];ssize_t n=read(source,data,sizeof(data));close(source);
                assert(n==(ssize_t)strlen(upload_body)&&!memcmp(data,upload_body,(size_t)n));
                reply.error=EPERM; /* Deliberately never execute the script. */
            }
            if(!strcmp(scenario,"keeper-refuses")&&request.action==LK_FORGET)reply.error=EBUSY;
            assert(send(peer,&reply,sizeof(reply),MSG_NOSIGNAL)==sizeof(reply));close(peer);
        }
    }
    close(fd);
}
static void response(int peer) {
    char data[8192];ssize_t n=recv(peer,data,sizeof(data)-1,0);assert(n>0);data[n]=0;
    printf("HTTP_RESULT\n%s\n",data);
}
int main(int argc,char **argv) {
    assert(argc==3);scenario=argv[2];
    /* Only the private synthetic root is visible to actual product paths. */
    assert(!chroot(argv[1]));assert(!chdir("/"));start_keeper();
    int pair[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
    if(!strcmp(scenario,"uninstall")||!strcmp(scenario,"keeper-refuses"))
        h_apps_uninstall(pair[0],"{\"name\":\"demo.sh\"}");
    else {
        const char *header="Content-Type: multipart/form-data; boundary=lx06test\r\n";
        char body[4096];upload_size=strlen(upload_body);
        int n=snprintf(body,sizeof(body),"--lx06test\r\nContent-Disposition: form-data; name=\"file\"; filename=\"demo.sh\"\r\n\r\n%s\r\n--lx06test--\r\n",upload_body);
        assert(n>0&&(size_t)n<sizeof(body));
        h_apps_upload(pair[0],header,body,(size_t)n,0,!strcmp(scenario,"handoff-refuses")?"run=1":"");
    }
    response(pair[1]);close(pair[0]);close(pair[1]);
    assert(app_settings_store==-1&&app_settings_lock==-1);
    assert(!kill(keeper_pid,SIGTERM));assert(waitpid(keeper_pid,NULL,0)==keeper_pid);
    return 0;
}
