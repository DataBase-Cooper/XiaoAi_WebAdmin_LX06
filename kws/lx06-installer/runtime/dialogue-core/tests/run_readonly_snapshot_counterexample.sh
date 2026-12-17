#!/bin/sh
# Offline synthetic counterexample. Requires Linux unshare/mount and python3.
set -eu
if [ "${1:-}" != --isolated ]; then
    exec unshare -m -n -- sh "$0" --isolated
fi
base=/mnt/c/Users/developer/AppData/Local/hermes/cache/scratch
[ -d "$base" ] || { echo 'scratch directory unavailable' >&2; exit 1; }
work=$(mktemp -d "$base/readonly-snapshot.XXXXXXXX")
cleanup() {
    umount "$work/ro" 2>/dev/null || :
    umount "$work" 2>/dev/null || :
    rmdir "$work" 2>/dev/null || :
}
trap cleanup EXIT HUP INT TERM
mount --make-rprivate /
mount -t tmpfs -o mode=700,size=4m tmpfs "$work"
mkdir "$work/rw" "$work/ro"
mount --bind "$work/rw" "$work/ro"
mount -o remount,bind,ro "$work/ro"
python3 "$(dirname "$0")/test_readonly_snapshot_counterexample.py" "$work/rw" "$work/ro"
