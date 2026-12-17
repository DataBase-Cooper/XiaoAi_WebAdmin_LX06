"""Build a complete local rc23 candidate from immutable rc22 inputs.

The image builder must finish first. This entry verifies its evidence and the
six frozen uploads, then builds only the Windows installer and a new complete
private package. It never executes an upload, accesses a device, exports a
public archive, commits, pushes, tags, or publishes. Do not run with python -O:
the immutable-input guards below intentionally fail closed.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import zipfile

from package_rc19 import ROOT, GO, sha, json_file
from prepare_rc23_scripts import NAMES, VOICE, payload_identity
from export_github import private_values, secret_hits, generic_secret
from sanitize_script_payloads import sanitize_payloads

VERSION = 'V20261031.1-rc23'
BASE_VERSION = 'V20261031.1-rc22'
FLAVORS = ('official', 'official-ssh', 'official-hooked')
ALLOWED_CHANGES = {
    'usr/sbin/lx06webd', 'usr/lib/lx06/script-settings',
    'usr/lib/lx06/web/index.html', 'usr/bin/lx06-model-tool',
    'lx06-firmware-version', 'usr/lib/lx06/wake-stack.json',
}
REQUIRED_CHANGES = {
    'usr/sbin/lx06webd', 'lx06-firmware-version',
    'usr/lib/lx06/wake-stack.json',
}
ACCOUNTS = ('chatgpt_account.sh', 'grok_account.sh', 'deepseek_account.sh')
NOTE = 'rc23-freeze-release.md'


def checked_path(root, name):
    """Manifest names are relative POSIX paths, never runtime DATA or escapes."""
    assert isinstance(name, str) and name and '\\' not in name, name
    assert not name.startswith(('/', 'data/')) and ':' not in name, name
    assert '..' not in name.split('/'), name
    path = root / name
    assert path.resolve().is_relative_to(root.resolve()), name
    return path


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


def verify_scripts(baseline, scripts):
    """Validate actual upload bytes, not the current experimental build tree."""
    provenance = read_json(scripts / 'provenance.json')
    assert provenance['version'] == VERSION and provenance['base_version'] == BASE_VERSION
    assert provenance['experimental_audio_included'] is False
    assert provenance['uploaded'] is False and provenance['executed'] is False
    assert {p.name for p in scripts.glob('*.sh')} == set(NAMES)
    assert set(provenance['scripts']) == set(NAMES)
    report = {}
    for name in NAMES:
        path = scripts / name
        data = path.read_bytes()
        old = (baseline / '用户脚本' / name).read_bytes()
        entry = provenance['scripts'][name]
        assert sha(path) == entry['sha256'] and len(data) == entry['bytes'], name
        assert hashlib.sha256(old).hexdigest() == entry['baseline_sha256'], name
        assert b'\r' not in data, name + ': uploads must retain LF newlines'
        helpers = payload_identity(data)
        assert helpers == payload_identity(old) == entry['embedded_helpers'], name
        worker_sha = None
        if name in ACCOUNTS:
            marker = VOICE.encode()
            assert data.count(marker) == old.count(marker) == 1, name
            tail = data.split(marker, 1)[1]
            assert tail == old.split(marker, 1)[1] and entry['voice_tail_rc22'] is True, name
            worker_sha = hashlib.sha256(tail).hexdigest()
            for flag in ('MODEL_TTS_YIELD', 'MODEL_TTS_STREAM', 'MODEL_TRACE_ASR'):
                assert re.search(rb'(?m)^export ' + flag.encode() + rb'=0$', data[:16384]), name + ': ' + flag
        else:
            # Xiaozhi's gain-capable ARM client, Doubao and door control are not
            # rebuilt or modified for this UI/workflow freeze.
            assert data == old, name + ': expected byte-identical rc22 upload'
        report[name] = dict(sha256=sha(path), bytes=len(data),
                            baseline_sha256=entry['baseline_sha256'],
                            embedded_helpers=helpers, voice_tail_sha256=worker_sha)
    assert provenance['door_unchanged'] is True
    assert provenance['default_barge_modes'] == {'xiaozhi': 0, 'doubao': 1}
    assert re.search(rb'(?m)^export XZ_BARGE_ANY=[\'"]?0', (scripts / 'xz_watch.sh').read_bytes())
    assert re.search(rb'(?m)^export DB_BARGE_ANY=[\'"]?1', (scripts / 'doubao_watch.sh').read_bytes())
    public = ROOT / 'scripts/examples/user-scripts' / VERSION
    assert {p.name for p in public.glob('*.sh')} == set(NAMES), 'six versioned sanitized templates are required'
    secrets = private_values(baseline)
    public_report = dict(version=VERSION, files={}, private_values_remaining=False,
                         embedded_payloads_scanned=True, uploaded=False)
    for name in NAMES:
        data = (public / name).read_bytes()
        assert not secret_hits(data, secrets) and not generic_secret(data), name
        cleaned, changed = sanitize_payloads(data, secrets)
        assert cleaned == data and changed == 0, name + ': embedded private connection remains'
        public_report['files'][name] = dict(sha256=sha(public / name), bytes=len(data),
                                            embedded_helpers=payload_identity(data))
    return provenance, report, public_report


def verify_images(images, files, script_info):
    check = read_json(images / 'extension-verification.json')
    assert check['version'] == VERSION and check['actual_packed_arm_binary'] is True
    assert check['frozen_audio_runtime'] is True
    assert check['decimal_controls']['save_show_exec'] and check['arm_gain_unit']
    assert check['model_catalog'] and check['calibration_identity']
    result = {}
    for flavor in FLAVORS:
        image = images / flavor / 'root.squashfs'
        meta = read_json(images / flavor / 'firmware.json')
        audit = read_json(images / flavor / 'image-audit.json')
        digest = sha(image)
        assert meta['version'] == audit['version'] == VERSION
        assert meta['sha256'] == audit['sha256'] == digest, flavor
        assert audit['base_version'] == BASE_VERSION, flavor
        assert audit['base_sha256'] == files[flavor + '/root.squashfs']['sha256'], flavor
        assert audit['bytes'] == image.stat().st_size <= 41943040, flavor
        assert not audit['added_files'] and not audit['removed_files'], flavor
        observed = set(audit['changed_files'])
        if flavor == 'official-ssh':
            assert REQUIRED_CHANGES <= observed <= ALLOWED_CHANGES, sorted(observed)
            assert meta['internal_web_version'] == VERSION
            assert meta['calibration_identity'] == check['calibration_identity']
            assert audit['file_modes_nodes_links_verified'] and audit['other_original_files_identical']
            # These metadata values are refreshed by the image entry using the
            # exact frozen uploads. Never read or substitute current xz_client.
            for name, target in [('xz_watch.sh', '$WORK/xz_client.gz'),
                                 ('doubao_watch.sh', '$WORK/client.gz')]:
                item = meta['companion_scripts'][name]
                assert item['sha256'] == script_info[name]['sha256'], name
                assert item['client_sha256'] == script_info[name]['embedded_helpers'][target], name
            for name in ACCOUNTS:
                assert meta['account_scripts'][name]['sha256'] == script_info[name]['sha256'], name
        else:
            assert not observed and digest == files[flavor + '/root.squashfs']['sha256'], flavor
        result[flavor] = dict(sha256=digest, bytes=image.stat().st_size,
                             changed_files=sorted(observed))
    return check, result


def github_handoff():
    return f'''# {VERSION} · 源码、六份脱敏脚本与完整包提交交接

本目录是私人完整版，含真实用户脚本，禁止直接公开。当前没有 GitHub commit、push、tag、Release 或设备刷机授权。RC 连续递增，下版 rc24；不得覆盖历史目录、标签或资产。

1. 先在原开发目录完成修复、说明和回归，再用 `scripts/export_github.py` 归集到用户的 LX06_XiaoAI_WebAdmin Git 项目。必须完整保留此前未提交的 rc19/rc20/rc21/rc22 源码及本版，不能只提交 EXE 或最终二进制。用 `source-manifest.json` 与原源码全量比对。
2. 本版主要入口：`hooks/webd/app-extension.h`、`hooks/webd/index.html`、`runtime/model-adapter/extension_flow.py`、`voice_settings.py`、账户/配对/模型目录生成器与对应测试、`scripts/prepare_rc23_scripts.py`、`tools/build_rc23_images.py`、`scripts/package_rc23.py`、本版冻结说明。小智增益源码/ARM 构建和 MFCC 多词校准源码、文件说明、代码注释也须完整归集；不得遗漏相邻 `kws/scratch/xz-client-rewrite` 项目。
3. 每版 Git 保存 `scripts/examples/user-scripts/{VERSION}/` 的六份脱敏模板：小智、豆包、ChatGPT、Grok、DeepSeek、door_open。脚本来源与压缩 payload 都要扫描。真实 API Key、手机号、门控密码/设备号、小智私人连接、账户令牌、录音、用户模型、设备日志、DATA、私人 `用户脚本/` 及本私人 ZIP 均禁止提交。`runtime/doubao/doubao_watch.sh.tpl` 仅保留已确认占位符版本，其他含私人值模板排除。
4. 同步中英文 README、AGENTS、CHANGELOG、AI_HANDOFF、DEVELOPMENT、TESTING、OFFICIAL_IMAGES、SOURCE_FILES、source-manifest、`releases/release-{VERSION}.json`。说明官方镜像修改历史、为何修改、已通过的离线检查、真实声学和清 DATA 刷机待验。本版冻结分步扩展/统一控件/模型目录/既有多词唤醒/小智增益，不宣称账号类首声、流式 TTS、快速打断已修复；新的音频 Engine 实验不进入本候选。
5. 只有获得用户新的明确授权后，才提交/推送/打标签/发布。先用 `scripts/export_github.py --project <Git目录> --artifacts <全新公开产物目录> --version {VERSION} --resume` 生成本地公开产物；该命令本身不上传。仅补源码可用 `--source-only --resume`，不得反向覆盖私人开发目录。
6. 公开下载必须提供完整 `LX06Installer-{VERSION}-GitHub.zip`、补充 `LX06Firmware-{VERSION}-GitHub.zip`、SHA256SUMS 和说明。完整安装器保留 EXE、elevhelper、flash-tool 原驱动/工具、tools、三种 flavor 的镜像及元数据、说明和逐成员校验；不把私人用户脚本放进公开 ZIP。不能只上传 EXE 或差分文件。
7. 运行 `tools/audit_public_release.py` 审计导出源码、全部 ZIP 成员和解包固件，包括压缩客户端默认连接。核对六模板齐全、完整源码清单和公开包成员 SHA。镜像增强版相对不可变 rc22 的实际变化只能是 allowlist 子集，并必须含 webd/version/wake-stack；不能为凑六项而改文件。标准官方/隐藏官方 root.squashfs 原字节沿用 rc22；ROM audio/asr/voice/http、脚本 helpers 和账户 voice tail 均冻结 rc22。

交接证据：本目录 `文件校验.json`、`installer-release.json`、`docs/rc23-script-provenance.json`、`docs/rc23-extension-verification.json`、各 flavor 的 `image-audit.json`，以及开发目录 `build/package-{VERSION}-verification.json`。每次新编译的完整软件根目录都应保留本说明。
'''


def main():
    assert __debug__, 'integrity checks require normal Python execution'
    baseline = ROOT / 'build/releases' / ('LX06Installer-' + BASE_VERSION)
    release = baseline.parent / ('LX06Installer-' + VERSION)
    archive = release.parent / (release.name + '.zip')
    images = ROOT / 'build' / ('firmware-' + VERSION)
    scripts = ROOT / 'build/rc23-scripts'
    exe = ROOT / 'build' / ('LX06Installer-' + VERSION + '.exe')
    verification = ROOT / 'build' / ('package-' + VERSION + '-verification.json')
    assert not any(p.exists() for p in (release, archive, exe, verification)), 'never overwrite an rc23 candidate or report'
    manifest = read_json(baseline / '文件校验.json')
    assert manifest['version'] == BASE_VERSION
    files = manifest['files']
    for name, entry in files.items():
        path = checked_path(baseline, name)
        assert path.is_file() and sha(path) == entry['sha256'] and path.stat().st_size == entry['bytes'], name
    provenance, script_info, public_report = verify_scripts(baseline, scripts)
    check, image_info = verify_images(images, files, script_info)
    assert (ROOT / 'docs' / NOTE).is_file()
    subprocess.run([str(GO), 'build', '-trimpath', '-ldflags',
                    '-H=windowsgui -X main.version=' + VERSION + ' -X main.buildDate=2026-10-31',
                    '-o', str(exe), '.'], cwd=ROOT, check=True)
    assert subprocess.check_output([str(exe), '-version'], text=True).strip() == VERSION
    release.mkdir()
    for name in files:
        output = checked_path(release, name)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(baseline / name, output)
    shutil.copy2(exe, release / 'LX06Installer.exe')
    for flavor in FLAVORS:
        for path in (images / flavor).iterdir():
            if path.is_file():
                shutil.copy2(path, release / flavor / path.name)
    for name in NAMES:
        shutil.copy2(scripts / name, release / '用户脚本' / name)
    (release / '用户脚本/使用说明.md').write_text(
        '# rc23 配套脚本（私人配置）\n\n'
        '先更新本版增强固件，再上传所需脚本。分步扩展、控件和模型目录随脚本声明。'
        '小智默认关键词打断，豆包默认人声打断；原保存配置优先。'
        'ChatGPT/Grok 由用户本人登录；DeepSeek 账号受限，待解封后再实测。'
        '账号类音频工作段及全部嵌入 helper 保持 rc22，本版不承诺修复对话延迟或打断。'
        'door_open.sh 保持原字节，确认私人门控配置后再上传/运行。'
        '本目录含私人值，禁止公开上传；Git 只保存本版六份脱敏模板。\n',
        encoding='utf8', newline='\n')
    note = ROOT / 'docs' / NOTE
    for name in ('人工验收.md', '刷机软件更新说明.md', 'docs/' + NOTE):
        shutil.copy2(note, release / name)
    shutil.copy2(images / 'extension-verification.json', release / 'docs/rc23-extension-verification.json')
    shutil.copy2(scripts / 'provenance.json', release / 'docs/rc23-script-provenance.json')
    shutil.copy2(ROOT / 'build/rc23-components/source-build.json', release / 'docs/rc23-component-build.json')
    json_file(release / 'docs/rc23-sanitized-script-verification.json', public_report)
    metadata = dict(installer_version=VERSION, firmware_version=VERSION,
                    base_installer_version=BASE_VERSION,
                    rc_sequence='continuous across dates; next rc24', images=image_info,
                    allowed_image_changes=sorted(ALLOWED_CHANGES),
                    observed_image_changes=image_info['official-ssh']['changed_files'],
                    frozen_audio_runtime=True, experimental_audio_included=False,
                    scripts=script_info, script_provenance_sha256=sha(scripts / 'provenance.json'),
                    calibration_identity=check['calibration_identity'],
                    default_barge_modes=provenance['default_barge_modes'],
                    flashed=False, acceptance_complete=False, published=False)
    json_file(release / 'installer-release.json', metadata)
    (release / 'README.txt').write_text(
        f'LX06 {VERSION} 个人完整版 · 本地冻结候选\n\n'
        '完整解压后运行 LX06Installer.exe，保留驱动、工具和三种镜像目录。\n'
        '本版整理脚本分步扩展、统一控件/模型目录，继承多词唤醒与小智增益。\n'
        '账号类对话延迟、流式播放和打断仍需独立修复，新的音频实验不进入本包。\n'
        '标准官方/隐藏官方镜像、ROM音频及脚本音频工作段继承rc22。\n'
        '未刷机、未清DATA、未完成真人/整机验收；详见人工验收.md。\n'
        '个人包含私人脚本，禁止直接公开。没有GitHub提交或发布授权。\n',
        encoding='utf8', newline='\n')
    (release / 'GITHUB提交说明.md').write_text(github_handoff(), encoding='utf8', newline='\n')
    for name, entry in files.items():
        if name.startswith(('flash-tool/', 'tools/')) or name == 'elevhelper.exe':
            assert sha(release / name) == entry['sha256'], name
    for name in NAMES:
        assert sha(release / '用户脚本' / name) == script_info[name]['sha256'], name
    indexed = {p.relative_to(release).as_posix(): dict(sha256=sha(p), bytes=p.stat().st_size)
               for p in sorted(release.rglob('*')) if p.is_file() and p.name != '文件校验.json'}
    json_file(release / '文件校验.json', dict(version=VERSION, firmware_version=VERSION,
              user_scripts_included=True, acceptance_complete=False, files=indexed))
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as z:
        for name in [*indexed, '文件校验.json']:
            z.write(release / name, name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist()) == set(indexed) | {'文件校验.json'}
        assert len(z.namelist()) == len(indexed) + 1
        for name, entry in indexed.items():
            assert z.getinfo(name).file_size == entry['bytes'], name
            with z.open(name) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == entry['sha256'], name
        assert z.read('文件校验.json') == (release / '文件校验.json').read_bytes()
    report = {**metadata, 'installer': dict(name=archive.name, sha256=sha(archive),
              bytes=archive.stat().st_size, members_verified=len(indexed) + 1)}
    json_file(verification, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
