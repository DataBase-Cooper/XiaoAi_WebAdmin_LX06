/* lwake_cnn.c — MudpuppyLite CNN body, exact port of speech-embedding.onnx.
 *
 * Verified per-node shapes (S=144000, N=898; ORT probe, all 77 nodes):
 *   mel (N,32)
 *   L0  conv3x3 (1->24)   H-2, W pad +-1      (24, N-2, 32)   relu, BN, act02
 *   L1  conv1x3 (24->24)  W pad +-1           (24, N-2, 32)   act02
 *   L2  conv3x1 (24->24)  H-2                 (24, N-4, 32)   act02
 *   P1  maxpool 2x2                         (24, (N-4)/2, 16)
 *   L3  conv1x3 (24->48)  W +-1              (48, h, 16)      act02
 *   L4  conv3x1 (48->48)  H-2                (48, h-2, 16)    act02
 *   L5  conv1x3 (48->48)  W +-1              (48, h-2, 16)    act02
 *   L6  conv3x1 (48->48)  H-2                (48, h-4, 16)    act02
 *   P2  maxpool 1x2                         (48, h-4, 8)
 *   L7  conv1x3 (48->72)  W +-1              (72, h-4, 8)     act02
 *   L8  conv3x1 (72->72)  H-2                (72, h-6, 8)     act02
 *   L9  conv1x3 (72->72)  W +-1              (72, h-6, 8)     act02
 *   L10 conv3x1 (72->72)  H-2                (72, h-8, 8)     act02
 *   P3  maxpool 2x2                         (72, (h-8)/2, 4)
 *   L11 conv1x3 (72->96)  W +-1              (96, h', 4)      act02
 *   L12 conv3x1 (96->96)  H-2                (96, h'-2, 4)    act02
 *   L13 conv1x3 (96->96)  W +-1              (96, h'-2, 4)    act02
 *   L14 conv3x1 (96->96)  H-2                (96, h'-4, 4)    act02
 *   P4  maxpool 1x2                         (96, h'-4, 2)
 *   L15 conv1x3 (96->96)  W +-1              (96, h'-4, 2)    act02
 *   L16 conv3x1 (96->96)  H-2                (96, h'-6, 2)    act02
 *   L17 conv1x3 (96->96)  W +-1              (96, h'-6, 2)    act02
 *   L18 conv3x1 (96->96)  H-2                (96, h'-8, 2)    act02
 *   P5  maxpool 2x2                         (96, (h'-8)/2, 1)
 *   L19 conv3x1 (96->96)  H-2                (96, T, 1)
 *   transpose (C,H) -> emb (T, 96)
 *
 * act02(x) = max(leaky0.2(x), -0.4):  x>0 ? x : fmaxf(0.2x, -0.4)
 * L0 BN: y = scale*(x-mean)/sqrt(var+1e-5) + beta  (ONNX order: scale,beta,mean,var)
 *
 * T = floor( floor( floor( floor((N-4)/2 - 4)/2 - 8 ... ) — see lwake_max_frames.
 */
#include <math.h>
#include <string.h>
#include "lwake.h"

extern const float HANN[400];
extern const float MEL_MAT[257 * 32];
extern const signed char LWQ0[24*9]; extern const float LWS0[24];
extern const float BN_SCALE[24], BN_BETA[24], BN_MEAN[24], BN_VAR[24];
extern const signed char LWQ1[24*24*3]; extern const float LWS1[24]; extern const float LB1[24];
extern const signed char LWQ2[24*24*3]; extern const float LWS2[24]; extern const float LB2[24];
extern const signed char LWQ3[48*24*3]; extern const float LWS3[48]; extern const float LB3[48];
extern const signed char LWQ4[48*48*3]; extern const float LWS4[48]; extern const float LB4[48];
extern const signed char LWQ5[48*48*3]; extern const float LWS5[48]; extern const float LB5[48];
extern const signed char LWQ6[48*48*3]; extern const float LWS6[48]; extern const float LB6[48];
extern const signed char LWQ7[72*48*3]; extern const float LWS7[72]; extern const float LB7[72];
extern const signed char LWQ8[72*72*3]; extern const float LWS8[72]; extern const float LB8[72];
extern const signed char LWQ9[72*72*3]; extern const float LWS9[72]; extern const float LB9[72];
extern const signed char LWQ10[72*72*3]; extern const float LWS10[72]; extern const float LB10[72];
extern const signed char LWQ11[96*72*3]; extern const float LWS11[96]; extern const float LB11[96];
extern const signed char LWQ12[96*96*3]; extern const float LWS12[96]; extern const float LB12[96];
extern const signed char LWQ13[96*96*3]; extern const float LWS13[96]; extern const float LB13[96];
extern const signed char LWQ14[96*96*3]; extern const float LWS14[96]; extern const float LB14[96];
extern const signed char LWQ15[96*96*3]; extern const float LWS15[96]; extern const float LB15[96];
extern const signed char LWQ16[96*96*3]; extern const float LWS16[96]; extern const float LB16[96];
extern const signed char LWQ17[96*96*3]; extern const float LWS17[96]; extern const float LB17[96];
extern const signed char LWQ18[96*96*3]; extern const float LWS18[96]; extern const float LB18[96];
extern const signed char LWQ19[96*96*3]; extern const float LWS19[96]; extern const float LB19[96];

