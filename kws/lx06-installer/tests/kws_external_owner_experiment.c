/* Linux host-only proof. NOT installed or wired into production. */
#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

/* A procfs PID is only a hint. Confirm this exact pidfd is our child before
 * signalling; the single-threaded owner is the sole reaper. Skip children
 * already observed exited; a pidfd cannot retarget a recycled identity. */
static int signal_child(pid_t pid) {
    int fd = (int)syscall(SYS_pidfd_open, pid, 0);
    if (fd < 0) return errno == ESRCH ? 0 : -1;
    siginfo_t si; memset(&si, 0, sizeof(si));
    if (waitid(P_PIDFD, (id_t)fd, &si, WEXITED | WNOHANG | WNOWAIT)) {
        int e = errno; close(fd);
        return e == ECHILD || e == ESRCH ? 0 : -1;
    }
    int result = 0;
    if (!si.si_pid && syscall(SYS_pidfd_send_signal, fd, SIGKILL, NULL, 0) && errno != ESRCH)
        result = -1;
    close(fd);
    return result;
}

/* proc children is discovery only: identity and parentage must be checked via
 * waitid on pidfd, not inferred from this list. */
static int scan(pid_t watcher, int terminate, int *other) {
    FILE *f = fopen("/proc/self/task/self/children", "r");
    if (!f) {
        char path[96];
        snprintf(path, sizeof(path), "/proc/self/task/%ld/children", (long)getpid());
        f = fopen(path, "r");
    }
    if (!f) return -1;
    long n; int ret = 0;
    while (fscanf(f, "%ld", &n) == 1) {
        if (n <= 0 || (pid_t)n != n) { ret = -1; break; }
        if ((pid_t)n != watcher) *other = 1;
        if (terminate && signal_child((pid_t)n)) { ret = -1; break; }
    }
    if (ferror(f)) ret = -1;
    if (fclose(f)) ret = -1;
    return ret;
}

int main(int argc, char **argv) {
    struct sigaction sa; memset(&sa, 0, sizeof(sa));
    sa.sa_handler = SIG_DFL; sigemptyset(&sa.sa_mask);
    if (argc != 2 || sigaction(SIGCHLD, &sa, NULL) || prctl(PR_SET_CHILD_SUBREAPER, 1)) return 2;
    int gate[2], unused = 0;
    if (scan(-1, 0, &unused) || pipe(gate)) return 2;
    pid_t watcher = fork();
    if (watcher < 0) { close(gate[0]); close(gate[1]); return 2; }
    if (!watcher) {
        char byte; close(gate[1]);
        ssize_t n; do n = read(gate[0], &byte, 1); while (n < 0 && errno == EINTR);
        close(gate[0]);
        if (n != 1 || byte != 'G') _exit(126);
        execl("/bin/sh", "sh", argv[1], (char *)NULL); _exit(127);
    }
    close(gate[0]);
    int watcher_fd = (int)syscall(SYS_pidfd_open, watcher, 0);
    siginfo_t check; memset(&check, 0, sizeof(check));
    if (watcher_fd < 0 || waitid(P_PIDFD, (id_t)watcher_fd, &check, WEXITED | WNOHANG | WNOWAIT) ||
        check.si_pid || syscall(SYS_pidfd_send_signal, watcher_fd, 0, NULL, 0)) {
        close(gate[1]); if (watcher_fd >= 0) close(watcher_fd);
        while (waitpid(watcher, NULL, 0) < 0 && errno == EINTR) {}
        return 2;
    }
    if (write(gate[1], "G", 1) != 1) { close(gate[1]); close(watcher_fd); while (waitpid(watcher, NULL, 0) < 0 && errno == EINTR) {} return 2; }
    close(gate[1]);
    int fault = 0;
    for (;;) {
        siginfo_t si; memset(&si, 0, sizeof(si));
        if (waitid(P_PIDFD, (id_t)watcher_fd, &si, WEXITED | WNOHANG | WNOWAIT)) { fault = 1; break; }
        int other = 0;
        if (scan(watcher, 0, &other) || other || si.si_pid) { fault = 1; break; }
        struct timespec delay = {0, 10000000}; nanosleep(&delay, NULL);
    }
    if (signal_child(watcher)) fault = 1;
    int status; pid_t r;
    do r = waitpid(watcher, &status, 0); while (r < 0 && errno == EINTR);
    if (r != watcher) fault = 1;
    close(watcher_fd);
    for (;;) {
        int unused = 0;
        if (scan(-1, 1, &unused)) { fault = 1; break; }
        do r = waitpid(-1, &status, WNOHANG); while (r < 0 && errno == EINTR);
        if (r < 0 && errno == ECHILD) break;
        if (r < 0) { fault = 1; break; }
        if (!r) { struct timespec delay = {0, 10000000}; nanosleep(&delay, NULL); }
    }
    return fault ? 1 : 0;
}
