/* lwake.c — public API for the local-wake embedding engine (C port). */
#include <string.h>
#include "lwake.h"

int lwake_mel(const float *x, int S, float *mel);
int lwake_cnn(const float *mel, int N, float *emb);

int lwake_max_frames(int S)
{
    if (S < 400)
        return 0;
    int h = (S - 400) / 160 + 1; /* N */
    h -= 2;                    /* L0 */
    h -= 2;                    /* L2 */
    h = h / 2;              /* P1 */
    h -= 4;                       /* L4, L6 */
    h -= 4;                       /* L8, L10 */
    h = h / 2;                    /* P3 */
    h -= 4;                       /* L12, L14 */
    h -= 4;                       /* L16, L18 */
    h = h / 2;                    /* P5 */
    h -= 2;                       /* L19 */
    return h > 0 ? h : 0;
}

int lwake_process(const float *pcm, int S, float *emb_out)
{
    if (!pcm || !emb_out || S < 400 || S > LWAKE_MAX_S)
        return -1;

    static float mel[((LWAKE_MAX_S - 400) / 160 + 1) * 32];
    int N = lwake_mel(pcm, S, mel);
    return lwake_cnn(mel, N, emb_out);
}
