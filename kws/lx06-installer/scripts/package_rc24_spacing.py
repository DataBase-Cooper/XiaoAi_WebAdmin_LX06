"""Build a complete private rc24 installer from the frozen rc23 package.

Requires tools/build_rc24_spacing.py to have produced and audited the image
bundle. This lane is limited to the extension-step CSS spacing update.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261101.1-rc24'
BASE_VERSION = 'V20261031.1-rc23'
GO = Path('C:/Program Files/Go/bin/go.exe')
BASE = ROOT / 'build/releases' / ('LX06Installer-' + BASE_VERSION)
IMAGES = ROOT / 'build' / ('firmware-' + VERSION + '-spacing')
RELEASE = ROOT / 'build/releases' / ('LX06Installer-' + VERSION)
ARCHIVE = RELEASE.parent / (RELEASE.name + '.zip')
EXE = ROOT / 'build' / ('LX06Installer-' + VERSION + '.exe')
REPORT = ROOT / 'build' / ('package-' + VERSION + '-verification.json')
NOTE = ROOT / 'docs/rc24-spacing-release.md'


def sha(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path: Path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n',
                    encoding='utf8', newline='\n')


def main():
    assert BASE.is_dir() and not any(p.exists() for p in (RELEASE, ARCHIVE, EXE, REPORT)), \
        'preserve previous releases and partial outputs'
    assert IMAGES.is_dir() and NOTE.is_file() and GO.is_file()
    base_index = json.loads((BASE / '文件校验.json').read_text(encoding='utf8'))
    assert base_index['version'] == BASE_VERSION
    for name, entry in base_index['files'].items():
        path = BASE / name
        assert path.is_file() and path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], name

    image_index = json.loads((IMAGES / 'image-index.json').read_text(encoding='utf8'))
    assert image_index['version'] == VERSION and image_index['audio_experiments_included'] is False
    for name, entry in image_index['files'].items():
        path = IMAGES / name
        assert path.is_file() and path.stat().st_size == entry['bytes'] and sha(path) == entry['sha256'], name
    for flavor in ('official', 'official-hooked'):
        assert sha(IMAGES / flavor / 'root.squashfs') == \
               sha(BASE / flavor / 'root.squashfs'), flavor
    audit = json.loads((IMAGES / 'official-ssh/image-audit.json').read_text(encoding='utf8'))
    assert set(audit['changed_files']) == {'usr/sbin/lx06webd',
        'usr/lib/lx06/web/index.html', 'lx06-firmware-version',
        'usr/lib/lx06/wake-stack.json'}
    assert audit['experimental_audio_included'] is False

    subprocess.run([str(GO), 'build', '-trimpath', '-ldflags',
        '-H=windowsgui -X main.version=' + VERSION + ' -X main.buildDate=2026-11-01',
        '-o', str(EXE), '.'], cwd=ROOT, check=True)
    assert subprocess.check_output([str(EXE), '-version'], text=True, timeout=15).strip() == VERSION

    shutil.copytree(BASE, RELEASE)
    shutil.copy2(EXE, RELEASE / 'LX06Installer.exe')
    for flavor in ('official', 'official-ssh', 'official-hooked'):
        destination = RELEASE / flavor
        for path in (IMAGES / flavor).iterdir():
            if path.is_file():
                shutil.copy2(path, destination / path.name)
    shutil.copy2(NOTE, RELEASE / 'docs/rc24-spacing-release.md')
    shutil.copy2(NOTE, RELEASE / '人工验收.md')
    shutil.copy2(NOTE, RELEASE / '刷机软件更新说明.md')

    scripts = sorted(path.name for path in (RELEASE / '用户脚本').glob('*.sh'))
    assert scripts == sorted(['chatgpt_account.sh', 'deepseek_account.sh', 'door_open.sh',
                              'doubao_watch.sh', 'grok_account.sh', 'xz_watch.sh'])
    metadata = {'installer_version': VERSION, 'firmware_version': VERSION,
        'base_installer_version': BASE_VERSION,
        'scope': 'frozen rc23 plus 16px extension-step top spacing only',
        'images': {flavor: {'sha256': sha(IMAGES / flavor / 'root.squashfs'),
                            'bytes': (IMAGES / flavor / 'root.squashfs').stat().st_size,
                            'firmware_version': (IMAGES / flavor / 'version.txt').read_text().strip()}
                   for flavor in ('official', 'official-ssh', 'official-hooked')},
        'experimental_audio_included': False, 'phone_audio_bridge_included': False,
        'private_user_scripts_included': True, 'flashed': False,
        'acceptance_complete': False, 'published': False}
    write_json(RELEASE / 'installer-release.json', metadata)
    (RELEASE / 'README.txt').write_text(
        f'LX06 {VERSION} 个人完整版\n\n'
        '完整解压后运行 LX06Installer.exe，保留驱动、工具和三种镜像目录。\n'
        '本版继承冻结 rc23，仅增加脚本扩展步骤与标题之间的 16px 间距。\n'
        '唤醒、多词 MFCC、校准、官方功能和所有音频运行程序沿用 rc23。\n'
        '本版不含手机音频桥或其他音频实验；刷机及家庭声学回归仍待人工验收。\n'
        '私人用户脚本仅用于个人部署，禁止公开上传。\n', encoding='utf8', newline='\n')
    (RELEASE / 'GITHUB提交说明.md').write_text(f'''# {VERSION} · GitHub 更新清单

本版公开提交范围：rc23 的完整可读项目源码/历史更新、版本化脱敏脚本，以及扩展内容顶部 16px 间距。不要加入 rc24 音频实验、统一音频控制器或手机桥候选；本次个人刷机包中的私人用户脚本不得提交。

1. 源码仓库以 `source-manifest.json` 全量核对；包括 Web88 页面、webd、已固化唤醒 C 源码/校准、扩展声明与渲染器、设置/模型组件、脚本构建器、测试和小智相邻工程。同步中英文 README、CHANGELOG、AI_HANDOFF、DEVELOPMENT、TESTING、OFFICIAL_IMAGES、SOURCE_FILES 及本版发布记录。
2. 更新 `scripts/examples/user-scripts/{VERSION}/` 六份脱敏脚本源码。不得提交个人用户脚本、API Key、小智私有地址/令牌、门控号码/密码、登录记录、设备日志、录音或用户唤醒模型。
3. `releases/release-{VERSION}.json` 与公开资产清单记录完整私人包的对应公开包、SHA256 和验收边界。公开包包含完整 EXE、elevhelper、Windows 驱动/工具、三种镜像和逐成员校验；排除私人用户脚本。
4. 官方镜像修改说明见 `docs/rc24-spacing-release.md`：官方/隐藏官方镜像保持 rc23；增强版只更新 webd、页面、版本标记及 wake-stack 哈希。音频/MFCC/脚本字节继承 rc23。
5. 不移动或覆盖 rc23 已有 tag/Release 资产。此次用户授权提交本次 rc24 范围；完成源清单/隐私审计后再 commit 和 push。
''', encoding='utf8', newline='\n')

    (RELEASE / '文件校验.json').unlink()
    files = {path.relative_to(RELEASE).as_posix(): {'sha256': sha(path), 'bytes': path.stat().st_size}
        for path in sorted(RELEASE.rglob('*')) if path.is_file()}
    write_json(RELEASE / '文件校验.json', {'version': VERSION, 'firmware_version': VERSION,
        'user_scripts_included': True, 'acceptance_complete': False, 'files': files})
    with zipfile.ZipFile(ARCHIVE, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name in [*files, '文件校验.json']:
            archive.write(RELEASE / name, name)
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(files) | {'文件校验.json'}
        for name, path in ((name, RELEASE / name) for name in files):
            assert archive.getinfo(name).file_size == path.stat().st_size
            with archive.open(name) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == sha(path), name
        assert archive.read('文件校验.json') == (RELEASE / '文件校验.json').read_bytes()
    report = {**metadata, 'installer': {'name': ARCHIVE.name, 'sha256': sha(ARCHIVE),
        'bytes': ARCHIVE.stat().st_size, 'members_verified': len(files) + 1},
        'frozen_files_verified': len(files), 'image_index_verified': len(image_index['files'])}
    write_json(REPORT, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
