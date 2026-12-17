"""Run selected RC45 management components against the verified OH2P userspace."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


OH2P_ROOTFS = "95e1238dd41d28c84b7d1f31b80e29f6368341ee78551f5b51fd6c0c290d8853"
RC45_ROOTFS = "52551413a67fd39f095bdfb27fae5745f0569fb306e9060f771a059d3e5c8a56"
SCRIPTS = {
    "chatgpt_account.sh", "deepseek_account.sh", "doubao_watch.sh", "grok_account.sh",
    "mcp_task_watch.sh", "mijia_mcp.sh", "open-door.sh", "xz_watch.sh",
}


def file_sha256(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def unpack(image, target):
    subprocess.run(
        ["unsquashfs", "-q", "-no-progress", "-d", str(target), str(image)],
        check=True,
    )


def verify(stock, rc45, scripts):
    if file_sha256(stock) != OH2P_ROOTFS:
        raise ValueError("stock rootfs must come from the inspected OH2P 1.62.2 OTA")
    if file_sha256(rc45) != RC45_ROOTFS:
        raise ValueError("RC45 enhanced rootfs identity mismatch")
    if {path.name for path in scripts.glob("*.sh")} != SCRIPTS:
        raise ValueError("expected the complete RC45 eight-script set")

    emulator = shutil.which("qemu-arm-static")
    if not emulator:
        raise RuntimeError("qemu-arm-static is required")
    with tempfile.TemporaryDirectory(prefix="oh2p-qemu-") as temporary:
        root = Path(temporary)
        oh2p, lx06 = root / "stock", root / "rc45"
        unpack(stock, oh2p)
        unpack(rc45, lx06)
        shutil.copy2(emulator, oh2p / "qemu-arm-static")
        for relative in ("usr/sbin/lx06webd", "usr/lib/lx06/script-settings"):
            path = oh2p / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(lx06 / relative, path)
        (oh2p / "data/lx06").mkdir(parents=True, exist_ok=True)
        input_folder = oh2p / "tmp/oh2p-fixtures"
        input_folder.mkdir(parents=True)
        results = {}
        prefix = ["unshare", "--net", "chroot", str(oh2p), "/qemu-arm-static"]

        def inside(*args, **options):
            return subprocess.check_output(prefix + list(args), text=True, timeout=15, **options)

        for name in sorted(SCRIPTS):
            fixture = input_folder / name
            shutil.copyfile(scripts / name, fixture)
            fixture.chmod(0o600)
            subprocess.run(["sh", "-n", str(fixture)], check=True)
            if name == "mijia_mcp.sh":
                if b"\n# LX06-HOME-MCP: 1\n" not in fixture.read_bytes():
                    raise ValueError("Mi Home provider marker not found")
                results[name] = "shell syntax and provider marker"
                continue
            path = "/tmp/oh2p-fixtures/" + name
            info = json.loads(inside("/usr/sbin/lx06webd", "--check-extension", path))
            if not info["ok"] or not info["declared"]:
                raise ValueError(f"Web parser rejected {name}")
            results[name] = "loaded ARM extension parser"

        settings = "/usr/lib/lx06/script-settings"
        xz = "/tmp/oh2p-fixtures/xz_watch.sh"
        shown = json.loads(inside(settings, "show", xz))["values"]
        if (shown["XZ_BARGE_ANY"], shown["XZ_BARGE_RMS"]) != ("0", "1400"):
            raise ValueError("unexpected Xiaozhi defaults")
        match = re.search(rb"(?m)^# LX06-EXTENSION-BEGIN\n# (.+)\n# LX06-EXTENSION-END$",
                          (input_folder / "xz_watch.sh").read_bytes())
        fields = next(action["fields"] for action in json.loads(match[1])["actions"]
                      if action["id"] == "save")
        values = {field: shown.get(field, "") for field in fields}
        values.update(XZ_BARGE_ANY="1", XZ_BARGE_RMS="2040")
        inside(settings, "save", xz, input=json.dumps({"action": "save", "values": values}))
        exported = inside(settings, "run", xz, "/qemu-arm-static", "/bin/busybox", "env")
        if not {"XZ_BARGE_ANY=1", "XZ_BARGE_RMS=2040"} <= set(exported.splitlines()):
            raise ValueError("ARM settings did not propagate saved values")
        return {"model": "OH2P", "stock_rom": "1.62.2", "qemu_script_checks": results,
                "xiaozhi_settings_save_and_export": True, "hardware_tested": False,
                "usb_write_ready": False, "online_write_ready": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock_rootfs", type=Path)
    parser.add_argument("rc45_rootfs", type=Path)
    parser.add_argument("scripts", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.stock_rootfs, args.rc45_rootfs, args.scripts), indent=2))
