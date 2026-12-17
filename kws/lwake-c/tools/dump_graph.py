#!/usr/bin/env python3
"""Dump MudpuppyLite ONNX graph: node order, attrs, tensor shapes, weight files.
Run: python3 dump_graph.py <model.onnx> <outdir>
"""
import sys, os, json
import numpy as np
import onnx
from onnx import shape_inference

model = onnx.load(sys.argv[1])
out = sys.argv[2]
os.makedirs(out, exist_ok=True)

# Run shape inference to get intermediate shapes
try:
    m2 = shape_inference.infer_shapes(model)
    vi = {}
    for v in list(m2.graph.value_info) + list(m2.graph.input) + list(m2.graph.output):
        dims = []
        for d in v.type.tensor_type.shape.dim:
            dims.append(d.dim_value if d.dim_value else (d.dim_param or "?"))
        vi[v.name] = dims
except Exception as e:
    print("shape inference failed:", e)
    vi = {}

init_names = {i.name for i in model.graph.initializer}
init_map = {i.name: i for i in model.graph.initializer}

print(f"total nodes: {len(model.graph.node)}")
for idx, n in enumerate(model.graph.node):
    ins = list(n.input)
    shape_in = vi.get(ins[0], [])
    print(f"[{idx:02d}] {n.op_type:16s} in={ins[0][:44]:44s} shape={shape_in} -> out={n.output[0][:44]}")
    for a in n.attribute:
        if a.type == onnx.AttributeProto.TENSOR:
            print(f"       attr {a.name} = tensor shape={onnx.helper.get_tensor_value(a.t).shape}")
        elif a.type == onnx.AttributeProto.INTS:
            print(f"       attr {a.name} = {list(a.ints)}")
        elif a.type == onnx.AttributeProto.INT:
            print(f"       attr {a.name} = {a.i}")
        elif a.type == onnx.AttributeProto.FLOAT:
            print(f"       attr {a.name} = {a.f}")

# Export weights to flat raw files + manifest
manifest = []
total = 0
for i in model.graph.initializer:
    arr = onnx.helper.get_tensor_value(i)
    if arr.dtype == np.float32 or arr.dtype == np.float64:
        arr = arr.astype(np.float32)
    safe = i.name.replace(":", "_").replace("/", "_").replace(".", "_")
    fn = os.path.join(out, safe + ".raw")
    arr.tofile(fn)
    manifest.append({
        "name": i.name, "file": os.path.basename(fn),
        "shape": list(arr.shape), "dtype": str(arr.dtype),
        "bytes": arr.nbytes,
    })
    total += arr.nbytes
with open(os.path.join(out, "weights.json"), "w") as f:
    json.dump(manifest, f, indent=1)
print(f"exported {len(manifest)} weight tensors, {total/1e6:.2f} MB total")
