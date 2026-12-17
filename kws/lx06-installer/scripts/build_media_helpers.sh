#!/bin/sh
# Relink catalog parsers and optionally the player against the speaker ABI.
set -eu
lib=$1
out=$2
mkdir -p "$out"
cc=arm-linux-gnueabihf-gcc
crt=/usr/arm-linux-gnueabihf/lib
gccdir=$(dirname "$($cc -print-file-name=crtbeginS.o)")
tools="bilibili-catalog douyin-helper chrome-fetch"
if [ -n "${3:-}" ]; then
    audio=$3
    tools="$tools music-pcm"
fi
for tool in $tools; do
    case $tool in
        bilibili-catalog) set -- -DXZ_JSON_ENABLE_EVENTS -DXZ_JSON_EVENT_MAX_TOKENS=131072 -DXZ_JSON_MAX_TOKENS=16 \
            -I runtime/doubao/src runtime/music-provider/bili-lite/bilibili-catalog.c runtime/doubao/src/json.c;;
        chrome-fetch) set -- runtime/music-provider/chrome-fetch/chrome-fetch.c hooks/webd/shim225.c "$lib/sysarm-libdl.so.2";;
        douyin-helper) set -- runtime/music-provider/douyin/douyin-helper.c;;
        music-pcm) set -- runtime/music-provider/bili-lite/bilibili-pcm.c hooks/webd/shim225.c \
            "$audio/libasound.so.2.0.0" "$audio/libfdk-aac.so.2.0.2" \
            "$audio/libpthread-2.25.so" "$audio/libm-2.25.so";;
    esac
    "$cc" -Os -DLX06_LEGACY_ARM -D_TIME_BITS=32 -D_FILE_OFFSET_BITS=32 -fPIE -nostdlib -pie \
        -Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3 -Wl,-z,relro,-z,now -Wl,--unresolved-symbols=ignore-in-shared-libs \
        "$crt/Scrt1.o" "$crt/crti.o" "$gccdir/crtbeginS.o" "$@" "$lib/sysarm-libc-2.25.so" \
        "$lib/sysarm-libgcc_s.so.1" -lgcc "$gccdir/crtendS.o" "$crt/crtn.o" -o "$out/$tool"
    arm-linux-gnueabihf-strip "$out/$tool"
done
python3 - "$out" $tools <<'PY'
from pathlib import Path
import base64, hashlib, io, tarfile, gzip, re, textwrap, sys
root = Path('runtime/model-adapter')
paths = [root / (name + '_mcp.sh') for name in ('online_music', 'kids_story')]
def unpack(path):
    text = path.read_text()
    data = base64.b64decode(''.join(re.findall('^# data (.*)$', text, re.M)), validate=True)
    assert hashlib.sha256(data).hexdigest() == re.search('^bundled_music_sha=(.*)$', text, re.M)[1]
    return data
payload = unpack(paths[0])
assert payload == unpack(paths[1])
buf = io.BytesIO()
tools = set(sys.argv[2:])
with tarfile.open(fileobj=io.BytesIO(payload)) as src, tarfile.open(fileobj=buf, mode='w',format=tarfile.GNU_FORMAT) as dst:
    for item in src:
        name = Path(item.name).name
        file = src.extractfile(item) if item.isfile() else None
        if name in tools:
            tools.remove(name)
            data = (Path(sys.argv[1]) / name).read_bytes()
            item.size = len(data)
            file = io.BytesIO(data)
        dst.addfile(item, file)
assert not tools
data = gzip.compress(buf.getvalue(), compresslevel=9, mtime=0)
lines = ''.join('# data '+s+'\n' for s in textwrap.wrap(base64.b64encode(data).decode(),76))
for path in paths:
    text = re.sub('^bundled_music_sha=.*$', 'bundled_music_sha='+hashlib.sha256(data).hexdigest(),path.read_text(),flags=re.M)
    path.write_text(re.sub(r'(^# data .*\n)+',lines,text,flags=re.M))
    assert unpack(path) == data
PY
