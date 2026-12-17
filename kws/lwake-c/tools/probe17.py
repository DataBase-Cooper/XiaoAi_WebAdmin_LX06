#!/usr/bin/env python3
"""Settle the 1x3 conv padding question numerically.
Get [15] LeakyRelu__6 output + [17] conv output from ORT, recompute conv
in numpy both ways (valid vs padded), compare."""
import numpy as np
import onnx
from onnx import helper, TensorProto
import onnxruntime as ort
import wave

m = onnx.load("/root/lwake-c/weights/speech-embedding.onnx")
init = {i.name: onnx.numpy_helper.to_array(i) for i in m.graph.initializer}
for nm in ["LeakyRelu__6:0", "embeddings_apply_default/MudpuppyLite/BatchNorm_1/FusedBatchNormV3:0"]:
    if not any(o.name == nm for o in m.graph.output):
        m.graph.output.append(helper.make_tensor_value_info(nm, TensorProto.FLOAT, None))
# expose node16 (Max) output under a fresh name via Identity
m.graph.node.append(helper.make_node("Identity", ["embeddings_apply_default/MudpuppyLite/Maximum_1:0"], ["probe_x17"]))
m.graph.output.append(helper.make_tensor_value_info("probe_x17", TensorProto.FLOAT, None))
onnx.save(m, "/tmp/probe17.onnx")

so = ort.SessionOptions(); so.intra_op_num_threads = 1
sess = ort.InferenceSession("/tmp/probe17.onnx", so, providers=["CPUExecutionProvider"])
w = wave.open("/mnt/c/Users/developer/lx04-reverse/kws/wuw_test.wav")
y = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
outs = sess.run(None, {"samples:0": y[None, :32000]})
d = dict(zip([o.name for o in sess.get_outputs()], outs))
x = d["probe_x17"]
out = d["embeddings_apply_default/MudpuppyLite/BatchNorm_1/FusedBatchNormV3:0"]  # conv [17] output (fused bn)
print("x", x.shape, "conv out", out.shape)

w17 = init["embeddings_apply_default/MudpuppyLite/Conv/Conv2D_weights_fused_bn"]
b17 = init["embeddings_apply_default/MudpuppyLite/Conv/Conv2D_bias_fused_bn"]
print("w17", w17.shape, "b17", b17.shape)  # (Co, Ci, 1, 3)

xx = x[0]  # (Ci, H, W)
Ci, H, W = xx.shape
Co = w17.shape[0]
# valid: out[f] = sum_k w[k] x[f+k], f=0..W-3
r = np.tensordot(xx, w17[:, :, 0, :], axes=([0], [1])).transpose(2, 3, 0, 1)  # (Co, K, H, W)
valid = np.zeros((w17.shape[0], H, W - 2), np.float32)
for k in range(3):
    valid[:, :, : W - 2 - k] += r[:, k, :, k : k + (W - 2 - k)]
valid += b17[:, None, None]
# padded1: out[f] = w0*x[f-1] + w1*x[f] + w2*x[f+1], f=0..W-1 (edge = zero)
t1 = np.tensordot(xx[:, :, 1:], w17[:, :, 0, 2], axes=([0], [1])).transpose(2, 0, 1)  # w2*x[f+1] (Co,H,W-1)
t2 = np.tensordot(xx, w17[:, :, 0, 1], axes=([0], [1])).transpose(2, 0, 1)            # w1*x[f]   (Co,H,W)
t3 = np.tensordot(xx[:, :, 0:-1], w17[:, :, 0, 0], axes=([0], [1])).transpose(2, 0, 1)  # w0*x[f-1] (Co,H,W-1)
t1 = np.pad(t1, ((0, 0), (0, 0), (0, 1)))
t3 = np.pad(t3, ((0, 0), (0, 0), (1, 0)))
pad = t1 + t2 + t3 + b17[:, None, None]
print("valid shape", valid.shape, "padded shape", pad.shape)
print("max|out-valid| =", np.abs(out[0] - valid).max() if out[0].shape == valid.shape else f"shape mismatch {out[0].shape} vs {valid.shape}")
print("max|out-padded| =", np.abs(out[0] - pad).max() if out[0].shape == pad.shape else f"shape mismatch {out[0].shape} vs {pad.shape}")
