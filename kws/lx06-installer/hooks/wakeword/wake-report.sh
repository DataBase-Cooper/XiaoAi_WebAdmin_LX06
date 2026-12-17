#!/bin/sh
# Compatibility entry point for standalone callers. Account check lives in wake-market.sh.
set -eu
[ "${1:-}" != --check ] || exit 0
[ "$3" = negative ] || exit 14
exec /bin/sh /usr/lib/lx06/wake-market.sh negative "$2" "$1"
