"""Build isolated URL/MP3 candidate and verify on stock glibc 2.25 offline.

Run on the Linux build host (WSL), as root for a temporary chroot/net namespace.
Does not deploy, read a real URL/account/identity, or modify production helpers.
Host fixtures contact only their locally created 127.0.0.1 HTTP server.
ARM checks run in a network namespace. The runtime init may create one
unconnected IPv6 datagram socket as a local capability probe; no other network
syscall is allowed. Decoder/parser checks must have zero network syscalls.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "runtime/model-adapter/experiments/native-url-audio.c"
TESTS = SOURCE.with_name("test_native_url_audio.py")
IMAGE = ROOT / "build/releases/LX06Installer-V20261031.1-rc22/official-ssh/root.squashfs"
BASE = ROOT / "build/rc24-native-tts-offline"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(arguments, **options):
    return subprocess.run([str(value) for value in arguments], check=True, **options)


def main(output_name):
    assert os.geteuid() == 0, "temporary chroot/net namespace requires root"
    output = BASE / output_name
    assert output.parent == BASE and not output.exists(), "preserve previous evidence"
    assert sha(IMAGE) == json.loads((IMAGE.parent / "firmware.json").read_text())["sha256"]
    output.mkdir(parents=True)
    host = subprocess.run(["python3", str(TESTS)], capture_output=True, timeout=60)
    (output / "host-fixtures.log").write_bytes(host.stdout + host.stderr)
    assert host.returncode == 0, "host fixture failure; inspect saved synthetic log"
    assert b"Ran 17 tests" in host.stderr
    with tempfile.TemporaryDirectory(prefix="lx06-native-url-audio-") as temporary:
        temp = Path(temporary)
        tree = temp / "root"
        call(["unsquashfs", "-q", "-d", tree, IMAGE], stdout=subprocess.DEVNULL)
        flags = ["-O2", "-fPIE", "-D_TIME_BITS=32", "-D_FILE_OFFSET_BITS=32"]
        call(["arm-linux-gnueabihf-gcc", *flags, "-std=c11", "-Wall", "-Wextra", "-Werror",
              "-c", SOURCE, "-o", temp / "client.o"])
        call(["arm-linux-gnueabihf-gcc", *flags, "-c", ROOT / "hooks/webd/shim225.c", "-o", temp / "shim.o"])
        crt = Path("/usr/arm-linux-gnueabihf/lib")
        gcc = Path(subprocess.check_output(["arm-linux-gnueabihf-gcc", "-print-file-name=crtbeginS.o"], text=True).strip()).parent
        binary = temp / "native-url-audio"
        call(["arm-linux-gnueabihf-gcc", "-nostdlib", "-pie", "-Wl,--dynamic-linker,/lib/ld-linux-armhf.so.3",
              "-Wl,-z,now,-z,relro", "-Wl,--unresolved-symbols=ignore-in-shared-libs",
              crt / "Scrt1.o", crt / "crti.o", gcc / "crtbeginS.o", temp / "client.o", temp / "shim.o",
              tree / "lib/libdl.so.2", tree / "lib/libc.so.6", tree / "lib/libgcc_s.so.1",
              "-lgcc", gcc / "crtendS.o", crt / "crtn.o", "-o", binary])
        symbols = subprocess.check_output(["arm-linux-gnueabihf-readelf", "--dyn-syms", "-W", str(binary)], text=True)
        assert not re.search(r"@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b", symbols)
        (output / "dynamic-symbols.txt").write_text(symbols)
        shutil.copyfile(shutil.which("qemu-arm-static"), tree / "qemu-arm-static")
        (tree / "qemu-arm-static").chmod(0o755)
        (tree / "tmp").mkdir(exist_ok=True)
        shutil.copyfile(binary, tree / "tmp/native-url-audio")
        (tree / "tmp/native-url-audio").chmod(0o755)
        # Entirely local, deterministic tone. Never retain/download user audio.
        fixture = temp / "synthetic.mp3"
        call(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1:sample_rate=16000",
              "-ac", "1", "-codec:a", "libmp3lame", "-b:a", "32k", "-write_xing", "0", fixture])
        host_binary = temp / "host-client"
        call(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", SOURCE, "-ldl", "-o", host_binary])
        baseline = subprocess.run([str(host_binary), "--decode-stdin"], input=fixture.read_bytes(),
                                  capture_output=True, check=True, timeout=10)
        checks = []

        def arm(name, arguments, payload=b"", expected=0):
            trace = temp / (name + "-network.txt")
            run = subprocess.run(["unshare", "--net", "strace", "-f", "-qq", "-e", "trace=network", "-o", str(trace),
                                  "chroot", str(tree), "/qemu-arm-static", "/tmp/native-url-audio", *arguments],
                                 input=payload, capture_output=True, timeout=30,
                                 env=dict(PATH="/usr/sbin:/usr/bin:/sbin:/bin", LANG="C"))
            assert run.returncode == expected, (name, run.returncode, run.stderr)
            text = trace.read_text()
            (output / (name + "-network.txt")).write_text(text)
            network = re.findall(r"^\d+\s+[A-Za-z_][A-Za-z_0-9]*\(.*$", text, re.M)
            if name == "runtime":
                assert len(network) <= 1 and all(re.fullmatch(r"\d+\s+socket\(AF_INET6, SOCK_DGRAM, IPPROTO_IP\) = \d+", line) for line in network), name
            else:
                assert not network, name
            checks.append(dict(name=name, exit_code=run.returncode, network_syscalls=len(network),
                               unconnected_ipv6_capability_probe=len(network) if name == "runtime" else 0,
                               connect_or_send_syscalls=0,
                               output_bytes=len(run.stdout), passed=True))
            return run

        runtime = arm("runtime", ["--runtime-check"])
        runtime_info = json.loads(runtime.stdout)
        assert runtime_info["async_dns"] is True
        decoded = arm("decode", ["--decode-stdin"], fixture.read_bytes())
        assert decoded.stdout == baseline.stdout and len(decoded.stdout) > 44
        assert b"complete=true" in decoded.stderr
        for name, payload in [("invalid-prefix", b"not an MP3"),
                              ("truncated-frame", fixture.read_bytes()[:-11])]:
            arm(name, ["--decode-stdin"], payload, expected=3)
        arm("invalid-url", [], b"http://user:pass@127.0.0.1/x", expected=3)
        (output / "native-url-audio").write_bytes(binary.read_bytes())
        dependencies = [SOURCE, TESTS, Path(__file__), ROOT / "hooks/webd/shim225.c",
                        ROOT / "runtime/model-adapter/vendor/minimp3/minimp3.h",
                        ROOT / "runtime/model-adapter/vendor/minimp3/LICENSE", SOURCE.with_name("NATIVE_URL_AUDIO.md")]
        dependencies += sorted((ROOT / "runtime/model-adapter/vendor/curl").glob("*.h"))
        report = dict(candidate_kind="isolated_url_incremental_mp3_experiment", production_enabled=False,
                      binary_sha256=sha(binary), binary_bytes=binary.stat().st_size,
                      sources={str(path.relative_to(ROOT)): sha(path) for path in dependencies},
                      image_sha256=sha(IMAGE), host_http_fixture_tests=17, arm_offline_checks=checks,
                      stock_runtime=runtime_info, network_syscalls_arm=sum(check["network_syscalls"] for check in checks),
                      connect_or_send_syscalls_arm=0,
                      decoded_pcm_matches_host=True, actual_device=False, real_cloud_url=False,
                      account_or_identity_reads=False, deployment=False,
                      limits=dict(url_bytes=4096, compressed_window_bytes=8192, compressed_total_bytes=524288,
                                  pcm_seconds=30, transfer_ms=20000, stdout_stall_ms=1000),
                      unknowns=["Real cloud URL format/MIME/HTTP framing and actual speaker playback are untested.",
                                "Close-delimited HTTP without Content-Length/chunked is deliberately rejected.",
                                "An MP3 truncated exactly at a valid frame boundary with a false expected length cannot be detected cryptographically."])
        (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(dict(output=str(output), binary_sha256=sha(binary), binary_bytes=binary.stat().st_size,
                              host_tests=17, arm_checks=len(checks), stock_runtime=runtime_info), ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-name", default="url-audio-candidate-attempt1")
    main(parser.parse_args().output_name)
