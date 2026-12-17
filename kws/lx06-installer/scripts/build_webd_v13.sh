#!/bin/bash
# build_webd_v13.sh — 构建 LX06 统一二进制（dropbear 89 + webd 88，上传上限 10MB）
set -e
R=/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer
W=/tmp/lx06-rootfs
OUT=${1:-/tmp/lx06-unified-10mb}

rm -rf "$W"
mkdir -p "$W"
unsquashfs -q -d "$W" "$R/build/releases/LX06Installer-V20261014.1/official-ssh/root.squashfs"
echo "baseline /usr/sbin/dropbear (should = 5604f14c0313a48636550a879a6afd7eb43095182d9c0117b26cf49991dfcab1):"
sha256sum "$W/usr/sbin/dropbear"
[ -f "$W/lib/libc.so.6" ] || { echo "MISS sysroot libc"; exit 1; }

LX06_LIB="$W/lib" bash "$R/scripts/build_unified.sh" "$OUT"
echo "NEW:"
sha256sum "$OUT"
