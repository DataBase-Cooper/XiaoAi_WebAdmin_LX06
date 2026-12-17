#!/usr/bin/env bash
# build_rc2511_wsl.sh — WSL: 符号链接农场 + 官方构建脚本 → /tmp/lx06webd-rc2511 (ARM)
# rc25.10 = rc25.7 + wipe 修复（两层：文件级清空+回验 / boot 钩子深度格式化）
#         + accept 响应 wipe 字段改字符串（前端 === '1' 契约）
set -e
R=/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer
S=/mnt/c/Users/developer/AppData/Local/hermes/cache/scratch/lx06-fw-upgrade
B=/tmp/rc2511build
rm -rf $B
mkdir -p $B/scripts $B/hooks/webd
ln -s $R/scripts/build_webd_standalone.sh $B/scripts/build_webd_standalone.sh
cp $S/webd_rc2511.c $B/hooks/webd/webd.c
for f in $R/hooks/webd/*; do
  b=$(basename "$f")
  [ "$b" = "webd.c" ] && continue
  cp -a "$f" $B/hooks/webd/"$b"
done
ln -s $R/hooks/unified $B/hooks/unified
ln -s $R/hooks/robust $B/hooks/robust
ln -s $R/hooks/upgrade $B/hooks/upgrade
[ -d "$R/build/native-ready-offline-attempt2/stock-root/lib" ] || { echo "LX06_LIB missing"; exit 1; }
LX06_LIB=$R/build/native-ready-offline-attempt2/stock-root/lib \
LX06_FW_VERSION="V20261103.11-rc25.11" \
bash $B/scripts/build_webd_standalone.sh /tmp/lx06webd-rc2511
sha256sum /tmp/lx06webd-rc2511
ls -la /tmp/lx06webd-rc2511
