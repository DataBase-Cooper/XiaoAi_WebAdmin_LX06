#!/bin/sh
# Build a Web88 resident for existing firmware, linked to the LX06 ARM runtime.
set -eu
lib=${1:?provide the directory containing sysarm-libc-2.25.so}
out=${2:?provide a build directory}
version=${3:?provide the matching firmware version}
mkdir -p "$out"
cc=arm-linux-gnueabihf-gcc
crt=/usr/arm-linux-gnueabihf/lib
gccdir=$(dirname "$($cc -print-file-name=crtbeginS.o)")
"$cc" -Os -Wall -Wextra -Werror -Wno-unused-function -D_TIME_BITS=32 -D_FILE_OFFSET_BITS=32 \
    -fPIE -nostdlib -pie -Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3 \
    -Wl,-z,relro,-z,now -Wl,--unresolved-symbols=ignore-in-shared-libs \
    "$crt/Scrt1.o" "$crt/crti.o" "$gccdir/crtbeginS.o" runtime/model-adapter/aux-focus.c \
    -DXZ_JSON_MAX_TOKENS=64 -ffunction-sections -fdata-sections -Wl,--gc-sections \
    hooks/robust/shim225.c runtime/doubao/src/json.c \
    "$lib/sysarm-libc-2.25.so" "$lib/sysarm-libgcc_s.so.1" -lgcc \
    "$gccdir/crtendS.o" "$crt/crtn.o" -o "$out/aux-focus"
arm-linux-gnueabihf-strip "$out/aux-focus"
python3 - "$out" "$version" <<'PY'
from pathlib import Path
import gzip, hashlib, re, sys
out = Path(sys.argv[1])
version = sys.argv[2]
if not re.fullmatch(r'V[0-9]{8}-rc[0-9]+', version):
    raise ValueError('invalid LX06 version')
binary = (out / 'aux-focus').read_bytes()
compressed = gzip.compress(binary, compresslevel=9, mtime=0)
script = out / 'aux_focus.sh'
with script.open('w', encoding='utf-8') as stream:
    stream.write('''#!/bin/sh
# LX06-LOG-NAME: AUX
# LX06-SCRIPT-VERSION: %s
# LX06-RUN: root
# LX06-RESIDENT: on
# LX06-EXTENSION-BEGIN
# {"version":1,"title":"AUX","load":"load","fields":[{"name":"aux_priority","label":"对话、播放和脚本优先于 AUX","type":"checkbox","widget":"switch","default":"true"}],"actions":[{"id":"load","label":"读取配置","fields":[]},{"id":"save","label":"保存配置","fields":["aux_priority"]}]}
# LX06-EXTENSION-END
set -eu
installed_script=$(readlink -f "$0") || installed_script=$0
if [ "$#" -eq 2 ] && [ "$1" = --web-action ]; then
    case "$2" in
        load) exec /usr/lib/lx06/script-settings show "$installed_script" ;;
        save) exec /usr/lib/lx06/script-settings save "$installed_script" ;;
        *) exit 2 ;;
    esac
fi
[ "$#" -eq 0 ] || exit 0
umask 077
work=$(mktemp -d /tmp/lx06-aux.XXXXXX)
cleanup() {
    rm -f "$work/guard" "$work/guard.gz"
    rmdir "$work"
}
trap cleanup EXIT
sed -n 's/^# data //p' "$0" | while IFS= read -r block; do printf '%%b' "$block"; done >"$work/guard.gz"
zcat "$work/guard.gz" >"$work/guard"
[ "$(sha256sum "$work/guard" | cut -d' ' -f1)" = %s ] || exit 1
chmod 700 "$work/guard"
exec 9<"$work/guard"
cleanup
trap - EXIT
exec /proc/self/fd/9 "${installed_script##*/}"
''' % (version, hashlib.sha256(binary).hexdigest()))
    for i in range(0, len(compressed), 64):
        stream.write('# data ' + ''.join('\\0%03o' % b for b in compressed[i:i+64]) + '\n')
script.chmod(0o755)
PY
sh -n "$out/aux_focus.sh"
