/* Research-only local pipe client. A snapshot contains device credentials.
 * Run on the speaker, with stdout connected directly to the isolated worker.
 * Never save stdout, print it to a terminal, or send it to the development host.
 * No Engine, network service, shell invocation or credential-file reads here.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/un.h>
#include <unistd.h>

#ifndef LX06_SNAPSHOT_SOCKET
#define LX06_SNAPSHOT_SOCKET "/tmp/lx06-native-sdk-snapshot.sock"
#endif
#define SNAPSHOT_MAX (96u * 1024u)

/* New cross headers redirect lstat to a symbol absent in stock glibc 2.25.
 * Use its published ARM stat64 entry point and matching large-file layout.
 */
#ifdef __arm__
typedef struct stat64 SnapshotStat;
extern int __lxstat64(int, const char *, struct stat64 *);
#define SNAPSHOT_LSTAT(path, output) __lxstat64(3, path, output)
#else
typedef struct stat SnapshotStat;
#define SNAPSHOT_LSTAT(path, output) lstat(path, output)
#endif

static int failure(const char *label, int status) {
    /* Fixed labels only: no payload, identity, token, URL or errno text. */
    fprintf(stderr, "snapshot-client: %s\n", label);
    return status;
}

int main(int argc, char **argv) {
    if (argc != 3 || strcmp(argv[1], "--expect-pid"))
        return failure("usage: --expect-pid MICO_PID", 2);
    char *end = NULL;
    errno = 0;
    long expected = strtol(argv[2], &end, 10);
    if (errno || !end || *end || expected <= 1 || expected > INT_MAX)
        return failure("invalid expected pid", 2);
    if (geteuid() != 0) return failure("root required", 3);

    signal(SIGPIPE, SIG_IGN);
    alarm(8); /* Includes connect, bounded IPC and a blocked downstream pipe. */
    const char *path = LX06_SNAPSHOT_SOCKET;
    SnapshotStat info;
    if (SNAPSHOT_LSTAT(path, &info) || !S_ISSOCK(info.st_mode) || info.st_uid != 0 ||
        (info.st_mode & 0077))
        return failure("unsafe or unavailable socket", 3);
    struct sockaddr_un address = {0};
    address.sun_family = AF_UNIX;
    if (strlen(path) >= sizeof(address.sun_path))
        return failure("socket path too long", 3);
    memcpy(address.sun_path, path, strlen(path) + 1);
    int fd = socket(AF_UNIX, SOCK_SEQPACKET | SOCK_CLOEXEC, 0);
    if (fd < 0) return failure("socket failed", 4);
    if (connect(fd, (struct sockaddr *)&address, sizeof(address))) {
        close(fd);
        return failure("connect failed", 4);
    }
    struct ucred peer = {0};
    socklen_t length = sizeof(peer);
    if (getsockopt(fd, SOL_SOCKET, SO_PEERCRED, &peer, &length) ||
        length != sizeof(peer) || peer.uid != 0 || peer.pid != (pid_t)expected) {
        close(fd);
        return failure("unexpected server", 3);
    }
    if (send(fd, "S", 1, MSG_NOSIGNAL) != 1) {
        close(fd);
        return failure("request failed", 4);
    }
    struct pollfd ready = {.fd = fd, .events = POLLIN};
    int waited;
    do { waited = poll(&ready, 1, 4000); } while (waited < 0 && errno == EINTR);
    if (waited != 1 || !(ready.revents & POLLIN)) {
        close(fd);
        return failure("response unavailable", 4);
    }
    unsigned char *wire = malloc(SNAPSHOT_MAX + 1u);
    if (!wire) { close(fd); return failure("allocation failed", 4); }
    struct iovec iov = {.iov_base = wire, .iov_len = SNAPSHOT_MAX + 1u};
    struct msghdr message = {.msg_iov = &iov, .msg_iovlen = 1};
    ssize_t count = recvmsg(fd, &message, MSG_TRUNC);
    close(fd);
    if (count < 2 || (size_t)count > SNAPSHOT_MAX ||
        (message.msg_flags & MSG_TRUNC) || wire[0] != '{' ||
        memchr(wire, 0, (size_t)count)) {
        free(wire);
        return failure("invalid or oversized response", 4);
    }
    size_t sent = 0;
    while (sent < (size_t)count) {
        ssize_t n = write(STDOUT_FILENO, wire + sent, (size_t)count - sent);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) {
            memset(wire, 0, (size_t)count);
            free(wire);
            return failure("downstream unavailable", 4);
        }
        sent += (size_t)n;
    }
    memset(wire, 0, (size_t)count);
    free(wire);
    return 0;
}
