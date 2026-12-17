import numpy as np, json, onnx
from onnx import numpy_helper

m = onnx.load("/root/lwake-c/weights/speech-embedding.onnx")
g = m.graph
inits = {i.name: numpy_helper.to_array(i) for i in g.initializer}

ref = np.load("/tmp/lwake_ref.npz")
order = json.load(open("/tmp/lwake_ref_order.json"))

mel = ref[order[0]][0]  # (898, 32)
# L0 ref = Maximum_1 (1, 24, 896, 32); L1 input = L0 act = same tensor
l0 = ref[order[1]][0]   # (24, 896, 32)

# L1 = conv node 17
w1 = inits[g.node[17].input[1]]   # (24, 24, 1, 3)
b1 = inits[g.node[17].input[2]]   # (24,)
ref1 = ref[order[2]][0]           # (24, 896, 32)

def act02(x):
    x = np.where(x > 0, x, 0.2 * x)
    return np.maximum(x, -0.4)

def conv13_centered(x, w, b):
    # x (C, H, W), w (Co, Ci, 1, 3): out = sum W[k] in[w-1+k-1]  (centered, zero edges)
    Co, Ci, _, K = w.shape
    pad = np.pad(x, ((0, 0), (0, 0), (1, 1)))
    out = np.zeros((Co, x.shape[1], x.shape[2]))
    for k in range(K):
        out[:] = np.transpose(np.einsum("chw,co->hwc", pad[:, :, k:k + x.shape[2]], w[:, :, 0, k]), (2, 0, 1))
    return out + b[:, None, None]

def conv13_upper(x, w, b):
    # pads_begin=2: out[w] = sum_k W[k] in[w+k-2]
    Co, Ci, _, K = w.shape
    pad = np.pad(x, ((0, 0), (0, 0), (2, 0)))
    out = np.zeros((Co, x.shape[1], x.shape[2]))
    for k in range(K):
        out[:] = np.transpose(np.einsum("chw,co->hwc", pad[:, :, k:k + x.shape[2]], w[:, :, 0, k]), (2, 0, 1))
    return out + b[:, None, None]

def conv13_lower(x, w, b):
    Co, Ci, _, K = w.shape
    pad = np.pad(x, ((0, 0), (0, 0), (0, 2)))
    out = np.zeros((Co, x.shape[1], x.shape[2]))
    for k in range(K):
        out[:] = np.transpose(np.einsum("chw,co->hwc", pad[:, :, k:k + x.shape[2]], w[:, :, 0, k]), (2, 0, 1))
    return out + b[:, None, None]

rc = act02(conv13_centered(l0, w1, b1))
ru = act02(conv13_upper(l0, w1, b1))
rl = act02(conv13_lower(l0, w1, b1))
for tag, a in (("centered", rc), ("upper(2,0)", ru), ("lower(0,2)", rl)):
    print(f"L1 {tag:12s} vs ORT: maxdiff = {np.abs(a - ref1).max():.6f}")

# L0 check too: node 12, pads [0,1,0,1]
w0 = inits[g.node[12].input[1]]  # (24,1,3,3)
mel4 = mel.reshape(1, 1, mel.shape[0], mel.shape[1])  # (1,1,H,W)
pad = np.pad(mel4, ((0, 0), (0, 0), (0, 0), (1, 1)))
out = np.zeros((24, mel.shape[0] - 2, mel.shape[1]))
for kh in range(3):
    for kw in range(3):
        out += w0[:, 0, kh, kw][None, :, None] * pad[0, 0, kh:kh + out.shape[1], kw:kw + out.shape[2]]
# relu -> BN -> act02
x = np.maximum(out, 0.0)
node14 = g.node[14]
sc = inits[node14.input[1]]; be = inits[node14.input[2]]
mn = inits[node14.input[3]]; vr = inits[node14.input[4]]
x = sc[None, :, None] * (x - mn[None, :, None]) / np.sqrt(vr[None, :, None] + 1e-5) + be[None, :, None]
x = act02(x)
print(f"L0 numpy vs ORT: maxdiff = {np.abs(x - ref[order[1]][0]).max():.6f}")
