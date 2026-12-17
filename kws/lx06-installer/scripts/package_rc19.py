"""Build the rc19 local installer candidate from verified immutable rc1 inputs.

Run with Windows Python; Go must be installed. Never installs a driver, accesses
the speaker, uploads, or changes old release directories. Public export remains
a separate, secret-filtered export_github.py operation.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261031.1-rc19'
BASE_VERSION = 'V20261031.1-rc1'
GO = Path('C:/Program Files/Go/bin/go.exe')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def json_file(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf8', newline='\n')


def main():
    baseline = ROOT/'build/releases'/('LX06Installer-'+BASE_VERSION)
    release = baseline.parent/('LX06Installer-'+VERSION)
    archive = release.parent/(release.name+'.zip')
    assert not release.exists() and not archive.exists(), 'never overwrite a candidate'
    files = json.loads((baseline/'文件校验.json').read_text(encoding='utf8'))['files']
    # Check every input before constructing a new package. Never copy data/cache.
    for name, entry in files.items():
        path = baseline/name
        assert path.resolve().is_relative_to(baseline.resolve()), name
        assert not name.startswith('data/'), 'baseline must not include runtime state'
        assert sha(path) == entry['sha256'] and path.stat().st_size == entry['bytes'], name
    exe = ROOT/'build'/('LX06Installer-'+VERSION+'.exe')
    subprocess.run([str(GO), 'build', '-trimpath', '-ldflags',
                    '-H=windowsgui -X main.version='+VERSION+' -X main.buildDate=2026-10-31',
                    '-o', str(exe), '.'], cwd=ROOT, check=True)
    release.mkdir()
    for name in files:
        output = release/name
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(baseline/name, output)
    shutil.copy2(exe, release/'LX06Installer.exe')
    note = ROOT/'docs/rc19-windows-installer.md'
    for target in ('人工验收.md', '刷机软件更新说明.md', 'docs/rc19-windows-installer.md'):
        shutil.copy2(note, release/target)
    image_info = {}
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        path = release/flavor/'root.squashfs'
        assert sha(path) == files[flavor+'/root.squashfs']['sha256']
        image_info[flavor] = {'sha256': sha(path), 'bytes': path.stat().st_size,
                              'firmware_version': BASE_VERSION, 'rebuilt': False}
    metadata = {'installer_version': VERSION, 'firmware_baseline': BASE_VERSION,
                'rc_sequence': 'continuous across dates; next rc20', 'images': image_info,
                'flashed': False, 'acceptance_complete': False, 'published': False}
    json_file(release/'installer-release.json', metadata)
    (release/'README.txt').write_text(
        f'LX06 {VERSION} 个人完整版 · 本地候选\n\n'
        '完整解压后运行 LX06Installer.exe，不要单独移动 EXE。\n'
        '本版修复 Windows 驱动安装反馈、检测及刷机页面跳位。\n'
        f'音箱固件原样沿用 {BASE_VERSION}，固件内版本不变。\n'
        '真实 Win10/Win11 驱动安装与刷机待人工验收，详见人工验收.md。\n'
        '用户脚本按需经 Web88 上传，本个人包含私人配置，不可公开上传。\n'
        '未获新授权，不提交、推送或发布 GitHub。\n', encoding='utf8', newline='\n')
    (release/'GITHUB提交说明.md').write_text(f'''# {VERSION} · GitHub 更新交接

当前仅本地候选，**没有本次 GitHub 提交、推送、打标签、发布授权**。本目录是个人完整版，含私人脚本，禁止直接公开。RC 连续计数，下版 rc20；保留已有 rc1/rc18 标签和资产。

1. 源码：提交本轮 `driver_compat_windows.go`、`flash_driver.go`、`app.go`、`main.go`、`flash.go`、`web/index.html`、两个驱动测试、`tests/installer_layout.cjs`、`scripts/package_rc19.py` 和新增文档。以原开发目录和 `source-manifest.json` 全量比对，不能只提交 EXE。
2. 每版脚本：Git 保存 `scripts/examples/user-scripts/{VERSION}/` 的脱敏源码。本版与 rc1 相同。不得提交此目录中的真实 `用户脚本/`、API Key、小智私人地址或门控资料。
3. 文档：中英文 README、CHANGELOG、AGENTS、AI_HANDOFF、DEVELOPMENT、TESTING、OFFICIAL_IMAGES、SOURCE_FILES、本版审计、`source-manifest.json`、`releases/release-{VERSION}.json`。说明模拟通过与实机未验的区别。
4. 获得发布授权后才提交/推送：使用 `scripts/export_github.py --project <Git项目> --artifacts <全新公开目录> --version {VERSION} --resume`。检查新增文件及清单，不覆盖已有 ZIP/标签。公开安装器必须完整包含 EXE、elevhelper、flash-tool 全套驱动/工具、tools、两个镜像和元数据、说明及校验文件；用户脚本和 data 不进入公开 ZIP。
5. Release 资产：完整 `LX06Installer-{VERSION}-GitHub.zip`、补充 `LX06Firmware-{VERSION}-GitHub.zip`、SHA256SUMS.txt 及说明。运行 `tools/audit_public_release.py` 扫描源码、ZIP 和解包固件，并逐文件核对清单；禁止上传本个人 ZIP。

本版仅 Windows 安装器改动。三种固件镜像及元数据原字节沿用 {BASE_VERSION}；`installer-release.json` 记录边界，不把 firmware.json 改成 rc19 冒充新镜像。DATA 布局、音箱音频和唤醒未改。真实跨电脑安装、策略阻止和实际刷机仍需验收。
''', encoding='utf8', newline='\n')
    # Companion scripts and vendor inputs must retain their exact input bytes.
    for name, entry in files.items():
        if name.startswith(('用户脚本/', 'flash-tool/', 'tools/', 'official/', 'official-ssh/', 'official-hooked/')) or name == 'elevhelper.exe':
            assert sha(release/name) == entry['sha256'], name
    indexed = {p.relative_to(release).as_posix(): {'sha256': sha(p), 'bytes': p.stat().st_size}
               for p in sorted(release.rglob('*')) if p.is_file() and p.name != '文件校验.json'}
    json_file(release/'文件校验.json', {'version': VERSION, 'firmware_version': BASE_VERSION,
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
