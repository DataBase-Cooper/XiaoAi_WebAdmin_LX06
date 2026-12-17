#!/usr/bin/env python3
"""Add the intermediate mel image (Squeeze:0) as a graph output so ORT can
return it. Produces <model>.melout.onnx alongside the input."""
import sys
import onnx
from onnx import helper, TensorProto

src, dst = sys.argv[1], sys.argv[2]
m = onnx.load(src)

# Find the node producing 'Squeeze:0' (the stacked mel, pre-unsqueeze)
target = None
for n in m.graph.node:
    if n.op_type == "Squeeze" and n.output[0] == "Squeeze:0":
        target = n
        break
assert target is not None, "Squeeze:0 not found"

# Make sure it is a graph output
have = any(o.name == "Squeeze:0" for o in m.graph.output)
if not have:
    # infer a shape proto (dims unknown -> use dim_param)
    op = helper.make_tensor_value_info(
        "Squeeze:0", TensorProto.FLOAT, ["batch", "chan", "time"])
    m.graph.output.append(op)

onnx.checker.check_model(m)
onnx.save(m, dst)
print("wrote", dst)
