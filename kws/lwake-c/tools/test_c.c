/* test_c.c — validate the C engine against ONNX Runtime references.
 *
 *   test_c <wav> <ref.emb.bin> <ref.t> [S_limit]
 *
 * Runs lwake_process on the first S_limit samples (default: whole file),
 * compares with the reference (T x 96 float32), prints max abs diff.
 */
#define _POSIX_C_SOURCE 199309L
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "lwake.h"

static int read_wav16k(const char *path, float **out, int *out_len)
{
    FILE *f = fopen(path, "rb");
    if (!f)
        return -1;
    unsigned char h[44];
    if (fread(h, 1, 44, f) != 44 || memcmp(h, "RIFF", 4) || memcmp(h + 8, "WAVE", 4)) {
        fclose(f);
        return -1;
    }
    unsigned short fmt = *(unsigned short *)(h + 20);
    unsigned short ch = *(unsigned short *)(h + 22);
    unsigned int sr = *(unsigned int *)(h + 24);
    if (fmt != 1 || ch != 1 || sr != 16000) {
        fprintf(stderr, "need 16 kHz mono PCM16 (fmt=%u ch=%u sr=%u)\n", fmt, ch, sr);
        fclose(f);
        return -1;
    }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f) - 44;
    fseek(f, 44, SEEK_SET);
    float *x = malloc(sz / 2 * sizeof(float));
    short *s = malloc(sz);
    if (fread(s, 1, sz, f) != (size_t)sz) {
        fclose(f);
        free(x);
        free(s);
        return -1;
    }
    fclose(f);
    int n = sz / 2;
    for (int i = 0; i < n; i++)
        x[i] = s[i] / 32768.0f;
    free(s);
    *out = x;
    *out_len = n;
    return 0;
}

int main(int argc, char **argv)
{
    if (argc < 4) {
        fprintf(stderr, "usage: %s <wav> <ref.emb.bin> <ref.t> [S_limit]\n", argv[0]);
        return 2;
    }
    /* argv: 1=wav 2=bin 3=t 4=S_limit */
    int limit = (argc > 4) ? atoi(argv[4]) : 0;

    float *x = NULL;
    int S = 0;
    if (read_wav16k(argv[1], &x, &S))
        return 2;
    if (limit > 0 && limit < S)
        S = limit;

    int T_ref = 0;
    FILE *tf = fopen(argv[3], "r");
    if (!tf || fscanf(tf, "%d", &T_ref) != 1) {
        fprintf(stderr, "cannot read %s\n", argv[3]);
        return 2;
    }
    fclose(tf);

    float *ref = malloc((size_t)T_ref * LWAKE_DIM * sizeof(float));
    FILE *bf = fopen(argv[2], "rb");
    if (!bf || fread(ref, sizeof(float), (size_t)T_ref * LWAKE_DIM, bf) !=
            (size_t)T_ref * LWAKE_DIM) {
        fprintf(stderr, "cannot read %s\n", argv[2]);
        return 2;
    }
    fclose(bf);

    int T_pred_max = lwake_max_frames(S);
    float *emb = malloc((size_t)(T_pred_max < 4 ? 4 : T_pred_max) * LWAKE_DIM * sizeof(float));

    struct timespec t0, t1;
#ifdef LWAKE_DUMP
    const char *dp = getenv("LWAKE_DUMP");
    if (dp) {
        FILE *df = fopen(dp, "wb");
        if (!df) {
            fprintf(stderr, "cannot open dump %s\n", dp);
            return 2;
        }
        lwake_dump_set(df);
    }
#endif
    clock_gettime(CLOCK_MONOTONIC, &t0);
    int T = lwake_process(x, S, emb);
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double ms = (t1.tv_sec - t0.tv_sec) * 1e3 + (t1.tv_nsec - t0.tv_nsec) / 1e6;

    if (T < 0 || T != T_ref) {
        fprintf(stderr, "FAIL: T=%d (expected %d)\n", T, T_ref);
        return 1;
    }

    float maxd = 0.0f;
    int worst = -1;
    for (int i = 0; i < T * LWAKE_DIM; i++) {
        float d = fabsf(emb[i] - ref[i]);
        if (d > maxd) {
            maxd = d;
            worst = i;
        }
    }
    printf("S=%d T=%d  max_diff=%.3e  (worst @ t=%d c=%d: c=%.6f ref=%.6f)  %.1f ms\n",
           S, T, maxd, worst / LWAKE_DIM, worst % LWAKE_DIM,
           emb[worst], ref[worst], ms);

    int ok = maxd < 5e-3f;
    printf(ok ? "PASS\n" : "FAIL (max_diff >= 5e-3)\n");
    return ok ? 0 : 1;
}