int lwake_mel(const float *x, int S, float *mel);

static inline float act02(float x)
{
    float l = 0.2f * x;
    return x > 0.0f ? x : (l < -0.4f ? -0.4f : l);
}

/* ---- conv primitives (CHW, float32) ----------------------------------- */

/* 1x3 kernel, ONNX auto_pad=SAME_UPPER. Verified against ORT 1.30 (probe on
 * the real model + synthetic conv): for odd K=3 ORT uses the 1/1 centered
 * window (TF SAME semantics), zero at both edges — NOT 2/0 front-only:
 * out[c][h][w] = b[c] + sum_ci (W[0]*in[ci][h][w-1] + W[1]*in[ci][h][w]
 *                              + W[2]*in[ci][h][w+1]); W unchanged */
static void conv13(const float *in, int Ci, int H, int W, const void *wt, const float *wsc,
                   const float *bias, float *out, int Co)
{
    for (int c = 0; c < Co; c++) {
        float weights[96 * 3];
        for (int k = 0; k < Ci * 3; k++)
            weights[k] = wsc[c] * (float)((const signed char *)wt)[(size_t)c * Ci * 3 + k];
        for (int h = 0; h < H; h++) {
            float *o = out + ((size_t)c * H + h) * W;
            for (int w = 0; w < W; w++) {
                float s = bias[c];
                for (int ci = 0; ci < Ci; ci++) {
                    const float *p = in + ((size_t)ci * H + h) * W + w;
                    s += weights[ci * 3] * (w >= 1 ? p[-1] : 0.0f);
                    s += weights[ci * 3 + 1] * p[0];
                    s += weights[ci * 3 + 2] * (w + 1 < W ? p[1] : 0.0f);
                }
                o[w] = s;
            }
        }
    }
}

/* 3x1 kernel: out[c][h][w] = b[c] + sum_ci sum_k W[c][ci][k] * in[ci][h+k][w]
 * (H-2, W unchanged) */
static void conv31(const float *in, int Ci, int H, int W, const void *wt, const float *wsc,
                   const float *bias, float *out, int Co)
{
    const int Ho = H - 2;
    for (int c = 0; c < Co; c++) {
        float weights[96 * 3];
        for (int k = 0; k < Ci * 3; k++)
            weights[k] = wsc[c] * (float)((const signed char *)wt)[(size_t)c * Ci * 3 + k];
        for (int h = 0; h < Ho; h++) {
            float *o = out + ((size_t)c * Ho + h) * W;
            for (int w = 0; w < W; w++) {
                float s = bias[c];
                for (int ci = 0; ci < Ci; ci++) {
                    const float *p = in + ((size_t)ci * H + h) * W + w;
                    s += weights[ci * 3] * p[0];
                    s += weights[ci * 3 + 1] * p[W];
                    s += weights[ci * 3 + 2] * p[2 * W];
                }
                o[w] = s;
            }
        }
    }
}

