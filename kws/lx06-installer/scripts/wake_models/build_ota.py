#!/usr/bin/env python3
"""Build DATA-model firmware using the verified rc138 base. Web88 reads /lx06-firmware-version."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
import struct
from pathlib import Path

INSTALLER_ROOT = Path.cwd()
PRIOR = "V20261214-rc138"
VERSION = os.environ.get("LX06_FW_VERSION", "V20261215-rc143")
ROOTFS_BUDGET_BYTES = 38 * 1024 * 1024 - 2 * 128 * 1024
BASE_OTA = INSTALLER_ROOT / "build/rc138-release" / (PRIOR+".lx06ota")
STAGE = INSTALLER_ROOT / os.environ.get("LX06_MODEL_STAGE", "build/model-lite")
EXP_ADD_WB_SHA = "e5a0bb8083ecae2f73eb97dd6c34c4e4c8752781245d5f203861bcc42d6c7882"

sys.path[:0] = [str(INSTALLER_ROOT / "scripts"), str(INSTALLER_ROOT / "scripts/ota")]
from online_upgrade_package import build, verify


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_system_image(path: Path) -> None:
    """Validate the actual little-endian SquashFS superblock and padded slot usage."""
    size = path.stat().st_size
    if not 96 <= size <= ROOTFS_BUDGET_BYTES:
        raise ValueError(f"Invalid LX06 system image size: {size}")
    with path.open("rb") as stream:
        header = stream.read(96)
    magic, block, compression, log2, major, minor, used = struct.unpack_from(
        "<4s8xI4xHH4xHH8xQ", header
    )
    if (magic, block, compression, log2, major, minor) != (b"hsqs", 131072, 4, 17, 4, 0):
        raise ValueError("LX06 requires SquashFS 4.0, XZ, 128 KiB blocks")
    if not 96 <= used <= size:
        raise ValueError("SquashFS byte count exceeds the available image")


def extract_ota(ota_path: Path, kernel_out: Path, rootfs_out: Path) -> dict:
    info = verify(ota_path)
    ksize = int(info["kernel_size"]); rsize = int(info["rootfs_size"])
    with ota_path.open("rb") as f:
        f.seek(4096)
        kernel_out.write_bytes(f.read(ksize))
        rootfs_out.write_bytes(f.read(rsize))
    assert sha(kernel_out) == info["kernel_sha256"]
    assert sha(rootfs_out) == info["rootfs_sha256"]
    return info


def listing(image: Path) -> dict:
    text = subprocess.check_output(["unsquashfs", "-ll", str(image)], text=True, errors="replace")
    rows = {}
    for line in text.splitlines():
        marker = "squashfs-root/"
        at = line.find(marker)
        if at >= 0:
            rows[line[at + len(marker):]] = line[:at].rstrip()
    return rows


def main():
    assert BASE_OTA.is_file(), f"Missing baseline OTA: {BASE_OTA}"
    STAGE.mkdir(parents=True, exist_ok=True)

    replacements = {"usr/sbin/lx06webd": (STAGE / "webd.arm", 0o755), "usr/lib/lx06/web/index.html": (STAGE / "index.html",0o644)}
    if int(VERSION.rsplit("-rc",1)[1])>=159:
        replacements["usr/bin/lx06-keeper"]=(STAGE/"lx06-keeper",0o755)
    if int(VERSION.rsplit("-rc",1)[1])>=149:
        replacements["usr/lib/lx06/xiaoai/official-router"]=(STAGE/"official-router",0o755)
    replacements["usr/lib/lx06/wakeword/openwakeword-detect"]=(STAGE/"openwakeword-detect",0o755)
    replacements["usr/lib/lx06/wake-market.sh"]=(INSTALLER_ROOT/"hooks/wakeword/wake-market.sh",0o755)
    replacements["usr/lib/lx06/wake-training.sh"]=(INSTALLER_ROOT/"hooks/wakeword/wake-training.sh",0o755)
    replacements["usr/lib/lx06/wakeword/watch-openwakeword.sh"]=(INSTALLER_ROOT/"hooks/wakeword/watch-openwakeword.sh",0o755)
    removed=["usr/lib/lx06/wakeword/"+name for name in ("weights.bin","additional-weights.bin")]
    for rel, (src_file, _) in replacements.items():
        assert src_file.is_file(), f"Missing staged file: {src_file}"
        print(f"  stage {rel:42s} <- {src_file.name} ({src_file.stat().st_size:,} B, sha={sha(src_file)[:16]})", flush=True)

    with tempfile.TemporaryDirectory(prefix="lx06-rc114-rebuild-") as tmp:
        work = Path(tmp)
        kernel, original, root, packed = (work / n for n in ("kernel", "old.sqfs", "root", "new.sqfs"))
        header = extract_ota(BASE_OTA, kernel, original)
        assert header["version"] == PRIOR
        assert sha(BASE_OTA) == "27ed45e5f635c6c26ce541cf0db423cbcfa741d15f45dd3cbe2cc6a13e339078"

        exclude = work / "exclude-dev.txt"
        exclude.write_text("dev\n", encoding="ascii")
        subprocess.run(
            ["unsquashfs", "-q", "-no-progress", "-exclude-file", str(exclude), "-d", str(root), str(original)],
            check=True,
        )

        for rel, (src_file, mode) in replacements.items():
            dst = root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src_file, dst)
            os.chmod(dst, mode)

        # Check that demos and learned weights live exclusively in the market package.
        html_text = (root / "usr/lib/lx06/web/index.html").read_text(encoding="utf-8")
        assert "owwTraining" not in html_text and "恢复 0.60" in html_text and "0.46" not in html_text
        assert "fonts.googleapis.com" not in html_text and '"版本号 "' in html_text
        assert "owwExamples" not in html_text and "?download" in html_text
        assert "正在核验小米账户授权…" in html_text and "marketRequired=5" in html_text
        webd_bytes = (root / "usr/sbin/lx06webd").read_bytes()
        assert all(marker in webd_bytes for marker in
                   (b"oww-mlp2", b"download\0", b"remove\0", b"pair-v1.selected")), (
            "Web88 lacks DATA model support. Build with scripts/wake_models/build_webd.py")
        assert "该功能暂不可用。".encode() in webd_bytes
        assert (root/"usr/lib/lx06/wake-market.sh").read_bytes() in webd_bytes
        assert (root/"usr/lib/lx06/wake-training.sh").read_bytes() in webd_bytes
        assert b"owwTraining" not in webd_bytes and b"/api/wakeword/training-sample" not in webd_bytes
        assert b"/api/wakeword/log/report" in webd_bytes and VERSION.encode() in webd_bytes and b"board1_partition_layout_mismatch" in webd_bytes and b"board1_boot_clone_failed" in webd_bytes
        assert "并发运行脚本已达上限".encode("utf-8") in webd_bytes
        assert sha(root / "usr/lib/lx06/wakeword/additional-weights.bin") == EXP_ADD_WB_SHA
        for rel in removed: (root/rel).unlink()
        assert (root / "usr/lib/lx06/chrome-fetch").is_file()

        # Update native-audio.sha256 for tracked files that changed
        hash_manifest = root / "usr/lib/lx06/native-audio.sha256"
        prior_audio_digest = sha(hash_manifest)
        new_lines = []
        for line in hash_manifest.read_text(encoding="ascii").splitlines():
            m = re.fullmatch(r"([0-9a-f]{64})  /([a-zA-Z0-9_./-]+)", line)
            assert m, f"Bad manifest line: {line}"
            old_h, rel = m.groups()
            actual_h = sha(root / rel)
            if rel in replacements:
                new_lines.append(f"{actual_h}  /{rel}")
            else:
                assert actual_h == old_h, f"Unexpected mismatch in {rel}"
                new_lines.append(line)
        hash_manifest.write_text("\n".join(new_lines) + "\n", encoding="ascii", newline="\n")
        os.chmod(hash_manifest, 0o644)

        (root / "lx06-firmware-version").write_text(VERSION + "\n", encoding="ascii", newline="\n")
        os.chmod(root / "lx06-firmware-version", 0o644)

        wake_manifest_path = root / "usr/lib/lx06/wake-stack.json"
        wake_manifest = json.loads(wake_manifest_path.read_bytes())
        wake_manifest["version"] = VERSION
        files_map = wake_manifest.setdefault("files", {})
        for rel in removed: files_map.pop(rel,None)
        for name, recorded in list(files_map.items()):
            item = root / name
            if item.is_file() and not item.is_symlink():
                actual = sha(item)
                if name == "usr/lib/lx06/native-audio.sha256":
                    assert recorded == prior_audio_digest
                    files_map[name] = actual
                elif name in replacements:
                    files_map[name] = actual
                else:
                    assert actual == recorded, f"wake-stack.json unexpected mismatch for {name}"
        for rel in replacements:
            files_map[rel] = sha(root / rel)
        wake_manifest_path.write_text(json.dumps(wake_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        os.chmod(wake_manifest_path, 0o644)

        subprocess.run(
            [
                "mksquashfs", str(root), str(packed), "-noappend", "-comp", "xz", "-b", "131072",
                "-Xbcj", "arm,armthumb", "-tailends", "-no-xattrs", "-no-exports", "-all-root",
                "-no-progress", "-processors", "4", "-p", "dev d 755 0 0", "-p", "dev/console c 600 0 0 5 1",
            ],
            check=True,
        )
        sq_size = packed.stat().st_size
        print(f"Packed root.squashfs: {sq_size:,} B (headroom {ROOTFS_BUDGET_BYTES - sq_size:,} B)", flush=True)
        verify_system_image(packed)

        final = listing(packed)
        assert final["dev/console"].startswith("crw-------") and "5," in final["dev/console"]
        for rel in ("usr/lib/lx06/chrome-fetch", "usr/lib/lx06/wakeword/openwakeword-detect", "usr/sbin/lx06webd", "usr/bin/lx06-keeper", "usr/lib/lx06/xiaoai/official-router"):
            assert final[rel].startswith("-rwxr-xr-x"), f"Bad perm on {rel}: {final[rel]}"

        out_sqfs = STAGE / "root.squashfs"
        out_ota = STAGE / f"{VERSION}.lx06ota"
        shutil.copyfile(packed, out_sqfs)
        build(kernel, packed, VERSION, out_ota)
        result = verify(out_ota)
        assert result["version"] == VERSION

        # Independent post-pack OTA extraction audit
        v_k, v_r, v_root = work / "vk", work / "vr.sqfs", work / "vroot"
        extract_ota(out_ota, v_k, v_r)
        verify_system_image(v_r)
        if sha(v_r) != sha(out_sqfs):
            raise ValueError("OTA rootfs differs from the staged system image")
        subprocess.run(["unsquashfs", "-q", "-no-progress", "-exclude-file", str(exclude), "-d", str(v_root), str(v_r)], check=True)
        assert (v_root / "lx06-firmware-version").read_text().strip() == VERSION
        assert all(not (v_root/rel).exists() for rel in removed)
        for rel, (src_file, _) in replacements.items():
            assert sha(v_root / rel) == sha(src_file), f"Post-pack mismatch: {rel}"
        v_html = (v_root / "usr/lib/lx06/web/index.html").read_text(encoding="utf-8")
        assert "owwExamples" not in v_html and "?download" in v_html
        na_lines = [l.strip() for l in (v_root / "usr/lib/lx06/native-audio.sha256").read_text().splitlines() if l.strip()]
        assert json.loads((v_root / "usr/lib/lx06/wake-stack.json").read_text())["files"]["usr/lib/lx06/native-audio.sha256"] == sha(v_root / "usr/lib/lx06/native-audio.sha256")
        assert len(na_lines) == 18
        for l in na_lines:
            wh, rel = l.split(None, 1)
            assert sha(v_root / rel.lstrip("/")) == wh, f"Post-pack native-audio mismatch: {rel}"
        print("POST-PACK OTA EXTRACTION AUDIT: 100% PASS (Web88 + DATA models + 18/18 native-audio.sha256)!", flush=True)

        assembly = {
            "version": VERSION,
            "base_version": PRIOR,
            "ota_file": out_ota.name,
            "sha256": sha(out_ota),
            "bytes": out_ota.stat().st_size,
            "kernel_size": int(result["kernel_size"]),
            "kernel_sha256": result["kernel_sha256"],
            "rootfs_size": int(result["rootfs_size"]),
            "rootfs_sha256": result["rootfs_sha256"],
            "rootfs_budget_bytes": ROOTFS_BUDGET_BYTES,
            "rootfs_headroom_bytes": ROOTFS_BUDGET_BYTES - sq_size,
            "updated_files": {
                "lx06-firmware-version": sha(root / "lx06-firmware-version"),
                "usr/lib/lx06/wake-stack.json": sha(wake_manifest_path),
                **{rel: sha(root / rel) for rel in sorted(replacements)},
            },
        }
        (STAGE / "assembly.json").write_text(json.dumps(assembly, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps(assembly, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
