"""Build rc25.10 (V20261103.12-rc25.12) upgrade image: immutable rc24-upg-e2e root.squashfs + 5-file OTA delta.

rc25.10 = rc25.8 + webd wipe 修复：
  usr/sbin/lx06webd            webd rc25.10 (bad77282…)：
                               wipe 两层修复 —— 运行中 umount 走 lazy → ubidetach 失败 →
                               旧 ubi0 仍挂 → ubiattach EBUSY（rc25.7 首跑实测
                               data_ubiattach_failed）。改为：
                               (1) 文件级清空 /data + 回验为空（当前系统恒成功，
                                   busybox find 无 -delete，用 -exec rm -rf {} \\;）
                               (2) 深度格式化标记 /data/.lx06-deepwipe → 下次开机 boot
                                   脚本钩子做 NAND 级 erase/attach/mkvol
                               另：accept 响应 wipe 字段改字符串（前端 reply.wipe === '1' 契约）
  usr/lib/lx06/web/index.html  与 rc25.8 相同（:focus-visible 修复，base rc24 无此补丁）
  etc/init.d/boot              +LX06 深度格式化钩子（stock 挂载块之后）
  lx06-firmware-version        V20261103.12-rc25.12
  usr/lib/lx06/wake-stack.json version field + re-hashed changed entries

Everything else must be byte-identical (inventory diff enforced).
WSL Python only; never flashes, never touches shared DATA.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, '/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer/tools')
from build_rc20_images import inventory, run, sha, write_json  # noqa: E402

ROOT = Path('/mnt/c/Users/developer/lx04-reverse/kws/lx06-installer')
VERSION = 'V20261103.12-rc25.12'
BASE_IMAGE = ROOT / 'build/firmware-V20261101.1-rc24-upg-e2e/official-ssh/root.squashfs'
BASE_SHA = '55547894b6521e981fa43c3fab4331e154e9e191c0862a76fec5aecc33485aaf'
NEW_WEBD = Path('/tmp/lx06webd-rc2511')
NEW_WEBD_SHA = '09c1be237bd57ec8f9aefa6d32aede80d168d8e37485d7cc6d5be831eb10a0d5'  # full; rc25.11 webd
NEW_INDEX = ROOT / 'hooks/webd/index.html'
OUTPUT = ROOT / 'build/firmware-V20261103.12-rc25.12-upg-e2e'
ALLOWED_CHANGED = {'usr/sbin/lx06webd', 'usr/lib/lx06/web/index.html', 'etc/init.d/boot',
                   'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json'}

BOOT_ANCHOR = (
    "    ubiattach -p /dev/mtd6\n"
    "    mount -t ubifs /dev/ubi0_0 /data\n"
    "    if [ $? != 0 ]; then\n"
    "        echo Mount data partition is failed, so format it ...\n"
    "        ubidetach -p /dev/mtd6\n"
    "        flash_erase /dev/mtd6 0 0\n"
    "        ubiattach -p /dev/mtd6\n"
    "        ubimkvol -N data -m /dev/ubi0\n"
    "        mount -t ubifs /dev/ubi0_0 /data\n"
    "    fi\n"
)
BOOT_HOOK = (
    "    # LX06 deep wipe: webd 升级 wipe=1 时写 /data/.lx06-deepwipe（/data=ubifs，跨重启保留）。\n"
    "    # 此点无用户进程持 /data fd（boot 是首个服务），detach/erase/attach 必成 →\n"
    "    # NAND 级出厂清空。失败不影响开机：退回文件级已清状态（webd 侧已清并回验）。\n"
    "    if [ -f /data/.lx06-deepwipe ]; then\n"
    "        rm -f /data/.lx06-deepwipe\n"
    "        umount /data 2>/dev/null || umount -l /data 2>/dev/null\n"
    "        ubidetach -p /dev/mtd6 2>/dev/null\n"
    "        flash_erase /dev/mtd6 0 0\n"
    "        ubiattach -p /dev/mtd6\n"
    "        ubimkvol -N data -m /dev/ubi0\n"
    "        mount -t ubifs /dev/ubi0_0 /data\n"
    "    fi\n"
)

assert os.geteuid() == 0, 'root WSL filesystem is required for packed metadata'
assert sha(BASE_IMAGE) == BASE_SHA, 'rc24 base image changed'
assert NEW_WEBD.is_file() and NEW_WEBD.stat().st_size == 132664, 'rc25.10 webd missing/size'
assert sha(NEW_WEBD).startswith(NEW_WEBD_SHA), 'webd sha prefix mismatch: ' + sha(NEW_WEBD)
idx = NEW_INDEX.read_text()
assert ':focus-visible' in idx and 'outline: 2px solid #8fbbe6' in idx, 'index.html focus fix missing'
assert '设备正在升级，请等待…' in idx and '#upgradeModal .dialog-actions' in idx, 'index.html rc25.11 UI fixes missing'
assert 'setTimeout(() => { if (!statusTimer && !versionTimer) close(); }, 2500)' in idx, 'index.html rc25.12 auto-close missing'
assert 'const upModal = $("upgradeModal");' in idx, 'index.html rc25.12 login-page modal close missing'


def main():
    assert not OUTPUT.exists(), 'output exists; releases are immutable'
    OUTPUT.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='lx06-rc2512-image-') as tmp:
        tmp = Path(tmp)
        tree = tmp / 'root'
        run('unsquashfs', '-q', '-d', str(tree), str(BASE_IMAGE))
        before = inventory(tree)

        webd = tree / 'usr/sbin/lx06webd'
        shutil.copyfile(NEW_WEBD, webd)
        webd.chmod(before['usr/sbin/lx06webd']['mode'] & 0o7777)
        run('chown', '0:0', str(webd))

        index = tree / 'usr/lib/lx06/web/index.html'
        shutil.copyfile(NEW_INDEX, index)
        index.chmod(before['usr/lib/lx06/web/index.html']['mode'] & 0o7777)
        run('chown', '0:0', str(index))

        boot = tree / 'etc/init.d/boot'
        boot_txt = boot.read_text()
        assert boot_txt.count(BOOT_ANCHOR) == 1, \
            'boot anchor count=%d (want 1)' % boot_txt.count(BOOT_ANCHOR)
        boot.write_text(boot_txt.replace(BOOT_ANCHOR, BOOT_ANCHOR + BOOT_HOOK))
        boot.chmod(before['etc/init.d/boot']['mode'] & 0o7777)
        run('chown', '0:0', str(boot))

        (tree / 'lx06-firmware-version').write_text(VERSION + '\n')

        wake_path = tree / 'usr/lib/lx06/wake-stack.json'
        wake = json.loads(wake_path.read_text())
        old_version = wake['version']
        wake['version'] = VERSION
        for name in wake['files']:
            p = tree / name
            if p.is_file() and not p.is_symlink():
                wake['files'][name] = sha(p)
        write_json(wake_path, wake)

        after = inventory(tree)
        assert before.keys() == after.keys(), 'node set changed'
        added, removed = [], []
        changed = {n: after[n] for n in before if before[n] != after[n]}
        assert set(changed) <= ALLOWED_CHANGED, 'unexpected changed nodes: ' + str(set(changed) - ALLOWED_CHANGED)
        assert set(changed) == ALLOWED_CHANGED, 'allowed node not changed: ' + str(ALLOWED_CHANGED - set(changed))
        for name, record in changed.items():
            assert record['sha256'] != before[name]['sha256']
            assert {k: v for k, v in record.items() if k != 'sha256'} == \
                   {k: v for k, v in before[name].items() if k != 'sha256'}, name
        assert wake['files'].get('usr/sbin/lx06webd') == sha(tree / 'usr/sbin/lx06webd')
        assert wake['files'].get('usr/lib/lx06/web/index.html') == sha(tree / 'usr/lib/lx06/web/index.html')

        image = tmp / 'root.squashfs'
        run('mksquashfs', str(tree), str(image), '-noappend', '-comp', 'xz', '-b', '131072',
            '-tailends', '-no-xattrs', '-no-exports', '-all-root', '-processors', '2', '-no-progress')
        assert image.stat().st_size <= 41943040, 'image exceeds 40MiB system slot'
        verified = tmp / 'verified'
        run('unsquashfs', '-q', '-d', str(verified), str(image))
        assert inventory(verified) == after, 'packed node/metadata mismatch'
        packed_wake = json.loads((verified / 'usr/lib/lx06/wake-stack.json').read_text())
        assert all(sha(verified / n) == v for n, v in packed_wake['files'].items()), 'packed wake manifest mismatch'
        assert (verified / 'lx06-firmware-version').read_text() == VERSION + '\n'
        packed_boot = (verified / 'etc/init.d/boot').read_text()
        assert packed_boot.count('/data/.lx06-deepwipe') >= 2, 'packed boot hook missing'

        shutil.copyfile(image, OUTPUT / 'root.squashfs')
        audit = dict(version=VERSION, base_version='V20261101.1-rc24', base_sha256=BASE_SHA,
                     sha256=sha(OUTPUT / 'root.squashfs'), bytes=(OUTPUT / 'root.squashfs').stat().st_size,
                     changed_files={n: changed[n]['sha256'] for n in sorted(changed)},
                     added_files=added, removed_files=removed,
                     other_original_files_identical=True, file_modes_nodes_links_verified=True,
                     old_wake_version=old_version, flashed=False, acceptance_complete=False)
        write_json(OUTPUT / 'image-audit.json', audit)
        (OUTPUT / 'version.txt').write_text(VERSION + '\n')
        (OUTPUT / 'SHA256SUMS.txt').write_text(
            f'{sha(OUTPUT / "root.squashfs")}  {(OUTPUT / "root.squashfs").stat().st_size}  root.squashfs\n')
        (OUTPUT / 'SOURCE.txt').write_text(
            'rc25.12 (V20261103.12-rc25.12): UI fix only, webd binary identical to rc25.11 '
            '(09c1be23..., wipe /data marker + sync + NAND readback). index.html: '
            '(1) showLoginPage() now also closes the firmware-upgrade modal - it is a '
            'body-level sibling element that did not follow the adminPage hide, so after an '
            'upgrade reboot (session loss -> 401 -> login view) the open dialog covered the '
            'login box (user report 2026-11-03); '
            '(2) after upgrade success is confirmed by the version poll, the dialog '
            'auto-closes after 2.5s so the page returns to the admin page (wipe=0) or the '
            'login box (wipe=1) without manual dismissal. '
            'Carried over from rc25.11: button width alignment, "设备正在升级，请等待…" '
            'disconnection text, wasLost auto version polling. '
            'Actual node differences: image-audit.json.\n')
        print(json.dumps(audit, indent=1))


if __name__ == '__main__':
    main()
