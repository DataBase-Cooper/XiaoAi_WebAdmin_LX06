"""Create the complete rc20 local candidate; no driver/device/upload operations.

Prerequisite: tools/build_rc20_images.py with WSL Python. The rc19 directory is
an immutable input; only its manifest-listed files are copied, never runtime data.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import zipfile

from package_rc19 import ROOT, GO, sha, json_file

VERSION = 'V20261031.1-rc20'
BASE_VERSION = 'V20261031.1-rc19'


def main():
    baseline = ROOT/'build/releases'/('LX06Installer-'+BASE_VERSION)
    release = baseline.parent/('LX06Installer-'+VERSION)
    archive = release.parent/(release.name+'.zip')
    images = ROOT/'build'/('firmware-'+VERSION)
    assert not release.exists() and not archive.exists(), 'never overwrite an existing candidate'
    files = json.loads((baseline/'文件校验.json').read_text(encoding='utf8'))['files']
    for name, entry in files.items():
        path = baseline/name
        assert path.resolve().is_relative_to(baseline.resolve())
        assert not name.startswith('data/'), 'never copy runtime state'
        assert sha(path) == entry['sha256'] and path.stat().st_size == entry['bytes'], name
    image_info = {}
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        image = images/flavor/'root.squashfs'
        meta = json.loads((images/flavor/'firmware.json').read_text(encoding='utf8'))
        audit = json.loads((images/flavor/'image-audit.json').read_text(encoding='utf8'))
        assert meta['version'] == VERSION and meta['sha256'] == sha(image) == audit['sha256']
        assert audit['base_sha256'] == files[flavor+'/root.squashfs']['sha256']
        if flavor == 'official-ssh':
            assert meta['internal_web_version'] == VERSION
            assert set(audit['changed_files']) == {'usr/sbin/lx06webd', 'usr/lib/lx06/script-settings', 'usr/lib/lx06/web/index.html', 'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json'}
            assert audit['file_modes_nodes_links_verified'] and audit['other_original_files_identical']
        else:
            assert not audit['changed_files'] and sha(image) == files[flavor+'/root.squashfs']['sha256']
        image_info[flavor] = {'sha256': sha(image), 'bytes': image.stat().st_size,
                              'changed_files': sorted(audit['changed_files']), 'package_version': VERSION}
    exe = ROOT/'build'/('LX06Installer-'+VERSION+'.exe')
    subprocess.run([str(GO), 'build', '-trimpath', '-ldflags',
                    '-H=windowsgui -X main.version='+VERSION+' -X main.buildDate=2026-10-31',
                    '-o', str(exe), '.'], cwd=ROOT, check=True)
    assert subprocess.check_output([str(exe), '-version'], text=True).strip() == VERSION
    release.mkdir()
    for name in files:
        output = release/name
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(baseline/name, output)
    shutil.copy2(exe, release/'LX06Installer.exe')
    for flavor in image_info:
        for p in (images/flavor).iterdir():
            if p.is_file():
                shutil.copy2(p, release/flavor/p.name)
    note = ROOT/'docs/rc20-data-wipe-version.md'
    for name in ('人工验收.md', '刷机软件更新说明.md', 'docs/rc20-data-wipe-version.md'):
        shutil.copy2(note, release/name)
    shutil.copy2(images/'extension-verification.json', release/'docs/rc20-extension-verification.json')
    metadata = {'installer_version': VERSION, 'firmware_version': VERSION,
                'base_installer_version': BASE_VERSION, 'images': image_info,
                'rc_sequence': 'continuous across dates; next rc21',
                'flashed': False, 'acceptance_complete': False, 'published': False}
    json_file(release/'installer-release.json', metadata)
    (release/'README.txt').write_text(
        f'LX06 {VERSION} 个人完整版 · 本地候选\n\n'
        '完整解压后运行 LX06Installer.exe，保留全部驱动、工具、镜像目录。\n'
        '本版修复 DATA/cache 结果混淆及新脚本扩展按钮缺失，增强固件版本同步 rc20。\n'
        '官方固件镜像字节未改，增强镜像更新扩展管理/配置/页面及版本清单，语音/唤醒程序和用户脚本未改。\n'
        '刷后刷新 Web88，底部应显示 V20261031.1-rc20；真实刷机验收见人工验收.md。\n'
        '此个人包包含私人脚本，禁止公开上传。没有本次 GitHub 提交或发布授权。\n', encoding='utf8', newline='\n')
    (release/'GITHUB提交说明.md').write_text(f'''# {VERSION} · GitHub 更新交接

本版仅本地候选，未获提交、推送、打标签或发布授权。RC 连续递增，下版 rc21；保留 rc19、rc1 和其他既有标签/资产。

1. Git 源码必须包含 rc19 尚未提交的驱动/布局修复，以及本轮 `flash_wipe.go`、`flash_wipe_test.go`、`flash.go`、`app.go`、`web/index.html`、`tests/installer_layout.cjs`、`tools/build_rc20_images.py`、`scripts/package_rc20.py` 和文档。不能只提交 EXE。
2. 每版脚本源码位于 `scripts/examples/user-scripts/{VERSION}/`，与 rc19 相同，仅占位符配置。中英文 README、AGENTS、CHANGELOG、AI_HANDOFF、DEVELOPMENT、TESTING、OFFICIAL_IMAGES、SOURCE_FILES、source-manifest.json 和 releases/release-{VERSION}.json 一并核对。
3. 个人包的 `用户脚本/`、个人 ZIP、data、日志、账号凭据、豆包 Key、小智私人地址和门控资料禁止公开。使用 `scripts/export_github.py --project <Git项目> --artifacts <全新公开目录> --version {VERSION} --resume` 生成脱敏源码和公开完整 ZIP。
4. 获得新授权后才提交/推送并创建新 Release。必须上传完整 `LX06Installer-{VERSION}-GitHub.zip`、补充 `LX06Firmware-{VERSION}-GitHub.zip`、SHA256SUMS.txt 和说明，不能只上传 EXE。完整包必须含 elevhelper、全部 flash-tool/驱动、tools、两份镜像及 metadata、校验清单和本交接说明。
5. 运行 `tools/audit_public_release.py` 扫描源码、所有 ZIP 成员和解包镜像；逐项核对 source-manifest、ZIP 成员 SHA256 与 Release 资产 SHA256。增强镜像只允许 webd、script-settings、Web HTML 和两个版本/清单文件变化，MFCC、官方音频及语音客户端保持原哈希。必须核对实际打包 ARM 二进制的脚本声明/配置读取验证，不能只跑源码解析器。

本轮修复 DATA 确认与附加 cache 提示混淆，并同步增强固件内版本到 rc20。此前 rc19 的内部版本其实为 rc18，详见 docs/rc20-data-wipe-version.md 的更正。未自动刷机或擦除设备；人工刷机、首次配网和真实 DATA 清空仍待用户验收。
''', encoding='utf8', newline='\n')
    for name, entry in files.items():
        if name.startswith(('用户脚本/', 'flash-tool/', 'tools/')) or name == 'elevhelper.exe':
            assert sha(release/name) == entry['sha256'], name
    indexed = {p.relative_to(release).as_posix(): {'sha256': sha(p), 'bytes': p.stat().st_size}
               for p in sorted(release.rglob('*')) if p.is_file() and p.name != '文件校验.json'}
    json_file(release/'文件校验.json', {'version': VERSION, 'firmware_version': VERSION,
              'user_scripts_included': True, 'acceptance_complete': False, 'files': indexed})
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in [*indexed, '文件校验.json']:
            z.write(release/name, name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist()) == set(indexed)|{'文件校验.json'}
        for name, entry in indexed.items():
            with z.open(name) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == entry['sha256'], name
    report = {**metadata, 'installer': {'name': archive.name, 'sha256': sha(archive),
               'bytes': archive.stat().st_size, 'members_verified': len(indexed)+1}}
    json_file(ROOT/'build'/('package-'+VERSION+'-verification.json'), report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
