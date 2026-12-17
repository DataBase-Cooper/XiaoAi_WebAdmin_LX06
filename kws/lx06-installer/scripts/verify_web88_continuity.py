"""Check the permanent Web88 and all USB manifests in a staged LX06 release.

Run under Linux/WSL with squashfs-tools, before promoting the release.
This checks packaging continuity, not hardware compatibility.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def verify(base):
    meta = json.loads((base / "打包校验.json").read_text(encoding="utf-8"))
    version = meta["version"]
    images = list((base / "固件升级包和脚本").glob("*.lx06ota"))
    require(len(images) == 1 and images[0].stem == version, "wrong OTA version/count")
    installer = base / ("LX06Installer-" + version)
    for flavor in ("official", "official-hooked", "official-ssh"):
        folder = installer / flavor
        path = folder / "root.squashfs"
        content = path.read_bytes()
        lines = (folder / "SHA256SUMS.txt").read_text(encoding="utf-8-sig").splitlines()
        rows = [s.split() for s in lines if s.split()[-1:] == [path.name]]
        require(rows == [[hashlib.sha256(content).hexdigest(), str(len(content)), path.name]],
                f"invalid USB manifest for {flavor}")
        if version != "V20261212-rc124":
            require(0 < len(content) <= (38 << 20) - 2 * (128 << 10),
                    f"{flavor} exceeds the 38 MiB margin")
        if int(version.rsplit("-rc", 1)[1]) >= 134:
            # SquashFS v4 little-endian superblock: block_size and compression.
            require(content[:4] == b"hsqs" and content[28:30] == b"\x04\x00" and
                    int.from_bytes(content[12:16], "little") == 131072 and
                    int.from_bytes(content[22:24], "little") == 17 and
                    int.from_bytes(content[20:22], "little") == 4,
                    f"{flavor} must use SquashFS v4 XZ with 128 KiB blocks")
    with images[0].open("rb") as f:
        f.seek(4096 + meta["ota"]["kernel_size"])
        require(f.read() == content, "different rootfs in USB and OTA")

    def extract(name):
        return subprocess.check_output(["unsquashfs", "-cat", str(path), name])

    require(extract("lx06-firmware-version").strip() == version.encode(), "wrong rootfs version")
    daemon = extract("usr/sbin/lx06webd")
    page = extract("usr/lib/lx06/web/index.html")
    for item in (b"board1_partition_layout_mismatch", b"board1_boot_clone_failed",
                 b"board1_data_preservation_required", b"board1_active_boot_unrecognized",
                 b"d9512cf190eea1935c41a0cda0d5d46e718a0936ff1f4132d10041272b09a38e",
                 b'"preserve_boot"', b'"layout"', b'"mtd_count"'):
        require(item in daemon, f"missing upgrade guard/diagnostics: {item!r}")
    for item in (b"rc124_package_required", b"/tmp/lx06-web88-rc124"):
        require(item not in daemon and item not in page, "temporary service in permanent firmware")
    require(b"preserve_boot" in page and "1 号板兼容升级".encode() in page, "missing Web88 UI")
    # An older Web88 can install on standard devices but will strand 321-block
    # board 1 systems on their next OTA. Check the packed image, not source.
    if int(version.rsplit("-rc", 1)[1]) >= 132:
        rc = int(version.rsplit("-rc", 1)[1])
        rev = 4 if rc >= 134 else 3 if rc >= 133 else 2
        if rev >= 4:
            marker = b"board1_partition_bounds_invalid"
            require(marker in daemon and marker in page, "missing partition range validation")
            boot = extract("etc/init.d/boot")
            require(b"lx06_data_num=" in boot and b"DATA mount failed; preserving partition" in boot,
                    "missing label-based board 1 DATA mount")
        require(f'"board1_layout_revision":{rev}'.encode() in daemon,
                "packed Web88 lacks the required board 1 layout checks")
        if rev >= 3:
            for marker in (b"board1_mtd_geometry_unverified", b"board1_bad_blocks_unverified",
                           b"board1_boot_usable_too_small"):
                require(marker in daemon and marker in page, f"missing board 1 guard: {marker!r}")
        require(all(label.encode() in page for label in ("系统槽原始字节","系统槽可用字节","分区校验版本")),
                "packed Web88 missing raw/usable slot diagnostics")
    # RC124 is the archived pre-fix image. Its successor must include
    # both service components, even when built by replacing only Web88.
    if version != "V20261212-rc124":
        suffix = version.split("-")[-1].encode()
        for marker in (suffix + b"_package_required", b"/tmp/lx06-web88-" + suffix):
            require(marker not in daemon and marker not in page, "migration service in permanent image")
        ota_dir = images[0].parent
        if meta.get("web88_migration", {}).get("delivery") == "firmware_only":
            expected = {images[0].name, "LX06-DouyinLogin.exe", meta["scripts_dir_name"]}
            require({p.name for p in ota_dir.iterdir()} == expected, "unexpected OTA contents")
            scripts = ota_dir / meta["scripts_dir_name"]
            require({p.name for p in scripts.iterdir()} == {s["name"] for s in meta["scripts"]}
                    and all(p.is_file() and p.suffix == ".sh" for p in scripts.iterdir()),
                    "unexpected companion scripts")
        else:
            helpers = list(ota_dir.glob("*/web88_compat.sh"))
            require(len(helpers) == 1 and helpers[0].read_bytes() in (ota_dir/"LX06-Upgrade.exe").read_bytes(),
                    "Windows and Web88 migration helpers differ")
        require(meta["script_version"] == version and all(x["script_version"] == version for x in meta["scripts"]),
                "script version drift")
        supervisor = extract("usr/lib/lx06/wakeword/kws-supervisor")
        watcher = extract("usr/lib/lx06/wakeword/watch-openwakeword.sh")
        for part in (supervisor, watcher, daemon):
            require(b"/tmp/mipns/mute" in part, "missing microphone mute check")
        require(b"KWS_MUTED" in supervisor and b"KWS_MUTED" in watcher,
                "incompatible microphone mute protocol")
        require(b"owwMuted" in page, "missing microphone mute status in Web88")
    print(version, "permanent Web88 and USB manifests PASS", hashlib.sha256(daemon).hexdigest())


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
