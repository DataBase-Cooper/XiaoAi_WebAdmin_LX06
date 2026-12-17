#!/bin/sh
set -eu
S=/mnt/c/Users/developer/AppData/Local/hermes/cache/scratch
P="$S/vendor-aec-matrix"
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$P"
D=/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer/build/native-ready-offline-attempt2/stock-root
C=/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer/runtime/dialogue-core
sha256sum "$D/usr/lib/libxaudio_engine.so" | grep '^ae3f7ca5502f74eb88d2001253cb0c3cd4fdb9d6e860c902b44964f0aa2dc65c  ' >/dev/null
arm-linux-gnueabihf-gcc -O2 -c "$SRC/probe.c" -o "$P/probe.o"
arm-linux-gnueabihf-gcc -nostdlib -Wl,--allow-shlib-undefined -Wl,--dynamic-linker=/lib/ld-linux-armhf.so.3 -o "$P/probe" /usr/arm-linux-gnueabihf/lib/Scrt1.o /usr/arm-linux-gnueabihf/lib/crti.o "$P/probe.o" "$D/usr/lib/libxaudio_engine.so" "$D/lib/libm.so.6" "$D/lib/libc.so.6" /usr/arm-linux-gnueabihf/lib/crtn.o
gcc -O2 -I"$C" -I"$C/vendor/libfvad/include" -I"$C/vendor/libfvad/src" "$SRC/analyze.c" "$C/voice_guard.c" $(find "$C/vendor/libfvad/src" -name '*.c' -print) -lm -pthread -o "$P/analyze"
mkdir -p "$P/root"
unshare -m -n sh -eu -c '
P="$1"; D="$2"; R="$P/root"
mount -t tmpfs -o mode=700,size=64m tmpfs "$R"
mkdir -p "$R/lib" "$R/usr/lib" "$R/tmp" "$R/proc"
printf "processor : 0\nFeatures : half thumb fastmult vfp edsp neon vfpv3 tls vfpv4\n" > "$R/proc/cpuinfo"
cp /usr/bin/qemu-arm-static "$R/qemu-arm-static"
cp "$P/probe" "$R/probe"
cp "$D/usr/lib/libxaudio_engine.so" "$R/usr/lib/"
for f in ld-linux-armhf.so.3 libc.so.6 libgcc_s.so.1 libm.so.6; do cp -L "$D/lib/$f" "$R/lib/$f"; done
cp -L "$D/usr/lib/libstdc++.so.6" "$R/lib/libstdc++.so.6"
exec strace -f -e trace=openat,connect,socket -o "$P/trace.txt" chroot "$R" /qemu-arm-static -E LD_LIBRARY_PATH=/usr/lib:/lib -E LD_PRELOAD=libstdc++.so.6:libm.so.6 /probe
' sh "$P" "$D" > "$P/samples.txt"
"$P/analyze" < "$P/samples.txt" > "$P/metrics.csv"
python3 "$SRC/check.py" "$P/metrics.csv"
sha256sum "$SRC/probe.c" "$SRC/analyze.c" "$P/metrics.csv"
