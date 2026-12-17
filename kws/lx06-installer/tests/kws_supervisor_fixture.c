#define _POSIX_C_SOURCE 200809L
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    char c;
    if (argc != 2) return 2;
    if (!strcmp(argv[1], "reader")) {
        if (write(1, "x", 1) != 1) return 3;
        for (;;) pause();
    }
    if (!strcmp(argv[1], "detector") || !strcmp(argv[1], "flush")) {
        if (read(0, &c, 1) != 1 || c != 'x') return 4;
        if (write(1, "WAKE synthetic 0.5\n", 19) != 19) return 5;
        if (!strcmp(argv[1], "flush")) {
            if (read(0, &c, 1) != 0) return 6;
            puts("FORENSIC_COMMITTED");
            return 0;
        }
        for (;;) pause();
    }
    return 2;
}
