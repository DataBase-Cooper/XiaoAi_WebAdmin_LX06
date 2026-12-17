/* Silent offline probe. Never launches LX06 services or reads user data.
 * Build/link against the exact candidate OEM sysroot; run ONLY by the device
 * operator after authorizing the test plan. QEMU results are host evidence.
 */
#define _GNU_SOURCE
#include <sys/stat.h>
#include <fcntl.h>
#include <errno.h>
#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>

static int initialized;
__attribute__((constructor)) static void init_probe(void) { initialized = 1; }
struct guarded { uint64_t before[2]; struct stat st; uint64_t after[2]; };
static struct guarded g;
static int failures;
static void reset(void) { memset(&g, 0xa5, sizeof(g)); errno = 0; }
static void check(int result, int error, int kind)
{
    const uint64_t marker = UINT64_C(0xa5a5a5a5a5a5a5a5);
    if ((error ? result != -1 || errno != error : result != 0) ||
        g.before[0] != marker || g.before[1] != marker ||
        g.after[0] != marker || g.after[1] != marker ||
        (!error && kind == 1 && (!S_ISREG(g.st.st_mode) || g.st.st_size != 7)) ||
        (!error && kind == 2 && !S_ISLNK(g.st.st_mode))) failures++;
}

int main(int argc, char **argv)
{
    char dir[] = "/tmp/lx06-stat225-XXXXXX", path[128], linkpath[128], absent[128];
    int n = 10000;
    int dfd = -1, fd = -1, setup = 0;
    if (argc == 2) {
        n = 0;
        for (const char *p = argv[1]; *p; ++p) {
            if (*p < '0' || *p > '9' || n > 10000) return 2;
            n = n * 10 + (*p - '0');
        }
    } else if (argc != 1) return 2;
    if (n < 1 || n > 100000 || !initialized || sizeof(struct stat) != 88) return 2;
    if (!mkdtemp(dir)) return 2;
    dfd = open(dir, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (dfd < 0) goto done;
    fd = openat(dfd, "data", O_RDWR | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    if (fd < 0 || write(fd, "stat225", 7) != 7 || symlinkat("data", dfd, "link") ||
        symlinkat("absent", dfd, "dangling")) goto done;
    snprintf(path, sizeof(path), "%s/data", dir);
    snprintf(linkpath, sizeof(linkpath), "%s/link", dir);
    snprintf(absent, sizeof(absent), "%s/absent", dir);
    setup = 1;
    for (int i = 0; i < n && !failures; ++i) {
        reset(); check(stat(path, &g.st), 0, 1);
        reset(); check(fstat(fd, &g.st), 0, 1);
        reset(); check(lstat(linkpath, &g.st), 0, 2);
        reset(); check(fstatat(dfd, "link", &g.st, 0), 0, 1);
        reset(); check(fstatat(dfd, "link", &g.st, AT_SYMLINK_NOFOLLOW), 0, 2);
        reset(); check(fstatat(AT_FDCWD, path, &g.st, 0), 0, 1);
        reset(); check(fstatat(fd, "", &g.st, AT_EMPTY_PATH), 0, 1);
        reset(); check(fstatat(dfd, "dangling", &g.st, AT_SYMLINK_NOFOLLOW), 0, 2);
        reset(); check(fstatat(dfd, "dangling", &g.st, 0), ENOENT, 0);
        reset(); check(fstatat(dfd, "absent", &g.st, 0), ENOENT, 0);
        reset(); check(fstat(-1, &g.st), EBADF, 0);
        reset(); check(fstatat(-1, "data", &g.st, 0), EBADF, 0);
        reset(); check(fstatat(dfd, "data", &g.st, (int)0x80000000u), EINVAL, 0);
        reset(); check(fstatat(dfd, "", &g.st, 0), ENOENT, 0);
        reset(); check(stat(absent, &g.st), ENOENT, 0);
        reset(); check(lstat(absent, &g.st), ENOENT, 0);
    }
    /* Sparse length only, no 2GiB allocation or writes. Native off32 must
     * report EOVERFLOW, not silently truncate or write a stat64 buffer. */
    if (ftruncate64(fd, INT64_C(2147483648))) failures++;
    else {
        reset(); check(stat(path, &g.st), EOVERFLOW, 0);
        reset(); check(fstat(fd, &g.st), EOVERFLOW, 0);
        reset(); check(lstat(path, &g.st), EOVERFLOW, 0);
        reset(); check(fstatat(dfd, "data", &g.st, 0), EOVERFLOW, 0);
    }
done:
    if (fd >= 0) close(fd);
    if (dfd >= 0) {
        unlinkat(dfd, "data", 0); unlinkat(dfd, "link", 0); unlinkat(dfd, "dangling", 0);
        close(dfd);
    }
    if (rmdir(dir)) failures++;
    printf("stat225 iterations=%d checks_per_iteration=16 overflow_checks=4 failures=%d setup=%d ctor=%d\n",
           n, failures, setup, initialized);
    return !setup || failures ? 1 : 0;
}
