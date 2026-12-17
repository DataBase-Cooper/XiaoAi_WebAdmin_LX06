/* dump_emb.c — run lwake_process and dump embeddings (T,96) float32 + .t.
 * usage: dump_emb <wav> <out.emb.bin> <out.t> [S_limit]
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lwake.h"

#define MAXS 144000
static float pcm[MAXS];
static float emb[96 * 2048];

int main(int argc, char **argv)
{
    if (argc < 4) { fprintf(stderr, "usage: %s <wav> <out.bin> <out.t> [S]\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("wav"); return 1; }
    unsigned char h[44];
    if (fread(h, 1, 44, f) != 44) return 1;
    fseek(f, 44, SEEK_SET);
    int n = fread(pcm, 2, MAXS, f) / 2;   /* 读 short 数 */
    fclose(f);
    short tmp[MAXS];
    memcpy(tmp, pcm, n * 2);
    for (int i = 0; i < n; i++) pcm[i] = tmp[i] / 32768.0f;
    int S = (argc > 4) ? atoi(argv[4]) : n;
    if (S > n) S = n;
    int T = lwake_process(pcm, S, emb);
    if (T <= 0) { fprintf(stderr, "lwake_process=%d\n", T); return 1; }
    FILE *o = fopen(argv[2], "wb");
    /* lwake emb 布局: (T,96) 行主序 (与 gen_ref 一致) */
    fwrite(emb, 4, (size_t)T * 96, o);
    fclose(o);
    FILE *t = fopen(argv[3], "w");
    fprintf(t, "%d\n", T);
    fclose(t);
    printf("T=%d -> %s\n", T, argv[2]);
    return 0;
}
