"""Build one immutable, stock-ARM-tested resident-wait firmware asset candidate.

Offline only. Does not operate a speaker, build an image, modify frozen rc24
staging or publish. The returned manifest is an explicit final-packer input.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = Path("runtime/model-adapter")
FIRMWARE_PATH = "usr/lib/lx06/account-wait"
SOURCES = [ADAPTER / name for name in ("account-wait.c", "account-voice.sh", "build.sh",
    "test_account_voice_wait.py", "experiments/account-wait.h", "experiments/account-wait-provenance.json")]
SOURCES.append(Path("tools/build_unified_account_wait.py"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(output, stock):
    output, stock = output.resolve(), stock.resolve(strict=True)
    if output.parent != (ROOT / "build").resolve() or output.exists():
        raise ValueError("output must be a new direct child of build/")
    if os.readlink("/proc/self/ns/net") == os.readlink("/proc/1/ns/net"):
        raise ValueError("run under unshare --net; this candidate must be built/tested offline")
    output.mkdir()
    commands = []
    before = {path.as_posix(): sha(ROOT / path) for path in SOURCES}
    voice_before = sha(ROOT / ADAPTER / "model-voice.c")
    report = dict(schema="lx06-unified-fixed-assets-candidate-v1", passed=False,
        actual_device=False, actual_audio=False, network_namespace_isolated=True,
        cloud_requests=0, new_audio_state_machine=False, source_sha256=before,
        integration_status="candidate only; final packer must import this mapping and verify packed bytes/nodes",
        keeper_error_codes_preserved={"event_ready": 0, "child_exited": 10, "argument_error": 64,
                                     "io_or_setup_error": 70, "term_or_int_handled": 130})

    def run(args, **kwargs):
        commands.append([str(arg) for arg in args])
        process = subprocess.run([str(arg) for arg in args], capture_output=True, text=True, **kwargs)
        index = len(commands)
        (output / f"command-{index:02d}.stdout").write_text(process.stdout)
        (output / f"command-{index:02d}.stderr").write_text(process.stderr)
        if process.returncode:
            raise RuntimeError(f"command failed {process.returncode}: {args[0]}\n{process.stderr[-6000:]}")
        return process.stdout

    try:
        for path in SOURCES:
            target = output / "src" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)
        src = output / "src" / ADAPTER
        legacy = Path(os.environ.get("LX06_LEGACY_LIB", "/mnt/c/root"))
        libraries = [legacy / name for name in ("sysarm-libc-2.25.so", "sysarm-libgcc_s.so.1")]
        report["link_libraries"] = {str(path): sha(path) for path in libraries}
        report["stock_runtime_libraries"] = {path: sha(stock / path) for path in
            ("lib/ld-linux-armhf.so.3", "lib/libc.so.6", "lib/libgcc_s.so.1")}
        binary = output / "rootfs" / FIRMWARE_PATH
        run(["bash", src / "build.sh", binary, "account-wait.c"])
        binary.chmod(0o755)
        if binary.read_bytes()[:20][18:20] != b"\x28\x00":
            raise ValueError("candidate is not an ARM ELF")
        symbols = run(["arm-linux-gnueabihf-readelf", "--dyn-syms", "-W", binary])
        dynamic = run(["arm-linux-gnueabihf-readelf", "-dW", binary])
        needed = re.findall(r"\(NEEDED\).*\[([^\]]+)\]", dynamic)
        if re.search(r"@GLIBC_2\.(?:2[6-9]|[3-9][0-9])\b", symbols):
            raise ValueError("helper requires a newer-than-stock glibc symbol")
        if not needed or set(needed) - {"libc.so.6", "libgcc_s.so.1"}:
            raise ValueError("standalone waiter gained an unexpected library dependency")
        (output / "dynsyms.txt").write_text(symbols)
        (output / "dynamic.txt").write_text(dynamic)
        report["needed_libraries"] = needed
        report["protocol"] = run(["qemu-arm-static", "-L", stock, binary, "--wait-protocol"]).strip()
        if report["protocol"] != "LX06WAIT/1":
            raise ValueError("actual production ARM helper protocol differs")
        # Verify this exact asset, including real 64/70/130 errors and resident
        # cleanup under host sh and the matching original BusyBox.
        run([sys.executable, src / "test_account_voice_wait.py", "--output", output / "stock-arm-tests",
             "--stock-root", stock, "--arm-helper", binary], timeout=90)
        tests = json.loads((output / "stock-arm-tests/report.json").read_text())
        if not tests["passed"] or tests["actual_stock_arm_helper"]["sha256"] != sha(binary):
            raise ValueError("exact stock ARM helper test identity differs")
        report["stock_arm_verification"] = dict(path="stock-arm-tests/report.json",
            sha256=sha(output / "stock-arm-tests/report.json"),
            tests_by_shell=tests["shells"], exact_asset_sha256=sha(binary))
        # A copied source tree can independently reproduce the final asset.
        rebuilt = output / "rebuild" / "account-wait"
        run(["bash", src / "build.sh", rebuilt, "account-wait.c"])
        if sha(rebuilt) != sha(binary):
            raise ValueError("independent same-source build changed the candidate ELF")
        report["independent_rebuild"] = dict(passed=True, sha256=sha(rebuilt))
        event = output / "ready.event"; event.write_text("fixture")
        for mode, args in [("protocol", ["--wait-protocol"]), ("event", ["--wait-event", event])]:
            trace = output / ("arm-" + mode + "-network.strace")
            run(["strace", "-f", "-qq", "-e", "trace=network", "-o", trace,
                 "qemu-arm-static", "-L", stock, binary, *args])
            if re.search(r"\bAF_INET6?\b", trace.read_text()):
                raise ValueError("native wait CLI attempted an Internet socket")
        event.unlink()
        report["native_cli_internet_socket_syscalls"] = 0
        report["products"] = {"account_wait": dict(path="/" + FIRMWARE_PATH,
            artifact_path="rootfs/" + FIRMWARE_PATH, bytes=binary.stat().st_size, sha256=sha(binary))}
        report["overlay_allowlist"] = [FIRMWARE_PATH]
        report["intended_file_metadata"] = {FIRMWARE_PATH: dict(mode="0755", uid=0, gid=0,
            nlink=1, symlink=False)}
        report["script_dependency"] = dict(source=(ADAPTER / "account-voice.sh").as_posix(),
            sha256=before[(ADAPTER / "account-voice.sh").as_posix()],
            default_path="/" + FIRMWARE_PATH, protocol="LX06WAIT/1", same_release_required=True)
        report["passed"] = True
    except Exception as error:
        report["failure"] = str(error)
        raise
    finally:
        report["source_unchanged"] = all(sha(ROOT / path) == digest for path, digest in before.items())
        report["legacy_voice_cli_unchanged"] = sha(ROOT / ADAPTER / "model-voice.c") == voice_before
        report["legacy_voice_source_sha256"] = voice_before
        report["passed"] &= report["source_unchanged"] and report["legacy_voice_cli_unchanged"]
        (output / "compile-commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        (output / "README.md").write_text("""# Unified resident wait firmware asset candidate

