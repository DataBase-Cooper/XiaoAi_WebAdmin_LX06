#!/usr/bin/env python3
"""z10: lwake_cnn.c -> lwake_cnn_int8.c 变换 (声明/基元/调用点三段, 可 diff 审查)."""
import re

src = open('src/lwake_cnn.c').read()

# 1) 声明块: extern const float LWn[...], LBn[...]; -> int8 版
decl_re = re.compile(r'extern const float (LW\d+)\[([^\]]+)\](?:, (LB\d+)\[[^\]]+\])?;')
def decl_sub(mo):
    lw, dims, lb = mo.group(1), mo.group(2), mo.group(3)
    i = lw[2:]
    out = 'extern const signed char LWQ%s[%s]; extern const float LWS%s[%d];' % (
        i, dims.replace(' ', '').replace('*', '*'), i, {'0': 24, '1': 24, '2': 24, '3': 48, '4': 48, '5': 48, '6': 48, '7': 72, '8': 72, '9': 72, '10': 72}.get(i, 96))
    if lb:
        out += ' extern const float %s[%s];' % (lb, dims if i == '0' else {'24': 24, '48': 48, '72': 72, '96': 96}.get(lb[2:], 96))
    return out + '\n'
# 简化: bias 形状不重要(C 只用 bias[c]) — 直接查 EXPECT
BIAS_N = {'0': 24, '1': 24, '2': 24, '3': 48, '4': 48, '5': 48, '6': 48, '7': 72, '8': 72, '9': 72, '10': 72,
          '11': 96, '12': 96, '13': 96, '14': 96, '15': 96, '16': 96, '17': 96, '18': 96, '19': 96}
CO_N = dict(BIAS_N)
def decl_sub2(mo):
    lw, dims, lb = mo.group(1), mo.group(2), mo.group(3)
    i = lw[2:]
    out = 'extern const signed char LWQ%d[%s]; extern const float LWS%d[%d];' % (int(i), dims.replace(' ', ''), int(i), CO_N[i])
    if lb:
        out += ' extern const float LB%d[%d];' % (int(i), BIAS_N[i])
    return out
src = decl_re.sub(decl_sub2, src)

# 2) 基元签名+权重读: wt 参数类型 const float* -> const void* + 新参 const float *wsc
src = src.replace(
    'static void conv13(const float *in, int Ci, int H, int W, const float *wt,\n                   const float *bias, float *out, int Co)',
    'static void conv13(const float *in, int Ci, int H, int W, const void *wt, const float *wsc,\n                   const float *bias, float *out, int Co)')
src = src.replace(
    'static void conv31(const float *in, int Ci, int H, int W, const float *wt,\n                   const float *bias, float *out, int Co)',
    'static void conv31(const float *in, int Ci, int H, int W, const void *wt, const float *wsc,\n                   const float *bias, float *out, int Co)')
src = src.replace(
    'static void conv33(const float *in, int H, int W, const float *wt, float *out, int Co)',
    'static void conv33(const float *in, int H, int W, const void *wt, const float *wsc, float *out, int Co)')
# 权重读取: wt[...] -> WQ(wt, wsc, c, idx)
for pat, rep in [
    (r's \+= wt\[\(size_t\)\(c \* Ci \+ ci\) \* 3 \+ 0\]', 's += wsc[c] * (float)((const signed char *)wt)[(size_t)(c * Ci + ci) * 3 + 0]'),
    (r's \+= wt\[\(size_t\)\(c \* Ci \+ ci\) \* 3 \+ 1\]', 's += wsc[c] * (float)((const signed char *)wt)[(size_t)(c * Ci + ci) * 3 + 1]'),
    (r's \+= wt\[\(size_t\)\(c \* Ci \+ ci\) \* 3 \+ 2\]', 's += wsc[c] * (float)((const signed char *)wt)[(size_t)(c * Ci + ci) * 3 + 2]'),
    (r's \+= wt\[c \* 9 \+ kh \* 3 \+ kw\]', 's += wsc[c] * (float)((const signed char *)wt)[c * 9 + kh * 3 + kw]'),
]:
    src2 = re.sub(pat, rep, src)
    assert src2 != src, pat
    src = src2

# 3) 调用点: LWn -> LWQn, LWSn
src = re.sub(r'\bLW(\d+)\b', lambda m: 'LWQ%s' % m.group(1), src)
src = re.sub(r'conv13\(([^;]*?)LWQ(\d+), ', lambda m: 'conv13(%sLWQ%s, LWS%s, ' % (m.group(1), m.group(2), m.group(2)), src)
src = re.sub(r'conv31\(([^;]*?)LWQ(\d+), ', lambda m: 'conv31(%sLWQ%s, LWS%s, ' % (m.group(1), m.group(2), m.group(2)), src)
src = re.sub(r'conv33\(([^;]*?)LWQ0, ', lambda m: 'conv33(%sLWQ0, LWS0, ' % m.group(1), src)

open('src/lwake_cnn_int8.c', 'w').write(src)
print('written src/lwake_cnn_int8.c')
# 抽查
for ln in src.splitlines():
    if 'conv33(mel' in ln or 'conv13(A, 24, h, 32' in ln or 'LWQ0[24' in ln:
        print('  |', ln.strip()[:110])
