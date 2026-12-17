set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
echo "version=$(cat /lx06-firmware-version) board=$(fw_env -g board_id) boot=$(fw_env -g boot_part)"
echo "dt=$(tr '\000' '\n' </proc/device-tree/amlogic-dt-id)"
cat /proc/mtd
for i in 0 1 2 3 4 5 6; do
  p=/sys/class/mtd/mtd$i
  printf 'mtd%s' "$i"
  for name in offset size erasesize bad_blocks; do
    v=$(cat "$p/$name" 2>/dev/null || :)
    case "$v" in ''|*[!0-9]*) v=unknown ;; esac
    printf ' %s=%s' "$name" "$v"
  done
  printf '\n'
done
[ "$(cat /lx06-firmware-version)" = V20261208.1-rc105 ] && [ "$(fw_env -g board_id)" = 1 ] && [ "$(fw_env -g boot_part)" = boot0 ] || exit 2
[ "$(tr '\000' '\n' </proc/device-tree/amlogic-dt-id)" = xiaomi_lx06_v01 ] || exit 3
[ ! -e /data/.lx06-deepwipe ] || exit 4
awk '$1=="mtd2:" && $4=="\"boot0\"" && $2=="00600000" && $3=="00020000" {n++} END{exit(n!=1)}' /proc/mtd || exit 5
case "$(sha256sum /usr/sbin/lx06webd | awk '{print $1}')" in
  4cee1f8b3a9449bb532ee57d3d04447ce724145f8fe644c0796a467c596317bd|a8977e66df9c29b8dde61487b4f584be3fc3bdb693892566bee2bbd9901ca22b) echo webd=known ;;
  *) echo webd=unrecognized; exit 6 ;;
esac
hash=$(dd if=/dev/mtdblock2 bs=2048 count=2582 2>/dev/null | sha256sum | awk '{print $1}')
[ "$hash" = d9512cf190eea1935c41a0cda0d5d46e718a0936ff1f4132d10041272b09a38e ] || { echo 'active_boot=unrecognized'; exit 7; }
echo active_boot=verified
