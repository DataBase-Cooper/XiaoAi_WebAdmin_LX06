/* Synthetic Linux/stock-ARM cleanup fixtures. Never load an SDK/account. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <sys/resource.h>
#include <sys/vfs.h>
#include <time.h>
#include <unistd.h>
#include <dirent.h>

static const char*fixture_root="/proc/self/fd";
static const char*fixture_mode;
static int scanner=-1,target=-1,close_calls,read_calls,target_close_calls,report_fd=1;
static int fixture_open(const char*path,int flags){scanner=open(path,flags);return scanner;}
static int fixture_close(int fd){
    close_calls++;
    if(fd==target)target_close_calls++;
    int result=close(fd);
    if((!strcmp(fixture_mode,"eintr_close")&&fd==target)||
       (!strcmp(fixture_mode,"eintr_scan_close")&&fd==scanner)){
        if(result)return result;
        errno=EINTR;return -1; /* Linux: descriptor was already released. */
    }
    if((!strcmp(fixture_mode,"eio_close")&&fd==target)||
       (!strcmp(fixture_mode,"eio_scan_close")&&fd==scanner)){
        if(result)return result;
        errno=EIO;return -1;
    }
    return result;
}
static long fixture_read(int fd,void*memory,size_t capacity){
    read_calls++;
    if(!strcmp(fixture_mode,"read_error")){errno=EIO;return -1;}
    if(!strcmp(fixture_mode,"oversize_read"))return (long)capacity+1;
    if(!strcmp(fixture_mode,"read_eintr_bound")||(!strcmp(fixture_mode,"read_eintr")&&read_calls==1)){
        errno=EINTR;return -1;
    }
    long count=syscall(SYS_getdents64,fd,memory,capacity);
    if(count>24&&read_calls==1){
        unsigned char*buffer=memory;
        if(!strcmp(fixture_mode,"bad_record"))buffer[16]=buffer[17]=0;
        if(!strcmp(fixture_mode,"invalid_name")){buffer[19]='x';buffer[20]=0;}
        if(!strcmp(fixture_mode,"unterminated_name")){
            memset(buffer,0,24);buffer[16]=24;memset(buffer+19,'3',5);return 24;
        }
        if(!strcmp(fixture_mode,"overflow_name")){
            memset(buffer,0,32);buffer[16]=32;memcpy(buffer+19,"9999999999",10);return 32;
        }
    }
    return count;
}
#define NTTS_CHILD_FD_ROOT fixture_root
#define NTTS_CHILD_FD_OPEN(path,flags) fixture_open((path),(flags))
#define NTTS_CHILD_FD_CLOSE(fd) fixture_close(fd)
#define NTTS_CHILD_FD_READ(fd,buffer,bytes) fixture_read((fd),(buffer),(bytes))
#include "native-child-fds.h"

static int failed(int line){int why=errno;dprintf(report_fd,"{\"passed\":false,\"assertion_line\":%d,\"errno\":%d}\n",line,why);return 1;}
#define CHECK(condition) do{if(!(condition))return failed(__LINE__);}while(0)
static int closed(int fd){errno=0;return fcntl(fd,F_GETFD)<0&&errno==EBADF;}
static int exact_fds(int keep){
    DIR*directory=opendir("/proc/self/fd");if(!directory)return 0;
    int own=dirfd(directory),valid=1;struct dirent*entry;
    while((entry=readdir(directory))){char*end;long n=strtol(entry->d_name,&end,10);
        if(*end||n<3||n==keep||n==own)continue;
        valid=0;
    }
    closedir(directory);return valid;
}
static unsigned long long millis(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (unsigned long long)t.tv_sec*1000U+(unsigned long long)t.tv_nsec/1000000U;}

