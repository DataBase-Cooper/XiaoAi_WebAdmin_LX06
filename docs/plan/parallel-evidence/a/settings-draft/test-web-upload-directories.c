/* Synthetic hooks around original directory creation and existing upload. */
#define WEB_UPLOAD_NO_MAIN
#include "test-web-upload.c"
static int ud_mkdir_fault,ud_chmod_fault;
void ud_faults(int mkdir_fault,int chmod_fault) { ud_mkdir_fault=mkdir_fault;ud_chmod_fault=chmod_fault; }
int __real_mkdirat(int,const char *,mode_t);
int __real_fchmod(int,mode_t);
int __wrap_mkdirat(int fd,const char *name,mode_t mode) {
    if(upload_directories_active&&ud_mkdir_fault==(int)upload_directories_active->index+1) {
        errno=EIO;return -1;
    }
    return __real_mkdirat(fd,name,mode);
}
int __wrap_fchmod(int fd,mode_t mode) {
    if(upload_directories_active&&ud_chmod_fault==(int)upload_directories_active->index+1) {
        errno=EIO;return -1;
    }
    return __real_fchmod(fd,mode);
}
static void upload_directories_event(unsigned stage) {
    if(up.event) up.event(200+(int)stage);
    if(up.at==200+(int)stage) up_action(up.action);
}
int ud_active(void) { return upload_directories_active!=NULL; }
#ifndef WEB_UPLOAD_DIRECTORIES_NO_MAIN
static int ud_fd_count(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(void) {
    const char head[]="Content-Type: multipart/form-data; boundary=synthetic\r\n";
    const char body[]="--synthetic\r\nContent-Disposition: form-data; name=\"file\"; filename=\"upload.sh\"\r\n"
        "\r\n#!/bin/sh\r\nexit 2\r\n\r\n--synthetic--\r\n";
    int before=ud_fd_count();
    for(unsigned cycle=0;cycle<20;cycle++) {
        if(up_reset()||up_run(head,body,sizeof(body)-1,NULL,NULL,NULL)||
           up.outcome.start_status||up.outcome.writer_status||up.outcome.managed_result||ud_active()) return 10;
        int total=up.syncs;
        const int stages[]={201,202,203,220,221,222,230,231,232};
        for(unsigned i=0;i<sizeof(stages)/sizeof(stages[0]);i++) for(int action=1;action<=3;action++) {
            if(up_reset()) return 11;
            up_inject(stages[i],action,0,0,0);
            if(up_run(head,body,sizeof(body)-1,NULL,NULL,NULL)||up.outcome.writer_status!=-3||
               up.outcome.managed_result!=777||up.slot.active||ud_active()) return 12;
        }
        for(int fault=1;fault<=total;fault++) {
            if(up_reset()) return 13;
            up_inject(0,0,0,0,fault);
            if(up_run(head,body,sizeof(body)-1,NULL,NULL,NULL)||up.slot.active||ud_active()) return 14;
        }
        for(int fault=1;fault<=3;fault++) {
            if(up_reset()) return 17;
            ud_faults(0,fault);
            if(up_run(head,body,sizeof(body)-1,NULL,NULL,NULL)||up.outcome.writer_status!=-3||
               up.outcome.managed_result!=777||up.slot.active||ud_active()) return 18;
        }
        ud_faults(0,0);
        up_close();
        if(ud_fd_count()!=before) return 15;
    }
    puts("20 directory preparation/writer cycles, 27 cancellations per cycle, all fsync faults, stable fds");
    return 0;
}
#endif
