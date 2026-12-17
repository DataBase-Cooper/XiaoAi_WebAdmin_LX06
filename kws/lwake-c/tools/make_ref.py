#!/usr/bin/env python3
"""Reference harness: run full MudpuppyLite ONNX via onnxruntime,
save final embeddings AND the intermediate mel image (ground truth for C port).

Usage: python3 make_ref.py <outdir> wav1.wav [wav2.wav ...]
"""
import sys, os
import numpy as np
import wave
import onnxruntime as ort

MODEL = "/root/lwake-c/weights/speech-embedding.onnx"

def load16k(path):
    w = wave.open(path)
    assert w.getframerate() == 16000 and w.getnchannels() == 1, path
    n = w.getnframes()
    raw = w.readframes(n)
    y = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return y

so = ort.SessionOptions()
so.intra_op_num_threads = 1
sess = ort.InferenceSession(MODEL, so, providers=["CPUExecutionProvider"])

out_names = sess.get_outputs()
print("model outputs:", [(o.name, o.shape) for o in out_names])

# Request intermediate mel image
try:
    outs = sess.run(["default", "Squeeze:0"], {"samples:0": np.zeros((1, 16000), np.float32)})
    print("intermediate Squeeze:0 shape:", outs[1].shape)
    HAVE_MEL = True
except Exception as e:
    print("no intermediate access:", e)
    HAVE_MEL = False

for wav in sys.argv[2:]:
    y = load16k(wav)
    if HAVE_MEL:
        emb, mel = sess.run(["default", "Squeeze:0"], {"samples:0": y[None, :]})
        base = os.path.join(sys.argv[1], os.path.basename(wav)[:-4])
        emb[0, :, 0, :].T.tofile(base + ".emb.bin")
        np.save(base + ".mel.npy", mel)
        print(f"{wav}: emb={emb[0,:,0,:].shape} mel={mel.shape} saved -> {base}.emb.bin/.mel.npy")
    else:
        emb = sess.run(["default"], {"samples:0": y[None, :]})[0]
        base = os.path.join(sys.argv[1], os.path.basename(wav)[:-4])
        emb[0, :, 0, :].T.tofile(base + ".emb.bin")
        print(f"{wav}: emb={emb[0,:,0,:].shape} saved")
