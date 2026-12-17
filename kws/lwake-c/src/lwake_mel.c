/* lwake_mel.c — log-mel front end, bit-compatible with speech-embedding.onnx.
 *
 * Verified recipe (tools/verify_mel.py, max diff 2.1e-6 vs ORT):
 *   N  = (S - 400) / 160 + 1
 *   frame f = x[160f .. 160f+400) * hann400 (periodic)
 *   pad to 512, real FFT 512 -> 257 bins (DC..Nyquist)
 *   mag = sqrt(re^2 + im^2)
 *   mel = mag @ MEL_MAT (257 x 32)
 *   out = log(mel + 0.001)
 */
#include <math.h>
#include <string.h>
#include "lwake.h"

extern const float HANN[400];
extern const float MEL_MAT[257 * 32];

#define FFT_N 512
#define FFT_BINS 257
#define FRAME_LEN 400
#define FRAME_STEP 160

/* In-place iterative radix-2 complex FFT, n = 512 (power of two). */
static void fft512(float *re, float *im)
{
    const int n = FFT_N;
    for (int i = 1, j = 0; i < n; i++) {
        int bit = n >> 1;
        for (; j & bit; bit >>= 1)
            j ^= bit;
        j ^= bit;
        if (i < j) {
            float tr = re[i]; re[i] = re[j]; re[j] = tr;
            float ti = im[i]; im[i] = im[j]; im[j] = ti;
        }
    }
    for (int len = 2; len <= n; len <<= 1) {
        const float ang = -6.283185307179586f / (float)len;
        const float wr = cosf(ang), wi = sinf(ang);
        for (int i = 0; i < n; i += len) {
            float cr = 1.0f, ci = 0.0f;
            for (int j = 0; j < len / 2; j++) {
                const int a = i + j, b = i + j + len / 2;
                const float tr = re[b] * cr - im[b] * ci;
                const float ti = re[b] * ci + im[b] * cr;
                re[b] = re[a] - tr;
                im[b] = im[a] - ti;
                re[a] += tr;
                im[a] += ti;
                const float ncr = cr * wr - ci * wi;
                ci = cr * wi + ci * wr;
                cr = ncr;
            }
        }
    }
}

/* Fill mel (N x 32) from x (S samples). Returns N. */
int lwake_mel(const float *x, int S, float *mel)
{
    const int N = (S - FRAME_LEN) / FRAME_STEP + 1;
    static float re[FFT_N], im[FFT_N];
    const float *mel_m = MEL_MAT;

    for (int f = 0; f < N; f++) {
        const float *xs = x + f * FRAME_STEP;
        for (int i = 0; i < FRAME_LEN; i++)
            re[i] = xs[i] * HANN[i];
        for (int i = FRAME_LEN; i < FFT_N; i++)
            re[i] = 0.0f;
        memset(im, 0, sizeof(im));

        fft512(re, im);

        /* magnitude spectrum, bins 0..256 */
        float mag[FFT_BINS];
        for (int k = 0; k < FFT_BINS; k++)
            mag[k] = sqrtf(re[k] * re[k] + im[k] * im[k]);

        /* mel bands: mel[f*32+b] = logf( sum_k mag[k]*MEL[k*32+b] + 0.001f ) */
        for (int b = 0; b < 32; b++) {
            float s = 0.0f;
            const float *col = &mel_m[b];
            for (int k = 0; k < FFT_BINS; k++)
                s += mag[k] * col[k * 32];
            mel[f * 32 + b] = logf(s + 0.001f);
        }
    }
    return N;
}
