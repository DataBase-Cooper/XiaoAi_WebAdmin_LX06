#!/bin/sh
# LX06-MUSIC-SOURCE: 1
# LX06-EXTENSION-SKILL: on
set -eu

# Change this to the address the speaker can reach.
catalog_url='http://192.168.1.50:8787/catalog'

[ "$#" -eq 5 ] && [ "$1" = --music-source ] && [ "$2" = search ] || exit 2
exec curl -q -fsS --connect-timeout 1 --max-time 3 --max-filesize 16384 \
    --get "$catalog_url" --data-urlencode "scope=$3" \
    --data-urlencode "query=$4" --data-urlencode "artist=$5"
