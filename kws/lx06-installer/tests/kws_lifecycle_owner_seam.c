/* Offline lifecycle seam: NOT wired into the production watcher. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static volatile sig_atomic_t stop;
static void handler(int sig) { (void)sig; stop = 1; }
static long long millis(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) return -1;
    return (long long)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}
static pid_t start(char **args, int r, int w, int marker) {
    pid_t p = fork();
    if (p != 0) return p;
    signal(SIGINT, SIG_DFL); signal(SIGTERM, SIG_DFL);
    close(r);
    if (marker) {
        if (w != 3 && dup2(w, 3) < 0) _exit(126);
        if (w != 3) close(w);
    } else close(w);
    execvp(args[0], args);
    _exit(127);
}
int main(int argc, char **argv) {
    int i, fds[2], status, fault = 0, ready = 0;
    long ms; char *end;
    long long deadline, now;
    pid_t kids[2] = {-1, -1};
    struct sigaction sa;
    struct pollfd pf;
    if (argc < 5) return 2;
    errno = 0; ms = strtol(argv[1], &end, 10);
    if (errno || *end || ms < 1 || ms > 60000) return 2;
    for (i = 2; i < argc && strcmp(argv[i], "--"); i++) {}
    if (i == 2 || i >= argc-1) return 2;
    argv[i] = NULL;
    memset(&sa, 0, sizeof(sa)); sigemptyset(&sa.sa_mask); sa.sa_handler = handler;
    if (sigaction(SIGTERM, &sa, NULL) || sigaction(SIGINT, &sa, NULL)) return 2;
    sa.sa_handler = SIG_DFL;
    if (sigaction(SIGCHLD, &sa, NULL) || pipe(fds)) return 2;
    now = millis();
    if (now < 0) { close(fds[0]); close(fds[1]); return 2; }
    deadline = now + ms;
    kids[0] = start(&argv[2], fds[0], fds[1], 1);
    if (kids[0] > 0) kids[1] = start(&argv[i+1], fds[0], fds[1], 0);
    close(fds[1]);
    if (kids[0] < 0 || kids[1] < 0) fault = 1;
    pf.fd = fds[0]; pf.events = POLLIN | POLLHUP; pf.revents = 0;
    while (!fault && !stop) {
        int n;
        for (int k = 0; k < 2; k++) {
            pid_t p = waitpid(kids[k], &status, WNOHANG | WUNTRACED);
            if (p == kids[k]) {
                if (WIFEXITED(status) || WIFSIGNALED(status)) kids[k] = -1;
                fault = 1;
            } else if (p < 0 && errno != EINTR) { kids[k] = -1; fault = 1; }
        }
        now = millis();
        if (now < 0 || (!ready && now >= deadline)) fault = 1;
        if (fault || stop) break;
        n = poll(&pf, ready ? 0 : 1, 25);
        if (n < 0 && errno != EINTR) fault = 1;
        if (n > 0 && pf.revents) {
            char c;
            ssize_t r = read(pf.fd, &c, 1);
            if (r == 1 && c == 'R') ready = 1;
            else if (r == 0 || (r == 1 && c != 'R') || (r < 0 && errno != EINTR)) fault = 1;
        }
    }
    close(fds[0]);
    /* All positive PIDs are direct, unreaped children, not reusable PIDs. */
    for (int k = 0; k < 2; k++) if (kids[k] > 0) kill(kids[k], SIGKILL);
    for (int k = 0; k < 2; k++) if (kids[k] > 0)
        while (waitpid(kids[k], &status, 0) < 0 && errno == EINTR) {}
    return fault ? 1 : 0;
}
