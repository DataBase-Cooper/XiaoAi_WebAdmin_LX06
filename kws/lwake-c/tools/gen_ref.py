#!/usr/bin/env python3
"""Generate reference embeddings (float32 .bin) with ONNX Runtime.

  ref/wuw_full.emb.bin  + ref/wuw_full.t   (full 9 s wuw_test.wav)
  ref/wuw_2s.emb.bin    + ref/wuw_2s.t     (first 2 s — the device buffer size)
"""
import os
import wave
import numpy as np
import onnxruntime as ort

WAV = "/mnt/c/Users/developer/lx04-reverse/kws/wuw_test.wav"
REF = "ref"


def main():
    os.makedirs(REF, exist_ok=True)
    w = wave.open(WAV)
    assert w.getnchannels() == 1 and w.getsampwidth() == 2 and w.getframerate() == 16000
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

    so = ort.SessionOptions()
    sess = ort.InferenceSession("weights/speech-embedding.onnx", so,
                                providers=["CPUExecutionProvider"])
    (name,) = [i.name for i in sess.get_inputs()]
    out_names = [o.name for o in sess.get_outputs()]

    for tag, xs in (("full", x), ("2s", x[:32000])):
        res = sess.run(None, {name: xs.reshape(1, -1).astype(np.float32)})
        emb = np.array(res[0], dtype=np.float32)
        if emb.ndim == 4:  # (1, T, 1, 96)
            emb = emb[0, :, 0, :]
        assert emb.ndim == 2 and emb.shape[1] == 96, emb.shape
        emb.tofile(os.path.join(REF, f"wuw_{tag}.emb.bin"))
        with open(os.path.join(REF, f"wuw_{tag}.t"), "w") as f:
            f.write(f"{emb.shape[0]}\n")
        print(tag, emb.shape)


if __name__ == "__main__":
    main()