/* 3x3 kernel, Ci=1 (L0): H valid, W pad +-1 (zero). */
static void conv33(const float *in, int H, int W, const void *wt, const float *wsc, float *out, int Co)
{
    const int Ho = H - 2;
    for (int c = 0; c < Co; c++) {
        for (int h = 1; h < H - 1; h++) {
            float *o = out + ((size_t)c * Ho + (h - 1)) * W;
            for (int w = 0; w < W; w++) {
                float s = 0.0f;
                for (int kh = 0; kh < 3; kh++) {
                    const float *row = in + (size_t)(h + kh - 1) * W;
                    for (int kw = 0; kw < 3; kw++) {
                        int ww = w + kw - 1;
                        s += wsc[c] * (float)((const signed char *)wt)[c * 9 + kh * 3 + kw] * (ww >= 0 && ww < W ? row[ww] : 0.0f);
                    }
                }
                o[w] = s;
            }
        }
    }
}

static void pool22(const float *in, int C, int H, int W, float *out)
{
    const int Ho = H / 2, Wo = W / 2;
    for (int c = 0; c < C; c++)
        for (int h = 0; h < Ho; h++)
            for (int w = 0; w < Wo; w++) {
                const float *p = in + ((size_t)c * H + 2 * h) * W + 2 * w;
                float m = p[0];
                if (p[1] > m) m = p[1];
                if (p[W] > m) m = p[W];
                if (p[W + 1] > m) m = p[W + 1];
                out[((size_t)c * Ho + h) * Wo + w] = m;
            }
}

static void pool12(const float *in, int C, int H, int W, float *out)
{
    const int Wo = W / 2;
    for (int c = 0; c < C; c++)
        for (int h = 0; h < H; h++)
            for (int w = 0; w < Wo; w++) {
                const float *p = in + ((size_t)c * H + h) * W + 2 * w;
                out[((size_t)c * H + h) * Wo + w] = p[0] > p[1] ? p[0] : p[1];
            }
}

/* ---- workspace ----------------------------------------------------------
 * Sized from LWAKE_MAX_S (default 32000 = 2 s on-device; host tests may
 * -D LWAKE_MAX_S=144000 to also verify the 9 s reference). */
#define NMAX     ((LWAKE_MAX_S - 400) / 160 + 1)
#define H0MAX    (NMAX - 2)
#define H2MAX    ((H0MAX - 2) / 2)
#define H4MAX    (H2MAX - 4)
#define H8MAX    (H4MAX - 4)
#define H12MAX   (H8MAX / 2)
#define H16MAX   (H12MAX - 4)
#define H20MAX   (H16MAX - 4)
#define H24MAX   (H20MAX / 2)
static float A[24 * H0MAX * 32];
static float B[24 * H0MAX * 32];
static float P1b[24 * (H2MAX + 1) * 16];
static float Cb[48 * (H2MAX + 1) * 16];
static float Db[48 * (H4MAX + 1) * 16];
static float P2b[48 * (H4MAX + 1) * 8];
static float Eb[72 * (H4MAX + 1) * 8];
static float Fb[72 * (H8MAX + 1) * 8];
static float P3b[72 * (H12MAX + 1) * 4];
static float Gb[96 * (H12MAX + 1) * 4];
static float Hb[96 * (H16MAX + 1) * 4];
static float P4b[96 * (H16MAX + 1) * 2];
static float T1[96 * (H16MAX + 1) * 2];
static float T2[96 * (H20MAX + 1) * 2];
static float P5b[96 * (H24MAX + 1)];

#ifdef LWAKE_DUMP
#include <stdio.h>
static void dw(const float *p, int d0, int d1, int d2);
#endif

