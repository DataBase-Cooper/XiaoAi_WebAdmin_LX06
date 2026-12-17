/* TEST ONLY: single-threaded sole reaper; no procfs PID discovery, no pidfds. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static int observe(pid_t p, int flags, int code, int status) {
    siginfo_t si;
    int r;
    memset(&si, 0, sizeof(si));
    do { r = waitid(P_PID, (id_t)p, &si, flags | WNOWAIT); } while (r < 0 && errno == EINTR);
    return r == 0 && si.si_pid == p && si.si_code == code && si.si_status == status ? 0 : -1;
}

int main(void) {
    struct sigaction sa;
    int pipefd[2] = {-1, -1}, status, ok = 0;
    pid_t stopped = -1, dead = -1, sentinel = -1;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = SIG_DFL;
    sigemptyset(&sa.sa_mask);
    /* Reset inherited SIG_IGN and SA_NOCLDWAIT before forking. */
    if (sigaction(SIGCHLD, &sa, NULL) || pipe(pipefd)) goto cleanup;
    stopped = fork();
    if (stopped == 0) { close(pipefd[0]); close(pipefd[1]); raise(SIGSTOP); _exit(77); }
    if (stopped < 0) goto cleanup;
    dead = fork();
    if (dead == 0) { close(pipefd[0]); close(pipefd[1]); _exit(42); }
    if (dead < 0) goto cleanup;
    sentinel = fork();
    if (sentinel == 0) {
        char c;
        close(pipefd[1]);
        ssize_t n;
        do { n = read(pipefd[0], &c, 1); } while (n < 0 && errno == EINTR);
        _exit(n == 1 && c == 'Q' ? 0 : 3);
    }
    if (sentinel < 0) goto cleanup;
    close(pipefd[0]); pipefd[0] = -1;
    if (observe(stopped, WSTOPPED, CLD_STOPPED, SIGSTOP) ||
        observe(stopped, WSTOPPED | WNOHANG, CLD_STOPPED, SIGSTOP) ||
        observe(dead, WEXITED, CLD_EXITED, 42) ||
        observe(dead, WEXITED | WNOHANG, CLD_EXITED, 42)) goto cleanup;
    /* Both numbers are unreaped direct fork children. Signal before any reap. */
    if (kill(stopped, SIGKILL) || kill(dead, SIGKILL)) goto cleanup;
    if (observe(stopped, WEXITED, CLD_KILLED, SIGKILL) ||
        observe(dead, WEXITED | WNOHANG, CLD_EXITED, 42)) goto cleanup;
    if (write(pipefd[1], "Q", 1) != 1) goto cleanup;
    close(pipefd[1]); pipefd[1] = -1;
    if (observe(sentinel, WEXITED, CLD_EXITED, 0)) goto cleanup;
    ok = 1;
cleanup:
    if (pipefd[0] >= 0) close(pipefd[0]);
    if (pipefd[1] >= 0) close(pipefd[1]);
    /* On failure signal only our still-unreaped direct fork children. */
    pid_t kids[] = {stopped, dead, sentinel};
    if (!ok) for (int i = 0; i < 3; i++) if (kids[i] > 0) (void)kill(kids[i], SIGKILL);
    for (int i = 0; i < 3; i++) if (kids[i] > 0) {
        pid_t r;
        do { r = waitpid(kids[i], &status, 0); } while (r < 0 && errno == EINTR);
        if (r != kids[i]) ok = 0;
    }
    if (!ok) { fputs("owned child proof failed\n", stderr); return 1; }
    puts("stop: retained, killed, reaped");
    puts("death: retained, signalled, reaped");
    puts("sentinel: unaffected");
    return 0;
}
