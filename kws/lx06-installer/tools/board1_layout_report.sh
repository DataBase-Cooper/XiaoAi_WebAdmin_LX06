#!/bin/sh
# LX06-LOG-NAME: 分区诊断
# LX06-SCRIPT-VERSION: V20261213-rc132
# LX06-INSTALL: root
# One-shot local report. No network, flash write, boot change or restart.
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
echo 'LX06 分区诊断开始'
printf 'version=%s board=%s boot_part=%s root=%s\n' \
  "$(cat /lx06-firmware-version 2>/dev/null)" "$(fw_env -g board_id 2>/dev/null)" \
  "$(fw_env -g boot_part 2>/dev/null)" "$(awk '$2=="/"{print $1;exit}' /proc/mounts)"
printf 'dt=%s\n' "$(tr '\000' '\n' < /proc/device-tree/amlogic-dt-id 2>/dev/null)"
web=$(sha256sum /usr/sbin/lx06webd 2>/dev/null | awk '{print $1}')
case "$web" in
  324fe199e95b8682da114389dfae95bb020b61936bd888ba71dbe2d7c40f9faf) ui=RC131;;
  6e340eebce2bab574552e613f2152a5df616e6574035714eb46761a1558fc79f) ui=RC132;;
  ca29beb4ed90ca306ef59a55987c5e0de121b40fc893a0836f1fcc05c603d9f5) ui=bridge-RC132;;
  d53bb4cd68c35ad68faa4c409ec6142e3ebeaa33164d694fdba082252d055fac) ui=bridge-RC131;;
  *) ui=other;;
esac
printf 'webd=%s sha256=%s\n' "$ui" "$web"
cat /proc/mtd
for i in 0 1 2 3 4 5 6; do
  p=/sys/class/mtd/mtd$i
  line="mtd$i"
  for key in offset size erasesize bad_blocks; do
    value=$(cat "$p/$key" 2>/dev/null)
    case "$value" in ''|*[!0-9]*) value=unknown;; esac
    line="$line $key=$value"
  done
  echo "$line"
done
echo 'LX06 分区诊断结束'
