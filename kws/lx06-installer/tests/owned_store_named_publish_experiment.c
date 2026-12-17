/* Offline experiment only; not connected to owned_store or management paths. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <sys/stat.h>
#include <unistd.h>

int named_publish(int dir, const void *bytes, size_t len) {
    const unsigned char *p = bytes;
    struct stat st;
    size_t off = 0;
    int fd, saved;
    if ((!bytes && len) || !len) { errno = EINVAL; return -1; }
    if (fstatat(dir, ".owned-manifest", &st, AT_SYMLINK_NOFOLLOW) == 0) {
        errno = EEXIST; return -1;
    }
    if (errno != ENOENT) return -1;
    fd = openat(dir, ".owned-stage", O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (fd < 0) return -1;
    while (off < len) {
        ssize_t n = write(fd, p + off, len - off);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) { if (!n) errno = EIO; goto fail; }
        off += (size_t)n;
    }
    if (fsync(fd) < 0) goto fail;
    if (close(fd) < 0) return -1;
    if (linkat(dir, ".owned-stage", dir, ".owned-manifest", 0) < 0) return -1;
    if (unlinkat(dir, ".owned-stage", 0) < 0) return -1;
    if (fsync(dir) < 0) return -1;
    return 0;
fail:
    saved = errno;
    (void)close(fd);
    errno = saved;
    return -1;
}
