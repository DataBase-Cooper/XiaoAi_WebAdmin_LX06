#!/bin/sh
set -eu
out=${1:-build/memory}
arm=${LX06_SYSROOT:-build/media163/arm}
src=runtime/memory
mkdir -p "$out"
crt=/usr/arm-linux-gnueabihf/lib
gccdir=$(dirname "$(arm-linux-gnueabihf-gcc -print-file-name=crtbeginS.o)")
tool=${2:-memory}
if [ "$#" -ge 2 ]; then shift 2; else set --; fi
arm-linux-gnueabihf-gcc -Os -Wall -Wextra -Werror -Wno-misleading-indentation -Wno-unused-function -std=gnu11 -DLX06_LEGACY_ARM -D_TIME_BITS=32 -D_FILE_OFFSET_BITS=32 -fPIE -nostdlib -pie \
 -Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3 -Wl,-z,relro,-z,now -Wl,--unresolved-symbols=ignore-in-shared-libs \
 "$crt/Scrt1.o" "$crt/crti.o" "$gccdir/crtbeginS.o" "$src/$tool.c" "$@" hooks/webd/shim225.c hooks/robust/stat225_shim.c \
 "$arm/usr/lib/libsqlite3.so.0" "$arm/lib/libc-2.25.so" "$arm/lib/libgcc_s.so.1" -lgcc "$gccdir/crtendS.o" "$crt/crtn.o" -o "$out/$tool"
arm-linux-gnueabihf-strip "$out/$tool"