int lwake_cnn(const float *mel, int N, float *emb)
{
    int h, hh;

#ifdef LWAKE_DUMP
    dw(mel, N, 32, 0); /* mel */
#endif
    /* L0: 3x3 (1->24), relu, BN, act02 -> A (24, N-2, 32) */
    h = N - 2;
    conv33(mel, N, 32, LWQ0, LWS0, A, 24);
    for (int c = 0; c < 24; c++) {
        const float sc = BN_SCALE[c], bt = BN_BETA[c], mn = BN_MEAN[c];
        const float inv = 1.0f / sqrtf(BN_VAR[c] + 1e-5f);
        for (int i = 0; i < h * 32; i++) {
            float v = A[c * h * 32 + i];
            v = v > 0.0f ? v : 0.0f;
            v = act02(sc * (v - mn) * inv + bt);
            A[c * h * 32 + i] = v;
        }
    }
#ifdef LWAKE_DUMP
    dw(A, 24, h, 32); /* L0 act */
#endif
    conv13(A, 24, h, 32, LWQ1, LWS1, LB1, B, 24);
    for (int i = 0; i < 24 * h * 32; i++) B[i] = act02(B[i]);
#ifdef LWAKE_DUMP
    dw(B, 24, h, 32); /* L1 act */
#endif
    h -= 2; /* L2: 3x1 */
    conv31(B, 24, h + 2, 32, LWQ2, LWS2, LB2, A, 24);
    for (int i = 0; i < 24 * h * 32; i++) A[i] = act02(A[i]);
#ifdef LWAKE_DUMP
    dw(A, 24, h, 32); /* L2 act */
#endif

    /* P1: 2x2 -> (24, h/2, 16) */
    pool22(A, 24, h, 32, P1b);
    h = h / 2;
#ifdef LWAKE_DUMP
    dw(P1b, 24, h, 16); /* P1 */
#endif
    conv13(P1b, 24, h, 16, LWQ3, LWS3, LB3, Cb, 48);
    for (int i = 0; i < 48 * h * 16; i++) Cb[i] = act02(Cb[i]);
#ifdef LWAKE_DUMP
    dw(Cb, 48, h, 16); /* L3 act */
#endif
    hh = h - 2;
    conv31(Cb, 48, h, 16, LWQ4, LWS4, LB4, Db, 48);
    for (int i = 0; i < 48 * hh * 16; i++) Db[i] = act02(Db[i]);
#ifdef LWAKE_DUMP
    dw(Db, 48, hh, 16); /* L4 act */
#endif
    conv13(Db, 48, hh, 16, LWQ5, LWS5, LB5, Cb, 48);
    for (int i = 0; i < 48 * hh * 16; i++) Cb[i] = act02(Cb[i]);
#ifdef LWAKE_DUMP
    dw(Cb, 48, hh, 16); /* L5 act */
#endif
    hh -= 2;
    conv31(Cb, 48, hh + 2, 16, LWQ6, LWS6, LB6, Db, 48);
    for (int i = 0; i < 48 * hh * 16; i++) Db[i] = act02(Db[i]);
#ifdef LWAKE_DUMP
    dw(Db, 48, hh, 16); /* L6 act */
#endif

    /* P2: 1x2 -> (48, hh, 8) */
    pool12(Db, 48, hh, 16, P2b);
#ifdef LWAKE_DUMP
    dw(P2b, 48, hh, 8); /* P2 */
#endif

    conv13(P2b, 48, hh, 8, LWQ7, LWS7, LB7, Eb, 72);
    for (int i = 0; i < 72 * hh * 8; i++) Eb[i] = act02(Eb[i]);
#ifdef LWAKE_DUMP
    dw(Eb, 72, hh, 8); /* L7 act */
#endif
    hh -= 2;
    conv31(Eb, 72, hh + 2, 8, LWQ8, LWS8, LB8, Fb, 72);
    for (int i = 0; i < 72 * hh * 8; i++) Fb[i] = act02(Fb[i]);
#ifdef LWAKE_DUMP
    dw(Fb, 72, hh, 8); /* L8 act */
#endif
    conv13(Fb, 72, hh, 8, LWQ9, LWS9, LB9, Eb, 72);
    for (int i = 0; i < 72 * hh * 8; i++) Eb[i] = act02(Eb[i]);
#ifdef LWAKE_DUMP
    dw(Eb, 72, hh, 8); /* L9 act */
#endif
    hh -= 2;
    conv31(Eb, 72, hh + 2, 8, LWQ10, LWS10, LB10, Fb, 72);
    for (int i = 0; i < 72 * hh * 8; i++) Fb[i] = act02(Fb[i]);
#ifdef LWAKE_DUMP
    dw(Fb, 72, hh, 8); /* L10 act */
#endif

    /* P3: 2x2 -> (72, hh/2, 4) */
    pool22(Fb, 72, hh, 8, P3b);
    hh = hh / 2;
#ifdef LWAKE_DUMP
    dw(P3b, 72, hh, 4); /* P3 */
#endif

    conv13(P3b, 72, hh, 4, LWQ11, LWS11, LB11, Gb, 96);
    for (int i = 0; i < 96 * hh * 4; i++) Gb[i] = act02(Gb[i]);
#ifdef LWAKE_DUMP
    dw(Gb, 96, hh, 4); /* L11 act */
#endif
    hh -= 2;
    conv31(Gb, 96, hh + 2, 4, LWQ12, LWS12, LB12, Hb, 96);
    for (int i = 0; i < 96 * hh * 4; i++) Hb[i] = act02(Hb[i]);
#ifdef LWAKE_DUMP
    dw(Hb, 96, hh, 4); /* L12 act */
#endif
    conv13(Hb, 96, hh, 4, LWQ13, LWS13, LB13, Gb, 96);
    for (int i = 0; i < 96 * hh * 4; i++) Gb[i] = act02(Gb[i]);
#ifdef LWAKE_DUMP
    dw(Gb, 96, hh, 4); /* L13 act */
#endif
    hh -= 2;
    conv31(Gb, 96, hh + 2, 4, LWQ14, LWS14, LB14, Hb, 96);
    for (int i = 0; i < 96 * hh * 4; i++) Hb[i] = act02(Hb[i]);
#ifdef LWAKE_DUMP
    dw(Hb, 96, hh, 4); /* L14 act */
#endif

    /* P4: 1x2 -> (96, hh, 2) */
    pool12(Hb, 96, hh, 4, P4b);
#ifdef LWAKE_DUMP
    dw(P4b, 96, hh, 2); /* P4 */
#endif

    conv13(P4b, 96, hh, 2, LWQ15, LWS15, LB15, T1, 96);
    for (int i = 0; i < 96 * hh * 2; i++) T1[i] = act02(T1[i]);
#ifdef LWAKE_DUMP
    dw(T1, 96, hh, 2); /* L15 act */
#endif
    hh -= 2;
    conv31(T1, 96, hh + 2, 2, LWQ16, LWS16, LB16, T2, 96);
    for (int i = 0; i < 96 * hh * 2; i++) T2[i] = act02(T2[i]);
#ifdef LWAKE_DUMP
    dw(T2, 96, hh, 2); /* L16 act */
#endif
    conv13(T2, 96, hh, 2, LWQ17, LWS17, LB17, T1, 96);
    for (int i = 0; i < 96 * hh * 2; i++) T1[i] = act02(T1[i]);
#ifdef LWAKE_DUMP
    dw(T1, 96, hh, 2); /* L17 act */
#endif
    hh -= 2;
    conv31(T1, 96, hh + 2, 2, LWQ18, LWS18, LB18, T2, 96);
    for (int i = 0; i < 96 * hh * 2; i++) T2[i] = act02(T2[i]);
#ifdef LWAKE_DUMP
    dw(T2, 96, hh, 2); /* L18 act */
#endif

    /* P5: 2x2 -> (96, hh/2, 1) */
    pool22(T2, 96, hh, 2, P5b);
    hh = hh / 2;
#ifdef LWAKE_DUMP
    dw(P5b, 96, hh, 1); /* P5 */
#endif

    /* L19: 3x1 -> (96, T, 1) */
    int T = hh - 2;
    if (T < 0)
        return -1;
    conv31(P5b, 96, hh, 1, LWQ19, LWS19, LB19, A, 96);
#ifdef LWAKE_DUMP
    dw(A, 96, T, 1); /* L19 raw */
#endif

    /* transpose (96, T, 1) -> emb (T, 96); A holds 96*T floats */
    for (int t = 0; t < T; t++)
        for (int c = 0; c < 96; c++)
            emb[t * LWAKE_DIM + c] = A[c * T + t];
#ifdef LWAKE_DUMP
    dw(emb, T, LWAKE_DIM, 0); /* emb */
#endif

    return T;
}

#ifdef LWAKE_DUMP
#include <stdio.h>
static FILE *g_dump;
void lwake_dump_set(FILE *f) { g_dump = f; }
static void dw(const float *p, int d0, int d1, int d2)
{
    if (!g_dump)
        return;
    int nd = d2 ? 3 : 2;
    int dims[3] = {d0, d1, d2};
    fwrite(&nd, 4, 1, g_dump);
    for (int i = 0; i < nd; i++)
        fwrite(&dims[i], 4, 1, g_dump);
    fwrite(p, 4, (size_t)d0 * (size_t)d1 * (d2 ? (size_t)d2 : 1), g_dump);
}
#endif
