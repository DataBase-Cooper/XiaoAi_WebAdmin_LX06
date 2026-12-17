/* Offline proof only. No watcher integration, no production lifecycle claim. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t stop;
static void on_stop(int s) { (void)s; stop = 1; }
static long long now_ms(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return -1;
    return (long long)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}
/* The child is created only by this process; no shell and no grandchildren. */
static pid_t spawn(char **args, int role, int *fds, pid_t parent) {
    pid_t p = fork();
    if (p != 0) return p;
    if (prctl(PR_SET_PDEATHSIG, SIGKILL) || getppid() != parent) _exit(126);
    if (signal(SIGTERM, SIG_DFL) == SIG_ERR || signal(SIGINT, SIG_DFL) == SIG_ERR) _exit(126);
    sigset_t mask; sigemptyset(&mask);
    if (sigprocmask(SIG_SETMASK, &mask, NULL)) _exit(126);
    /* Avoid dup2 clobbering a different pipe endpoint. */
    int src = fcntl(fds[role == 0 ? 3 : role == 1 ? 1 : 0], F_DUPFD_CLOEXEC, 10);
    if (src < 0) _exit(126);
    for (int i = 0; i < 4; i++) close(fds[i]);
    int dest = role == 0 ? 3 : role == 1 ? STDOUT_FILENO : STDIN_FILENO;
    if (dup2(src, dest) < 0) _exit(126);
    close(src);
    if (role != 2) close(STDIN_FILENO);
    execvp(args[0], args);
    _exit(127);
}
int main(int argc, char **argv) {
    char *end; long ms; int a, b, fds[4] = {-1,-1,-1,-1};
    int fault = 0, requested = 0, ready = 0, status;
    pid_t kids[3] = {-1,-1,-1};
    struct sigaction sa;
    if (argc < 7) return 2;
    errno = 0; ms = strtol(argv[1], &end, 10);
    if (errno || *end || ms < 1 || ms > 60000) return 2;
    for (a = 2; a < argc && strcmp(argv[a], "--"); a++) {}
    for (b = a + 1; b < argc && strcmp(argv[b], "--"); b++) {}
    if (a == 2 || a >= argc || b == a + 1 || b >= argc - 1) return 2;
    argv[a] = argv[b] = NULL;
    memset(&sa, 0, sizeof(sa)); sigemptyset(&sa.sa_mask); sa.sa_handler = on_stop;
    if (sigaction(SIGINT, &sa, NULL) || sigaction(SIGTERM, &sa, NULL)) return 2;
    sa.sa_handler = SIG_DFL;
    if (sigaction(SIGCHLD, &sa, NULL)) return 2;
    if (pipe2(&fds[0], O_CLOEXEC)) return 2;
    if (pipe2(&fds[2], O_CLOEXEC)) { close(fds[0]); close(fds[1]); return 2; }
    long long deadline = now_ms();
    if (deadline < 0) fault = 1; else deadline += ms;
    char **commands[3] = {&argv[2], &argv[a+1], &argv[b+1]};
    pid_t parent = getpid();
    for (int i = 0; i < 3 && !fault && !stop; i++) {
        kids[i] = spawn(commands[i], i, fds, parent);
        if (kids[i] < 0) fault = 1;
    }
    close(fds[0]); close(fds[1]); close(fds[3]);
    struct pollfd pf[2] = {{STDIN_FILENO, POLLIN | POLLHUP, 0}, {fds[2], POLLIN | POLLHUP, 0}};
    while (!fault && !requested) {
        if (stop) { requested = 1; break; }
        for (int i = 0; i < 3; i++) if (kids[i] > 0) {
            siginfo_t info; memset(&info, 0, sizeof(info));
            if (waitid(P_PID, kids[i], &info, WEXITED | WSTOPPED | WNOHANG | WNOWAIT)) {
                if (errno != EINTR) { if (errno == ECHILD) kids[i] = -1; fault = 1; }
            } else if (info.si_pid) fault = 1;
        }
        long long t = now_ms();
        if (t < 0 || (!ready && t >= deadline)) fault = 1;
        if (fault) break;
        int n = poll(pf, ready ? 1 : 2, 25);
        if (n < 0 && errno != EINTR) { fault = 1; break; }
        if (n <= 0) continue;
        if (pf[0].revents & (POLLIN | POLLHUP | POLLERR | POLLNVAL)) {
            char c; ssize_t r = read(pf[0].fd, &c, 1);
            if (!r || (r == 1 && c == 'Q')) requested = 1;
            else if (r < 0 && errno != EINTR) fault = 1;
        }
        if (!ready && pf[1].revents) {
            char c; ssize_t r = read(pf[1].fd, &c, 1);
            if (r == 1 && c == 'R') ready = 1;
            else if (r < 0 && errno == EINTR) continue;
            else fault = 1;
        }
    }
    close(fds[2]);
    /* WNOWAIT pins each PID until all signals have been sent. */
    for (int i = 0; i < 3; i++) if (kids[i] > 0 && kill(kids[i], SIGKILL) && errno != ESRCH) fault = 1;
    for (int i = 0; i < 3; i++) if (kids[i] > 0) {
        pid_t r; do { r = waitpid(kids[i], &status, 0); } while (r < 0 && errno == EINTR);
        if (r != kids[i]) fault = 1;
        kids[i] = -1;
    }
    return fault ? 1 : 0;
}
