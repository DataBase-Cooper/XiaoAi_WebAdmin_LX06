#!/bin/sh
# SPDX-License-Identifier: AGPL-3.0-only
# Anonymous QR smoke probe. No login, cookie storage or inventory calls.
set -eu
umask 077
[ "$#" -eq 1 ] && [ -x "$1" ] || exit 2
helper=$1
work=$(mktemp -d /tmp/lx06-mijia-qr.XXXXXX) || exit 1
trap 'rm -f "$work/response"; rmdir "$work"' EXIT
trap 'exit 1' HUP INT TERM

fetch() (
    ulimit -f 64
    # Fixed HTTPS destinations validated by the C helper before every request.
    # URLs go through stdin so transient QR parameters stay out of argv.
    printf 'url = "%s"\n' "$1" | /usr/bin/curl -qfsS --proto '=https' --noproxy '*' \
        --globoff --connect-timeout 3 --max-time 6 --max-filesize 16384 \
        -A 'LX06-Inventory/0.1' --config - -o "$work/response" 2>/dev/null
)

fetch 'https://account.xiaomi.com/pass/serviceLogin?_json=true&sid=mijia&_locale=zh_CN'
start=$("$helper" qr-location <"$work/response")
fetch "$start"
image=$("$helper" qr-session <"$work/response")
fetch "$image"
"$helper" qr-png <"$work/response"
