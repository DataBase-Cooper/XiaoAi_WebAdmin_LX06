#!/usr/bin/env python3
"""Print true runtime shapes of all CNN intermediates by adding them as outputs."""
import sys
import numpy as np
import onnx
from onnx import helper, TensorProto
import onnxruntime as ort

m = onnx.load("/root/lwake-c/weights/speech-embedding.onnx")

names = []
for n in m.graph.node:
    if n.op_type in ("LeakyRelu", "MaxPool", "Relu", "BatchNormalization", "Conv", "Transpose") and n.output[0]:
        names.append(n.output[0])

existing = {o.name for o in m.graph.output}
for nm in names:
    if nm not in existing:
        m.graph.output.append(helper.make_tensor_value_info(nm, TensorProto.FLOAT, None))

m2 = onnx.save_model = m
onnx.save(m, "/tmp/allout.onnx")

so = ort.SessionOptions()
so.intra_op_num_threads = 1
sess = ort.InferenceSession("/tmp/allout.onnx", so, providers=["CPUExecutionProvider"])

# 1.0s of silence-ish (use a wav for realism)
import wave
w = wave.open("/mnt/c/Users/developer/lx04-reverse/kws/wuw_test.wav")
y = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
y = y[:32000]  # 2 seconds
outs = sess.run(None, {"samples:0": y[None, :]})
d = dict(zip([o.name for o in sess.get_outputs()], outs))
for nm in names:
    if nm in d and isinstance(d[nm], np.ndarray):
        print(f"{nm:60s} {d[nm].shape}")
