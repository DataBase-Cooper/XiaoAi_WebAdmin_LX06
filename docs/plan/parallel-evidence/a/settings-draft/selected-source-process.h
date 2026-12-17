/* Private original-source process/incarnation core. Included only after the
 * original eo_saved_source and corresponding SETTINGS_STAT ABI declarations.
 * This is a live owner's local domain check, not arbitrary-root/PID-recycle/
 * namespace-inode-ABA authenticity. Missing namespace observation refuses. */
#ifndef LX06_SELECTED_SOURCE_PROCESS_H
#define LX06_SELECTED_SOURCE_PROCESS_H
#include <unistd.h>
static int64_t selected_source_process;
static uint64_t selected_source_serial,selected_source_namespace_device,selected_source_namespace_inode;
static int selected_source_namespace(uint64_t *device,uint64_t *inode){
 int fd=open("/proc/self/ns/pid",O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
 SETTINGS_STAT st;int valid=SETTINGS_FSTAT(fd,&st)==0&&S_ISREG(st.st_mode)&&st.st_ino!=0;
 int closed=close(fd)==0;if(!valid||!closed)return 0;
 *device=(uint64_t)st.st_dev;*inode=(uint64_t)st.st_ino;return 1;
}
static int selected_source_process_current(void){
 uint64_t device=0,inode=0;
 return selected_source_process==(int64_t)getpid()&&selected_source_namespace_inode&&
  selected_source_namespace(&device,&inode)&&device==selected_source_namespace_device&&inode==selected_source_namespace_inode;
}
static uint64_t selected_source_next(void){
 int64_t process=(int64_t)getpid();
 if(!selected_source_process){
  uint64_t device=0,inode=0;if(!selected_source_namespace(&device,&inode))return 0;
  selected_source_process=process;selected_source_namespace_device=device;selected_source_namespace_inode=inode;
 }
 /* Never rebind the first live owner domain after fork/namespace mismatch. */
 if(!selected_source_process_current()||selected_source_serial==UINT64_MAX)return 0;
 return ++selected_source_serial;
}
static int selected_source_local(const struct eo_saved_source *s){
 return s&&selected_source_process_current()&&s->token_process==(int64_t)getpid()&&s->token_incarnation;
}
static int selected_source_birth(struct eo_saved_source *s){
 uint64_t incarnation=selected_source_next();if(!incarnation)return 0;
 s->token_process=(int64_t)getpid();s->token_incarnation=incarnation;return 1;
}
#endif
