/* One-boot recovery: add bounded swap without touching active pools. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/swap.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#ifdef LX06_GLIBC225
/* OEM ARM glibc predates the direct stat and mknod entry points. */
typedef struct stat64 reserve_stat;
extern int __lxstat64(int, const char *, reserve_stat *);
extern int __fxstat64(int, int, reserve_stat *);
extern int __xmknod(int, const char *, mode_t, dev_t *);
extern int reserve_sscanf(const char *, const char *, ...) __asm__("__isoc99_sscanf");
extern int reserve_fscanf(FILE *, const char *, ...) __asm__("__isoc99_fscanf");
#define reserve_lstat(path, st) __lxstat64(3, (path), (st))
#define reserve_fstat(fd, st) __fxstat64(3, (fd), (st))
#define reserve_mknod(path, mode, dev) __xmknod(0, (path), (mode), &(dev))
#else
typedef struct stat reserve_stat;
#define reserve_sscanf sscanf
#define reserve_fscanf fscanf
#define reserve_lstat lstat
#define reserve_fstat fstat
#define reserve_mknod mknod
#endif

#define MIB (1024u * 1024u)
#define CAPACITY (6u * MIB)
#define LIMIT (7u * MIB)
#define CONTROL "/sys/class/zram-control/"
#define PRIMARY "/sys/block/zram0/"
#define SECONDARY "/sys/block/zram1/"

static int put(const char *path, unsigned long value) {
    char data[32];
    int len = snprintf(data, sizeof data, "%lu\n", value);
    int fd = open(path, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) return -1;
    int ok = write(fd, data, (size_t)len) == len;
    close(fd);
    return ok ? 0 : -1;
}

static int get(const char *path, unsigned long *value) {
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    int ok = reserve_fscanf(f, "%lu", value) == 1;
    fclose(f);
    return ok ? 0 : -1;
}

static int swap_device(FILE *f, const char *expected) {
    char buf[256], device[96];
    return fgets(buf, sizeof buf, f) && reserve_sscanf(buf, "%95s", device) == 1 &&
        !strcmp(device, expected);
}

static int eligible(int extra_id) {
    char buf[160];
    unsigned long avail = 0, swap_free = 0, size, limit;
    FILE *f = fopen("/proc/meminfo", "r");
    if (!f) return 0;
    while (fgets(buf, sizeof buf, f)) {
        if (reserve_sscanf(buf, "MemAvailable: %lu kB", &avail) == 1) continue;
        (void)reserve_sscanf(buf, "SwapFree: %lu kB", &swap_free);
    }
    fclose(f);
    if (avail < 37000 || swap_free >= 4096 ||
        get(PRIMARY "disksize", &size) || size != 24u * MIB ||
        get(PRIMARY "mem_limit", &limit) ||
        (limit != 12u * MIB && limit != (extra_id == 1 ? 8u : 10u) * MIB)) return 0;
    if (extra_id == 2 &&
        (get(SECONDARY "disksize", &size) || size != CAPACITY ||
         get(SECONDARY "mem_limit", &limit) || limit != LIMIT)) return 0;
    f = fopen("/proc/swaps", "r");
    if (!f) return 0;
    int ok = fgets(buf, sizeof buf, f) && swap_device(f, "/dev/zram0") &&
        (extra_id == 1 || swap_device(f, "/dev/zram1")) &&
        !fgets(buf, sizeof buf, f) && !ferror(f);
    fclose(f);
    return ok;
}

int main(int argc, char **argv) {
    if ((argc != 2 && argc != 3) || (strcmp(argv[1], "--check") && strcmp(argv[1], "--activate")) ||
        (argc == 3 && strcmp(argv[2], "--after-first-reserve"))) return 2;
    int extra_id = argc == 3 ? 2 : 1;
    const char *device = extra_id == 1 ? "/dev/zram1" : "/dev/zram2";
    const char *dev_attr = extra_id == 1 ? SECONDARY "dev" : "/sys/block/zram2/dev";
    const char *size_attr = extra_id == 1 ? SECONDARY "disksize" : "/sys/block/zram2/disksize";
    const char *limit_attr = extra_id == 1 ? SECONDARY "mem_limit" : "/sys/block/zram2/mem_limit";
    reserve_stat st;
    int lock = open("/tmp/lx06-zram.lock", O_WRONLY | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (lock < 0 || flock(lock, LOCK_EX | LOCK_NB) || !eligible(extra_id) ||
        !access(dev_attr, F_OK) || !reserve_lstat(device, &st)) return 3;
    if (!strcmp(argv[1], "--check")) return 0;

    if (sysconf(_SC_PAGESIZE) != 4096) return 3;
    unsigned char header[4096] = {0};
    uint32_t fields[] = {1, CAPACITY / sizeof header - 1, 0};
    memcpy(header + 1024, fields, sizeof fields);
    memcpy(header + sizeof header - 10, "SWAPSPACE2", 10);

    /* Reading hot_add creates a device. Unwind only that device on failure. */
    unsigned long id, value;
    if (get(CONTROL "hot_add", &id)) return 4;
    int created = 0;
    if (id != (unsigned long)extra_id) goto fail;
    FILE *f = fopen(dev_attr, "r");
    unsigned int major_id, minor_id;
    if (!f) goto fail;
    int valid = reserve_fscanf(f, "%u:%u", &major_id, &minor_id) == 2;
    fclose(f);
    if (!valid) goto fail;
    dev_t dev = makedev(major_id, minor_id);
    if (reserve_mknod(device, S_IFBLK | 0600, dev) == 0) created = 1;
    if (reserve_lstat(device, &st) || !S_ISBLK(st.st_mode) || st.st_rdev != dev ||
        get(size_attr, &value) || value ||
        put(size_attr, CAPACITY) ||
        put(limit_attr, LIMIT) ||
        get(limit_attr, &value) || value != LIMIT) goto fail;

    int fd = open(device, O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) goto fail;
    int ready = !reserve_fstat(fd, &st) && S_ISBLK(st.st_mode) && st.st_rdev == dev &&
        write(fd, header, sizeof header) == sizeof header && !fsync(fd);
    close(fd);
    /* Prefer the new pool; keep the existing pool online. */
    int priority = extra_id + 9;
    if (!ready || !eligible(extra_id) || swapon(device, SWAP_FLAG_PREFER | priority)) goto fail;
    printf("zram%d active: 6 MiB logical, 7 MiB max physical, priority %d\n", extra_id, priority);
    return 0;

fail:
    if (put(CONTROL "hot_remove", id)) perror("zram hot_remove");
    else if (created) (void)unlink(device);
    fputs("zram reserve activation failed\n", stderr);
    return 4;
}
