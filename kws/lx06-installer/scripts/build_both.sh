#!/bin/bash
# build_both.sh — 基线(V22 原始 webd.c) + V13(10MB) 各构建一次，打印 sha 对比
set -e
R=/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer
W=/tmp/lx06-rootfs
cd "$R"

rm -rf "$W"
mkdir -p "$W"
unsquashfs -q -d "$W" "$R/build/releases/LX06Installer-V20261014.1/official-ssh/root.squashfs"
echo "=== 基线镜像内 /usr/sbin/dropbear ==="
sha256sum "$W/usr/sbin/dropbear"

HV=hooks/webd/webd.c
cp "$HV" /tmp/webd_v13.c
python3 scripts/reverse_v13.py /tmp/webd_v13.c /tmp/webd_baseline.c
cp /tmp/webd_baseline.c "$HV"
echo "=== 构建基线（应为 5604f14c...）==="
LX06_LIB="$W/lib" bash scripts/build_unified.sh /tmp/lx06-unified-baseline 2>&1 | tail -6
sha256sum /tmp/lx06-unified-baseline

cp /tmp/webd_v13.c "$HV"
echo "=== 构建 V13 (10MB) ==="
LX06_LIB="$W/lib" bash scripts/build_unified.sh /tmp/lx06-unified-v13 2>&1 | tail -6
sha256sum /tmp/lx06-unified-v13
ls -la /tmp/lx06-unified-baseline /tmp/lx06-unified-v13
