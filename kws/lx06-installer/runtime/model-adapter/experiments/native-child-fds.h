/* Isolated Linux child-FD cleanup experiment. No released caller uses this.
 *
 * After fork, use a fixed stack buffer and kernel getdents64; do not acquire a
 * DIR/stdio/allocator lock with opendir/readdir/sysconf. This Linux-only helper
 * assumes the freshly forked child has no other FD-creating threads/handlers.
 * It retains 0/1/2 only if originally open, and exactly one validated extra FD.
 * A bad/missing procfs, malformed/overlarge scan or unexpected close error is
 * a refusal: callers MUST _exit before exec, never fall back to a guessed range.
 */
#ifndef LX06_NATIVE_CHILD_FDS_H
#define LX06_NATIVE_CHILD_FDS_H
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/syscall.h>
#include <sys/vfs.h>
#include <unistd.h>

#ifndef NTTS_CHILD_FD_ROOT
#define NTTS_CHILD_FD_ROOT "/proc/self/fd"
#endif
#ifndef NTTS_CHILD_FD_OPEN
#define NTTS_CHILD_FD_OPEN(path,flags) open((path),(flags))
#endif
#ifndef NTTS_CHILD_FD_CLOSE
#define NTTS_CHILD_FD_CLOSE(fd) close((fd))
#endif
#ifndef NTTS_CHILD_FD_READ
#define NTTS_CHILD_FD_READ(fd,buffer,bytes) syscall(SYS_getdents64,(fd),(buffer),(bytes))
#endif
#ifndef NTTS_CHILD_FD_FS
#define NTTS_CHILD_FD_FS(fd,info) syscall(SYS_fstatfs,(fd),(info))
#endif
#define NTTS_CHILD_FD_BUFFER 4096U
#define NTTS_CHILD_FD_MAX_RECORDS 4096U
#define NTTS_CHILD_FD_MAX_READS 128U

static inline int ntts_child_close_one(int fd) {
    int result=NTTS_CHILD_FD_CLOSE(fd);
    /* Linux releases a non-EBADF descriptor before reporting close errors.
     * Never retry EINTR: it could close a subsequently reused descriptor.
     * EBADF already means no descriptor. Other errors refuse the later exec.
     */
    return result==0||errno==EINTR||errno==EBADF?0:-1;
}

static inline int ntts_child_close_extra(int keep) {
    if(keep>=3&&fcntl(keep,F_GETFD)<0)return -1;
    int scan=NTTS_CHILD_FD_OPEN(NTTS_CHILD_FD_ROOT,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(scan<0)return -1;
    struct statfs filesystem;
    int result=-1;
    /* A normal empty directory must not look like an empty FD table. The
     * native Linux fstatfs ABI and first f_type field are checked on stock ARM.
     */
    if(NTTS_CHILD_FD_FS(scan,&filesystem)||filesystem.f_type!=0x9fa0L)goto done;
    unsigned char buffer[NTTS_CHILD_FD_BUFFER];
    unsigned records=0;
    for(unsigned reads=0;reads<NTTS_CHILD_FD_MAX_READS;reads++) {
        long size=NTTS_CHILD_FD_READ(scan,buffer,sizeof(buffer));
        if(size<0){if(errno==EINTR)continue;goto done;}
        if(!size){result=0;goto done;}
        if((unsigned long)size>sizeof(buffer))goto done;
        size_t offset=0;
        while(offset<(size_t)size) {
            /* Linux dirent64: ino/off are 8 bytes each, reclen 2, type 1,
             * then a NUL-terminated name. Decode the two bytes instead of
             * casting unaligned/aliased user storage into a native struct.
             */
            if((size_t)size-offset<24U||++records>NTTS_CHILD_FD_MAX_RECORDS)goto done;
#if __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
            unsigned length=(unsigned)buffer[offset+16U]|((unsigned)buffer[offset+17U]<<8);
#else
            unsigned length=((unsigned)buffer[offset+16U]<<8)|(unsigned)buffer[offset+17U];
#endif
            if(length<24U||(length&7U)||(size_t)length>(size_t)size-offset)goto done;
            const unsigned char*name=buffer+offset+19U;
            size_t capacity=(size_t)length-19U,n=0;
            while(n<capacity&&name[n])n++;
            if(!n||n==capacity)goto done;
            if(!((n==1U&&name[0]=='.')||(n==2U&&name[0]=='.'&&name[1]=='.'))) {
                unsigned value=0;
                if(n>10U||(n>1U&&name[0]=='0'))goto done;
                for(size_t i=0;i<n;i++) {
                    if(name[i]<'0'||name[i]>'9')goto done;
                    unsigned digit=(unsigned)(name[i]-'0');
                    if(value>((unsigned)INT_MAX-digit)/10U)goto done;
                    value=value*10U+digit;
                }
                int fd=(int)value;
                if(fd>=3&&fd!=scan&&fd!=keep&&ntts_child_close_one(fd))goto done;
            }
            offset+=(size_t)length;
        }
    }
done:
    if(ntts_child_close_one(scan))result=-1;
    return result;
}
#endif
