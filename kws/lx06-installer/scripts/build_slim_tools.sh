#!/bin/bash
set -euo pipefail
# Usage: LX06_OPUS_ARCHIVE=/path/to/libopus.a bash scripts/build_slim_tools.sh OUT EXTRACTED_ROOT
# Match the installed hard-float glibc ABI, never link against the host sysroot.
test "$#" -eq 2
out=$(realpath -m "$1")
base=$(realpath "$2")
lib=$base/lib
test -f "$lib/libc-2.25.so"
cd "$(dirname "$0")/.."
opus=${LX06_OPUS_ARCHIVE:?}
mkdir -p "$out"
test "$(sha256sum "$opus" | cut -c1-64)" = 5165847e3fd3494f3f6fc958bd4b3a0f74a2e5bedcf9e5ffe6f43bea567e2718
cat >"$out/abi.c" <<'C'
extern unsigned long long compat_strtoull(const char *,char **,int) __asm__("strtoull");
unsigned long long __isoc23_strtoull(const char *p,char **end,int base){return compat_strtoull(p,end,base);}
C
build_tool(){
 local name=$1
 shift
 arm-linux-gnueabihf-gcc -Os -Wl,-z,max-page-size=4096 "$out/abi.c" -fPIE -pie -fstack-protector-strong -U_TIME_BITS -D_TIME_BITS=32 -U_FILE_OFFSET_BITS -D_FILE_OFFSET_BITS=32 -ffunction-sections -fdata-sections -Wl,--gc-sections -Wl,-z,relro,-z,now -Wl,-z,defs -nodefaultlibs -Wl,--as-needed -L"$lib" -Wl,-rpath-link,"$lib" -Ihooks/xiaoai -Ihooks/robust -o "$out/$name" "$@" hooks/robust/shim225.c hooks/robust/stat225_shim.c -l:libpthread.so.0 -l:libdl.so.2 -l:libm.so.6 -l:libc.so.6 -l:libgcc_s.so.1 -l:ld-linux-armhf.so.3 -lgcc
 arm-linux-gnueabihf-strip -s "$out/$name"
 stat -c '%s %n' "$out/$name"
}
build_tool processed-mic-read -O2 hooks/xiaoai/processed-mic-read.c
build_tool session-run -DLX06_SESSION_PHONE_RUNTIME hooks/xiaoai/session-run.c runtime/dialogue-core/mode_gate.c
build_tool lx06-dialog-light hooks/xiaoai/dialog-light.c
build_tool xiaoai-ctl hooks/xiaoai/xiaoai-ctl.c
build_tool xiaoai-audio hooks/xiaoai/xiaoai-audio.c
build_tool lx06-listen-window -O2 hooks/xiaoai/lx06-listen-window.c hooks/xiaoai/listen-window.c hooks/xiaoai/template-matcher.c runtime/common/control_asr.c runtime/doubao/src/json.c "$opus"
build_tool official-router -Wl,--no-gc-sections -O2 hooks/xiaoai/official-router.c runtime/doubao/src/json.c runtime/doubao/src/text_match.c runtime/common/control_asr.c "$opus"
arm-linux-gnueabihf-strip --strip-unneeded "$base/usr/lib/lx06/lx06-transport-adapter" -o "$out/lx06-transport-adapter"

# Enforce the device loader and dependency set for each delivered executable.
for name in processed-mic-read session-run lx06-dialog-light xiaoai-ctl xiaoai-audio lx06-listen-window official-router lx06-transport-adapter; do
 qemu-arm -L "$base" "$lib/ld-linux-armhf.so.3" --library-path "$lib:$base/usr/lib" --list "$out/$name" >/dev/null
done
