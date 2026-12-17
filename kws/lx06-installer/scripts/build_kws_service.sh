#!/bin/sh
# Build the two local wake service files for the firmware staging directory.
# LX06_LIB points at lib/ extracted from a stock-compatible LX06 rootfs.
set -eu
cd "$(dirname "$0")/.."
out=${1:-build/kws-service}
lib=${LX06_LIB:?set LX06_LIB to the extracted target lib directory}
cc=${CC:-arm-linux-gnueabihf-gcc}
strip=${STRIP:-arm-linux-gnueabihf-strip}
test -f "$lib/libc.so.6"
test -f "$lib/libgcc_s.so.1"
mkdir -p "$out"
sh -n hooks/wakeword/watch-openwakeword.sh
"$cc" -D_TIME_BITS=32 -D_FILE_OFFSET_BITS=32 -O2 -Wall -Wextra -Werror \
    -nodefaultlibs -L"$lib" -Wl,-rpath-link,"$lib" -Wl,-z,now -Wl,-z,relro \
    hooks/wakeword/kws-supervisor.c -o "$out/kws-supervisor" \
    -l:libc.so.6 -l:libgcc_s.so.1 -lgcc
"$strip" "$out/kws-supervisor"
install -m 755 hooks/wakeword/watch-openwakeword.sh "$out/watch-openwakeword.sh"
