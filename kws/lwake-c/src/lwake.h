/* lwake.h — pure-C port of local-wake speech-embedding (MudpuppyLite).
 * Source model: weights/speech-embedding.onnx (github.com/st-matskevich/local-wake).
 *
 * Input : mono 16 kHz PCM, float32 in [-1, 1]
 * Output: speech embeddings (T, 96), float32, row-major.
 */
#ifndef LWAKE_H
#define LWAKE_H

#define LWAKE_DIM 96

/* Max samples processed in one call (2 s at 16 kHz by default; host
 * verification may -D LWAKE_MAX_S=144000). */
#ifndef LWAKE_MAX_S
#define LWAKE_MAX_S 32000
#endif

/* Number of output embedding frames for an input of S samples (>= 0). */
int lwake_max_frames(int S);

/* Run the full pipeline on S samples. emb_out must hold at least
 * lwake_max_frames(S) * LWAKE_DIM floats. Returns T (>= 0) or -1 on error. */
int lwake_process(const float *pcm, int S, float *emb_out);

#ifdef LWAKE_DUMP
#include <stdio.h>
/* Debug: write every stage buffer to f (test harness only). */
void lwake_dump_set(FILE *f);
#endif

#endif /* LWAKE_H */
