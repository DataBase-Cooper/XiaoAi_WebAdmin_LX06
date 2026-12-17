#!/bin/sh
# Linux only; private POSIX scratch, never device DATA.
set -eu
: "${TMPDIR:?set TMPDIR to a private POSIX scratch directory}"
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
dir=$(mktemp -d "$TMPDIR/lx06-owner-transaction.XXXXXX")
trap 'rm -rf "$dir"' EXIT HUP INT TERM
printf 'MemFree: 16000 kB\nMemAvailable: 32000 kB\n' > "$dir/meminfo"
cc -O2 -Wall -Wextra -Werror "-DLX06_SESSION_FILE=\"$dir/session\"" "-DLX06_MEMINFO_FILE=\"$dir/meminfo\"" "$root/hooks/xiaoai/session-run.c" -o "$dir/session-run"
cc -O2 -Wall -Wextra -Werror -Wno-unused-function "-DLX06_SESSION_FILE=\"$dir/session\"" "$root/hooks/xiaoai/session-owner-transaction.c" "$root/tests/test_session_owner_transaction.c" -o "$dir/test"
timeout 15 "$dir/test" "$dir/session-run" "$dir/session"
