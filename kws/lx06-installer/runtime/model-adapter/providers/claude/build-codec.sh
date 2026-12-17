#!/usr/bin/env bash
# New Claude upload codec only; does not replace any frozen or provider codec.
set -euo pipefail
cd "$(dirname "$0")"
out=${1:?new output path required}
[[ ! -e "$out" ]] || { echo 'Refusing to overwrite a codec' >&2; exit 1; }
legacy=${LX06_LEGACY_LIB:-/mnt/c/root}
mkdir -p "$(dirname "$out")"
crt=/usr/arm-linux-gnueabihf/lib
gccdir=$(dirname "$(arm-linux-gnueabihf-gcc -print-file-name=crtbeginS.o)")
obj=$(mktemp -d)
trap 'rm -rf "$obj"' EXIT
arm-linux-gnueabihf-gcc -D_TIME_BITS=32 -D_FILE_OFFSET_BITS=32 -Wall -Wextra -Werror=implicit-function-declaration -O2 -fPIE -c claude-codec.c -o "$obj/codec.o"
arm-linux-gnueabihf-gcc -D_TIME_BITS=32 -O2 -fPIE -c ../../../../hooks/webd/shim225.c -o "$obj/shim.o"
arm-linux-gnueabihf-gcc -nostdlib -pie -Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3 -Wl,-z,relro,-z,now -Wl,--unresolved-symbols=ignore-in-shared-libs \
  "$crt/Scrt1.o" "$crt/crti.o" "$gccdir/crtbeginS.o" "$obj/codec.o" "$obj/shim.o" \
  "$legacy/sysarm-libc-2.25.so" "$legacy/sysarm-libdl.so.2" "$legacy/sysarm-libgcc_s.so.1" -lgcc \
  "$gccdir/crtendS.o" "$crt/crtn.o" -o "$out"
arm-linux-gnueabihf-strip "$out"
if arm-linux-gnueabihf-readelf --dyn-syms -W "$out" | grep -Eq '@GLIBC_2\.(2[6-9]|[3-9][0-9])'; then
  echo 'Unsupported glibc ABI' >&2; exit 1
fi
sha256sum "$out"
