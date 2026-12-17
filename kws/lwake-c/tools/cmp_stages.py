import numpy as np, json, struct

ref = np.load("/tmp/lwake_ref.npz")
order = json.load(open("/tmp/lwake_ref_order.json"))
raw = open("/tmp/lwake_stages.bin", "rb").read()
pos = 0
stages = []
while pos < len(raw):
    nd, = struct.unpack_from("i", raw, pos); pos += 4
    dims = list(struct.unpack_from(f"{nd}i", raw, pos)); pos += 4 * nd
    n = 1
    for d in dims:
        n *= d
    a = np.frombuffer(raw, dtype=np.float32, count=n, offset=pos).copy()
    pos += 4 * n
    stages.append(a.reshape(dims))


def analyze(stage, tag):
    c = stages[stage]
    r = ref[order[stage]][0]
    d = np.abs(c - r)
    i = np.unravel_index(d.argmax(), d.shape)
    print(f"{tag}: maxdiff at idx {i}  c={c[i]:.5f} ref={r[i]:.5f}")
    cc, hh = i[0], i[1]
    dr = np.abs(c[cc, hh] - r[cc, hh])
    ws = list(range(min(6, dr.size))) + list(range(max(0, dr.size - 3), dr.size))
    print("   row (c=%d,h=%d) diff by w: %s" % (cc, hh, {w: round(float(dr[w]), 3) for w in sorted(set(ws))}))
    print("   c  : %s" % [round(float(v), 4) for v in c[cc, hh][:8]])
    print("   ref: %s" % [round(float(v), 4) for v in r[cc, hh][:8]])


analyze(1, "L0")
analyze(2, "L1")

# row-shift correlation on L1, channel 0
c = stages[2][0]
r = ref[order[2]][0][0]
for sh in range(-3, 4):
    if sh >= 0:
        a, b = c[:, sh:], r[:, :r.shape[1] - sh] if sh else r
    else:
        a, b = c[:, -sh:], r[:, -sh:]
    if a.size:
        print("  L1 row-shift %:+d  corr=%.5f" % (sh, np.corrcoef(a.ravel(), b.ravel())[0, 1]))

# column-shift correlation (h shift)
for sh in range(-3, 4):
    if sh >= 0:
        a, b = c[sh:, :], r[:r.shape[0] - sh, :] if sh else r
    else:
        a, b = c[-sh:, :], r[-sh:, :]
    if a.size:
        print("  L1 col-shift %:+d  corr=%.5f" % (sh, np.corrcoef(a.ravel(), b.ravel())[0, 1]))