int main(int argc,char**argv){
    CHECK(argc==2);fixture_mode=argv[1];
    for(int fd=0;fd<3;fd++)if(fcntl(fd,F_GETFD)<0){
        int null=open("/dev/null",O_RDWR);CHECK(null>=0);
        if(null!=fd){CHECK(dup2(null,fd)==fd);close(null);}
    }
    struct rlimit descriptors;CHECK(getrlimit(RLIMIT_NOFILE,&descriptors)==0);
    CHECK(descriptors.rlim_max>=262144U);
    descriptors.rlim_cur=262144U;CHECK(setrlimit(RLIMIT_NOFILE,&descriptors)==0);
    int base=open("/dev/null",O_RDWR|O_CLOEXEC);CHECK(base>=3);
    int keep=211;CHECK(dup2(base,keep)==keep);
    CHECK(fcntl(keep,F_SETFD,FD_CLOEXEC)==0);
    target=base;
    int high=-1;
    if(strcmp(fixture_mode,"baseline")){
        high=70001;CHECK(dup2(base,high)==high);
    }
    if(!strcmp(fixture_mode,"high_keep")){
        close(keep);keep=100003;CHECK(dup2(base,keep)==keep);CHECK(fcntl(keep,F_SETFD,FD_CLOEXEC)==0);
    }
    if(!strcmp(fixture_mode,"closed_stdio")){
        CHECK(dup2(1,keep)==keep);report_fd=keep;
        close(0);close(1);close(2);
    }
    if(!strcmp(fixture_mode,"missing_proc"))fixture_root="/missing-synthetic-proc/fd";
    if(!strcmp(fixture_mode,"ordinary_proc"))fixture_root="/tmp";
    if(!strcmp(fixture_mode,"symlink_proc"))fixture_root="/proc/self";
    if(!strcmp(fixture_mode,"invalid_keep")){close(keep);keep=200003;}
    if(!strcmp(fixture_mode,"too_many"))for(int n=0;n<4100;n++)CHECK(fcntl(base,F_DUPFD_CLOEXEC,3)>=3);
    int before_flags=fcntl(keep,F_GETFD);
    unsigned long long begin=millis();
    int result;
    if(!strcmp(fixture_mode,"baseline")){
        long limit=sysconf(_SC_OPEN_MAX);if(limit<0||limit>65536)limit=65536;
        for(int fd=3;fd<limit;fd++)if(fd!=keep)fixture_close(fd);
        result=0;
    }else result=ntts_child_close_extra(keep);
    unsigned long long elapsed=millis()-begin;
    int expect_fail=!strcmp(fixture_mode,"missing_proc")||!strcmp(fixture_mode,"ordinary_proc")||!strcmp(fixture_mode,"symlink_proc")||
        !strcmp(fixture_mode,"read_error")||!strcmp(fixture_mode,"read_eintr_bound")||
        !strcmp(fixture_mode,"eio_close")||!strcmp(fixture_mode,"eio_scan_close")||!strcmp(fixture_mode,"oversize_read")||
        !strcmp(fixture_mode,"bad_record")||!strcmp(fixture_mode,"invalid_name")||
        !strcmp(fixture_mode,"overflow_name")||!strcmp(fixture_mode,"unterminated_name")||!strcmp(fixture_mode,"invalid_keep")||!strcmp(fixture_mode,"too_many");
    CHECK(result==(expect_fail?-1:0));
    if(scanner>=0)CHECK(closed(scanner));
    CHECK(read_calls<=128);
    if(!expect_fail){
        CHECK(closed(base));if(high>=0)CHECK(closed(high));
        CHECK(fcntl(keep,F_GETFD)==before_flags);
        CHECK(exact_fds(keep));
        if(!strcmp(fixture_mode,"closed_stdio"))CHECK(closed(0)&&closed(1)&&closed(2)&&scanner==0);
        if(!strcmp(fixture_mode,"eintr_close"))CHECK(target_close_calls==1);
        if(strcmp(fixture_mode,"baseline"))CHECK(close_calls<20);
    }
    dprintf(report_fd,"{\"passed\":true,\"result\":%d,\"close_calls\":%d,\"read_calls\":%d,\"elapsed_ms\":%llu,\"scanner_fd\":%d}\n",
        result,close_calls,read_calls,elapsed,scanner);
    return 0;
}
