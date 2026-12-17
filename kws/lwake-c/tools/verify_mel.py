#!/usr/bin/env python3
"""Validate the numpy mel recipe against ORT ground-truth mel.
Recipe (from ONNX loop body):
  N = floor((S-400)/160) + 1
  frame f = x[160f : 160f+400] * hann400  (periodic? verified below)
  pad tail to 512, rfft (512 -> 257 bins) via matmul matrix
  mag = sqrt(re^2+im^2)
  mel = mag @ mel_matrix(257,32)
  logmel = log(mel + 0.001)
"""
import numpy as np
import onnx, wave

m = onnx.load("/root/lwake-c/weights/speech-embedding.onnx")
body = [a.g for a in m.graph.node[7].attribute if a.name == "body"][0]
body_init = {i.name: onnx.numpy_helper.to_array(i) for i in body.initializer}
main_init = {i.name: onnx.numpy_helper.to_array(i) for i in m.graph.initializer}

hann = main_init["map/while/stft/hann_window/sub_2:0"]
mel_mat = main_init["map/while/linear_to_mel_weight_matrix:0"]
rfft = body_init["cst_rfft_512__100"]  # (2, 257, 512)
print("hann", hann.shape, "mel_mat", mel_mat.shape, "rfft", rfft.shape)

t = np.arange(400)
hp = 0.5 - 0.5 * np.cos(2 * np.pi * t / 400)
hs = 0.5 - 0.5 * np.cos(2 * np.pi * t / 399)
print("hann periodic max err:", np.abs(hann - hp).max())
print("hann symmetric max err:", np.abs(hann - hs).max())

w = wave.open("/mnt/c/Users/developer/lx04-reverse/kws/wuw_test.wav")
x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
S = len(x)
N = (S - 400) // 160 + 1
print("S", S, "N expected", N)

# frames (N, 400)
starts = np.arange(N) * 160
fr = x[starts[0]:starts[-1] + 400].reshape(N, 400) if False else np.stack([x[s:s + 400] for s in starts])
# window + pad + rfft via matrix
y = (fr * hann).astype(np.float32)
yp = np.concatenate([y, np.zeros((N, 112), np.float32)], axis=1)  # (N, 512)
re = (rfft[0] @ yp.T)  # (257, N)
im = (rfft[1] @ yp.T)
mag = np.sqrt(re ** 2 + im ** 2).T.astype(np.float32)  # (N, 257)
mel = mag @ mel_mat.astype(np.float32)
logmel = np.log(mel + 0.001).astype(np.float32)
print("logmel", logmel.shape)

ref = np.load("/root/lwake-c/ref/wuw_test.mel.npy")[0]  # (N, 32)
print("ref", ref.shape)
d = np.abs(logmel - ref)
print("max abs diff:", d.max(), " mean:", d.mean())
# correlation per column
c = np.corrcoef(logmel.T, ref.T)[0: 32, 32: 64]
print("min col corr:", c.min())
