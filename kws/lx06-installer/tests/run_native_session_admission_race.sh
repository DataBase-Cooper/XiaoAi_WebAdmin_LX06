#!/bin/sh
# Linux only. TMPDIR must be a private POSIX filesystem, not live device DATA.
set -eu
: "${TMPDIR:?set TMPDIR to a private POSIX scratch directory}"
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
dir=$(mktemp -d "$TMPDIR/lx06-admission-race.XXXXXX")
trap 'rm -rf "$dir"' EXIT HUP INT TERM
printf 'MemFree: 16000 kB\nMemAvailable: 32000 kB\n' > "$dir/meminfo"
cc -O2 -Wall -Wextra -Werror "-DLX06_SESSION_FILE=\"$dir/session\"" "-DLX06_MEMINFO_FILE=\"$dir/meminfo\"" "$root/hooks/xiaoai/session-run.c" -o "$dir/session-run"
cc -O2 -pthread "$root/tests/test_native_session_admission_race.c" -ldl -o "$dir/test"
timeout 10 "$dir/test" "$dir" "$dir/session-run"