This is one explicit allowlisted asset, not a complete firmware or deployment.
Copy `rootfs/usr/lib/lx06/account-wait` to `/usr/lib/lx06/account-wait` only as
part of the same release as the pinned canonical account-voice.sh. Preserve
manifest path/hash/source identity and apply root:root 0755, one regular link,
in an ext4 packing tree; DrvFS chmod is not packed-node verification.

`build_ssh_base.sh` and the final rc24 image builder must import the candidate
mapping in manifest.json. No frozen rc24 staging was changed. Before publishing,
the final packer must verify the exact extracted ELF/hash/protocol and intended
metadata alongside the unified core, scripts and the full source closure.

The standalone ELF only invokes the accepted account-wait implementation.
It has no ASR/audio/account/lease/network initialization. Error exits 64/70/130
remain real. The keeper's generic unexpected-descendant policy is unchanged;
this candidate does not claim to solve an unexpected helper failure by hiding it.

Sources and compile commands are included. Independent rebuild matches the
recorded ELF. Actual ARM under stock glibc and original BusyBox is tested locally;
this does not establish speaker memory/latency/acoustic acceptance.
""")
        report["files"] = {path.relative_to(output).as_posix(): dict(bytes=path.stat().st_size, sha256=sha(path))
            for path in sorted(output.rglob("*")) if path.is_file() and path.name != "manifest.json"}
        (output / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("passed", "products", "stock_arm_verification", "legacy_voice_cli_unchanged")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--stock-root", required=True, type=Path)
    args = parser.parse_args()
    build(args.output, args.stock_root)
