set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
umask 077
web=/usr/sbin/lx06webd
service=/etc/init.d/lx06webd
stage=/tmp/lx06-rc105-pc-bridge
file=$stage/lx06webd
orig=4cee1f8b3a9449bb532ee57d3d04447ce724145f8fe644c0796a467c596317bd
patch=a8977e66df9c29b8dde61487b4f584be3fc3bdb693892566bee2bbd9901ca22b
fail() { echo "ERROR $*" >&2; exit 1; }
digest() { sha256sum "$1" | awk '{print $1}'; }
serving() {
    inode=$(awk '$2 ~ /:0058$/ && $4=="0A" {print $10; exit}' /proc/net/tcp)
    [ -n "$inode" ] || return 1
    for p in $(pidof lx06webd); do
        [ "$(digest "/proc/$p/exe")" = "$patch" ] || continue
        for fd in /proc/"$p"/fd/*; do
            [ "$(readlink "$fd" 2>/dev/null)" = "socket:[$inode]" ] && return 0
        done
    done
    return 1
}
[ "$(id -u)" = 0 ] || fail 'administrator SSH required'
[ "$(cat /lx06-firmware-version)" = V20261208.1-rc105 ] || fail 'source version mismatch'
[ "$(fw_env -g boot_part)" = boot0 ] || fail 'configured boot slot mismatch'
awk '$1=="/dev/mtdblock4" && $2=="/" && $3=="squashfs"{n++} END{exit(n!=1)}' /proc/mounts || fail 'running root mismatch'
board=$(fw_env -g board_id) || fail 'board_id unavailable'
[ "$board" = 1 ] || fail 'only board_id=1 supported'
[ "$(tr '\000' '\n' </proc/device-tree/amlogic-dt-id)" = xiaomi_lx06_v01 ] || fail 'unexpected device tree'
# This only starts the in-RAM service. Both preflight and worker validate the
# partition map and the worker verifies the original v01 kernel before writing.
[ ! -e /data/.lx06-deepwipe ] || fail 'pending DATA wipe'
[ ! -L /tmp/lx06-ota.lock ] || fail 'invalid OTA lock'
exec 9>>/tmp/lx06-ota.lock
flock -n 9 || fail 'upgrade already active'
current=$(digest "$web")
if [ "$current" = "$patch" ] && serving; then cat >/dev/null; echo 'BRIDGE_READY'; exit 0; fi
[ "$current" = "$orig" ] || fail "unrecognized Web88 hash $current"
step=mkdir
mkdir "$stage" || fail 'temporary bridge directory already exists'
mounted=0
rollback() {
    rc=$?
    trap - EXIT HUP INT TERM
    echo "ERROR bridge stage=$step exit=$rc" >&2
    if [ "$mounted" = 1 ]; then
        umount "$web" || { echo 'ERROR could not remove temporary mount' >&2; exit 1; }
        "$service" restart 9>&- || echo 'ERROR original Web88 restart failed' >&2
    fi
    rm -f "$file"
    rmdir "$stage"
    exit 1
}
trap rollback EXIT
trap 'exit 1' HUP INT TERM
step=transfer
echo "Web88 transfer: limit=$(ulimit -f) tmp_available_KiB=$(df -k /tmp | awk 'END{print $4}')"
cat >"$file"
step=checksum
[ "$(digest "$file")" = "$patch" ] || fail 'transferred Web88 checksum mismatch'
chmod 700 "$file"
step=mount
mount -o bind "$file" "$web"
mounted=1
step=restart
"$service" restart 9>&-
step=listener
n=0
while [ "$n" -lt 25 ]; do
    if serving; then
        trap - EXIT HUP INT TERM
        echo BRIDGE_READY
        exit 0
    fi
    sleep 1
    n=$((n+1))
done
fail "Web88 listening process did not match; pids=$(pidof lx06webd || :)"
