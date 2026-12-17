"""Offline check of the LX06 38 MiB budget, block settings and packaged content."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

BLOCK = 128 * 1024
LIMIT = 38 * 1024 * 1024 - 2 * BLOCK


def validate_header(header, size):
    if len(header) < 96 or header[:4] != b"hsqs":
        raise ValueError("invalid SquashFS header")
    block, = struct.unpack_from("<I", header, 12)
    codec, block_log = struct.unpack_from("<HH", header, 20)
    used, = struct.unpack_from("<Q", header, 40)
    if codec != 4 or block != BLOCK or block_log != 17:
        raise ValueError("expected XZ with 128 KiB blocks")
    if not 96 <= used <= size <= LIMIT:
        raise ValueError("truncated or over-budget root filesystem")


def verify(stage):
    meta = json.loads((stage/"assembly.json").read_bytes())
    image = stage/"root.squashfs"
    size = image.stat().st_size
    with image.open("rb") as f:
        validate_header(f.read(96), size)
    if size != meta["rootfs_size"] or meta["rootfs_budget_bytes"] != LIMIT:
        raise ValueError("assembly geometry mismatch")
    ota = (stage/meta["ota_file"]).read_bytes()
    root = image.read_bytes()
    if (hashlib.sha256(ota).hexdigest() != meta["sha256"] or
            hashlib.sha256(root).hexdigest() != meta["rootfs_sha256"] or
            ota[4096+meta["kernel_size"]:] != root):
        raise ValueError("OTA payload mismatch")
    def get(name):
        return subprocess.check_output(["unsquashfs", "-processors", "2", "-cat", image, name])
    manifest = json.loads(get("usr/lib/lx06/wake-stack.json"))
    if manifest["version"] != meta["version"]:
        raise ValueError("wrong wake manifest version")
    for name, digest in manifest["files"].items():
        if hashlib.sha256(get(name)).hexdigest() != digest:
            raise ValueError(name)
    print("PASS", size, "headroom", LIMIT-size, "manifest files", len(manifest["files"]))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
