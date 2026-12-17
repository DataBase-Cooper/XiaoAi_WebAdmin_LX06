#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/control-asr-probe
mkdir -p "$out"
legacy=${LX06_LEGACY_LIB:-/mnt/c/root}
crt=/usr/arm-linux-gnueabihf/lib
gccdir=$(dirname "$(arm-linux-gnueabihf-gcc -print-file-name=crtbeginS.o)")
test -s "$out/libstdc++.so.6"
arm-linux-gnueabihf-g++ -std=c++14 -fPIC -O2 -Wall -Wextra -Werror -D_TIME_BITS=32 -fno-exceptions \
 -c hooks/xiaoai/control-asr-probe.cc -o "$out/bridge.o"
arm-linux-gnueabihf-gcc -fPIC -O2 -c runtime/doubao/src/json.c -o "$out/json.o"
arm-linux-gnueabihf-g++ -shared -nostdlib -Wl,-z,relro,-z,now \
 -Wl,--unresolved-symbols=ignore-in-shared-libs \
 "$crt/crti.o" "$gccdir/crtbeginS.o" "$out/bridge.o" "$out/json.o" \
 "$out/libstdc++.so.6" "$legacy/sysarm-libpthread.so.0" "$legacy/sysarm-libdl.so.2" \
 "$legacy/sysarm-libc-2.25.so" "$legacy/sysarm-libgcc_s.so.1" -lgcc \
 "$gccdir/crtendS.o" "$crt/crtn.o" -o "$out/control-asr-probe.so"
if arm-linux-gnueabihf-readelf --dyn-syms -W "$out/control-asr-probe.so" | grep -Eq '@GLIBC_2\.(2[6-9]|[3-9][0-9])'; then
 echo 'unsupported glibc ABI' >&2; exit 1
fi
arm-linux-gnueabihf-strip "$out/control-asr-probe.so"
sha256sum "$out/control-asr-probe.so"
arm-linux-gnueabihf-gcc -std=c11 -O2 -Wall -Wextra -Werror -D_TIME_BITS=32 \
 -c hooks/xiaoai/control-asr-probe-client.c -o "$out/client.o"
arm-linux-gnueabihf-gcc -std=c11 -O2 -Wall -Wextra -Werror -D_TIME_BITS=32 \
 -c runtime/common/control_asr.c -o "$out/control.o"
arm-linux-gnueabihf-gcc -nostdlib -pie -Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3 \
 -Wl,--unresolved-symbols=ignore-in-shared-libs \
 "$crt/Scrt1.o" "$crt/crti.o" "$gccdir/crtbeginS.o" "$out/client.o" "$out/json.o" "$out/control.o" \
 "${OPUS_LIBRARY:-/opt/lx06/armhf/libopus.so.0.6.1}" \
 "$legacy/sysarm-libc-2.25.so" "$legacy/sysarm-libgcc_s.so.1" -lgcc \
 "$gccdir/crtendS.o" "$crt/crtn.o" -o "$out/control-asr-probe-client"
arm-linux-gnueabihf-strip "$out/control-asr-probe-client"
