#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    char path[1024];
    FILE *f;
    if (argc != 2 || !getenv("OWNER_TRACE")) return 2;
    if (snprintf(path, sizeof(path), "%s/%s", getenv("OWNER_TRACE"),
                 strcmp(argv[1], "pipeline") ? "supervisor" : "pipeline") >= (int)sizeof(path)) return 2;
    f = fopen(path, "w");
    if (!f) return 2;
    fprintf(f, "%ld\n", (long)getpid());
    if (fclose(f)) return 2;
    if (!strcmp(argv[1], "ready") && write(3, "R", 1) != 1) return 2;
    for (;;) pause();
}
