/* Host-only regression fixture. Include the canonical implementation unchanged
 * so the tests exercise its real private identity functions and trust checks.
 * The loaded shared library is synthetic; no official SDK is executed. */
#define main nas_program_main
#include "../../runtime/model-adapter/experiments/native-audio-supervisor-experiment.c"
#undef main
#include <dlfcn.h>

static int replace_sdk(const char *path) {
    char next[PATH_MAX];
    int length = snprintf(next, sizeof(next), "%s.new", path);
    if (length <= 0 || (size_t)length >= sizeof(next)) return -1;
    int input = open(path, O_RDONLY | O_CLOEXEC);
    int output = open(next, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    int good = input >= 0 && output >= 0;
    unsigned char block[4096];
    while (good) {
        ssize_t used = read(input, block, sizeof(block));
        if (used < 0 && errno == EINTR) continue;
        if (used < 0) { good = 0; break; }
        if (!used) break;
        size_t offset = 0;
        while (offset < (size_t)used) {
            ssize_t sent = write(output, block + offset, (size_t)used - offset);
            if (sent < 0 && errno == EINTR) continue;
            if (sent <= 0) { good = 0; break; }
            offset += (size_t)sent;
        }
    }
    if (input >= 0) close(input);
    if (output >= 0 && close(output)) good = 0;
    if (!good || rename(next, path)) { unlink(next); return -1; }
    return 0;
}

static void reap_fixture_child(pid_t child) {
    if (child <= 1) return;
    (void)kill(child, SIGTERM);
    while (waitpid(child, NULL, 0) < 0 && errno == EINTR) {}
}

static int observe_case(const char *sdk_path, const char *scenario) {
    void *library = dlopen(sdk_path, RTLD_NOW | RTLD_LOCAL);
    if (!library) return 3;
    if (!strcmp(scenario, "hold")) {
        puts("hold-ready");
        fflush(stdout);
        for (;;) pause();
    }

    char executable[PATH_MAX];
    ssize_t length = readlink("/proc/self/exe", executable, sizeof(executable) - 1);
    if (length <= 0 || (size_t)length >= sizeof(executable) - 1) return 4;
    executable[length] = 0;
    struct supervisor supervisor = {0};
    supervisor.options.proc_root = "/proc";
    supervisor.mico.path = executable;
    supervisor.sdk.path = sdk_path;
    int mico = component_open(&supervisor.mico, NULL);
    int sdk = component_open(&supervisor.sdk, NULL);
    if (mico < 0 || sdk < 0) {
        if (mico >= 0) close(mico);
        if (sdk >= 0) close(sdk);
        return 5;
    }
    close(mico);
    close(sdk);
    memcpy(supervisor.expected_mico, supervisor.mico.sha, 32);
    memcpy(supervisor.expected_sdk, supervisor.sdk.sha, 32);

    struct nac_epoch epoch = {0};
    int before = observe(&supervisor, &epoch, 1);
    supervisor.have_epoch = 1;
    supervisor.circuit.epoch = epoch;
    unsigned parent = epoch.pid;
    pid_t child = 0;
    struct process process = {0};
    if (!strcmp(scenario, "stale-birth")) {
        /* Synthetic stale pin against real /proc; no kernel birth tick changes. */
        ++supervisor.observed_epoch.birth_ticks;
        ++supervisor.circuit.epoch.birth_ticks;
    } else if (!strcmp(scenario, "sdk-replaced")) {
        /* Identical bytes at a new inode must invalidate the existing mapping. */
        if (replace_sdk(sdk_path)) return 6;
    } else if (!strcmp(scenario, "external")) {
        printf("{\"ready\":%d,\"pid\":%u}\n", before, parent);
        fflush(stdout);
        char command;
        if (read(STDIN_FILENO, &command, 1) != 1) return 7;
    } else if (!strcmp(scenario, "transient") || !strcmp(scenario, "persistent")) {
        int delay = !strcmp(scenario, "transient") ? 20 : 250;
        pid_t owner = getpid();
        child = fork();
        if (child < 0) return 8;
        if (!child) {
            /* Error/timeout cleanup must not leave a fixture child behind. */
            if (prctl(PR_SET_PDEATHSIG, SIGTERM) || getppid() != owner) _exit(9);
            (void)poll(NULL, 0, delay);
            execl("/bin/sleep", "sleep", "1", (char *)NULL);
            _exit(10);
        }
        if (process_read("/proc", (unsigned)child, &process)) {
            reap_fixture_child(child);
            return 11;
        }
    } else {
        return 2;
    }

    uint64_t began = millis();
    int result = observe(&supervisor, &epoch, 1);
    uint64_t elapsed = millis() - began;
    reap_fixture_child(child);
    printf("{\"before\":%d,\"result\":%d,\"elapsed_ms\":%llu,"
           "\"parent_pid\":%u,\"child_pid\":%u,\"child_parent\":%u,"
           "\"returned_pid\":%u}\n", before, result,
           (unsigned long long)elapsed, parent, (unsigned)child,
           process.parent, epoch.pid);
    dlclose(library);
    return 0;
}

int main(int argc, char **argv) {
    if (argc == 5 && !strcmp(argv[1], "maps")) {
        struct component sdk = {0};
        sdk.path = argv[4];
        if (NAS_LSTAT(sdk.path, &sdk.stat)) return 2;
        printf("%d\n", sdk_mapped(argv[2], (unsigned)strtoul(argv[3], NULL, 10), &sdk));
        return 0;
    }
    if (argc == 4 && !strcmp(argv[1], "observe")) return observe_case(argv[2], argv[3]);
    return 2;
}
