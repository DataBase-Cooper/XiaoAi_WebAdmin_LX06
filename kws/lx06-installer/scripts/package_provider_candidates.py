"""Make an immutable local test bundle of independently verified account scripts.

This is NOT an installer update or public release. It executes no upload and
never accesses a speaker/account. Stable firmware and private scripts stay in
their existing directories. Login-only experiments remain explicitly separate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from export_github import ROOT, generic_secret, private_values, secret_hits


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package(work, report_path, destination, voice_source, evidence=()):
    archive = destination.parent/(destination.name+'.zip')
    sidecar = destination.parent/(destination.name+'-verification.json')
    if destination.exists() or archive.exists() or sidecar.exists():
        raise FileExistsError('never overwrite existing candidates or evidence')
    report = json.loads(report_path.read_text('utf8'))
    if not (report['network_namespace_isolated'] and not report['provider_requests']
            and not report['speaker_access'] and not report['uploads_executed']):
        raise ValueError('expected isolated offline verification')
    baseline = ROOT/'build/releases/LX06Installer-V20261031.1-rc23'
    private = private_values(baseline)
    data = {}

    def include(name, raw):
        if name in data or '..' in Path(name).parts or Path(name).is_absolute():
            raise ValueError('invalid or duplicate bundle member: '+name)
        if secret_hits(raw, private) or generic_secret(raw):
            raise ValueError('private content detected in bundle member: '+name)
        data[name] = raw

    def copy(name, path):
        include(name, path.read_bytes())

    names = set()
    codec_path = work/'provider-codec-tencent'
    codec = codec_path.read_bytes()
    if codec[:4] != b'\x7fELF' or codec[18:20] != b'\x28\x00':
        raise ValueError('expected the new ARM provider codec')
    for entry in report['scripts']:
        name = entry['name']
        if Path(name).name != name or not name.endswith('.sh') or name in names:
            raise ValueError('invalid verification entry')
        names.add(name)
        kind = 'scripts' if entry['voice_candidate'] else 'research'
        path = work/kind/name
        raw = path.read_bytes()
        if len(raw) != entry['bytes'] or digest(raw) != entry['sha256']:
            raise ValueError(name+': candidate changed after ARM verification')
        if not (entry['actual_packed_arm_parser'] and entry['actual_packed_arm_settings']):
            raise ValueError(name+': missing actual packed ARM verification')
        if entry['codec_sha256'] != digest(codec):
            raise ValueError(name+': verification used another codec')
        label = '用户脚本_待人工验收' if entry['voice_candidate'] else '研究_仅登录无语音'
        include(label+'/'+name, raw)
    expected = {'gemini_account.sh','hunyuan_account.sh','qianwen_account.sh',
                'hunyuan_login_test.sh','yuanbao_login_test.sh'}
    if names != expected:
        raise ValueError('expected all five verified candidates, including the separate Hunyuan voice candidate')
    copy('构建组件/provider-codec-tencent', codec_path)

    provider_root = ROOT/'runtime/model-adapter/providers'
    for path in sorted(provider_root.rglob('*')):
        if not path.is_file() or path.is_symlink() or '__pycache__' in path.parts:
            continue
        if path.suffix not in {'.py', '.c', '.h', '.hpp', '.sh', '.md', '.json', '.cjs'} and path.name not in {'LICENSE', 'NOTICE'}:
            continue
        copy('源码/runtime/model-adapter/providers/'+path.relative_to(provider_root).as_posix(), path)
    # Include the actual fixture/build dependencies, preserving relative paths.
    # The tests compile these C files instead of mocking their JSON/settings.
    for name in ('runtime/model-adapter/account-common.sh',
                 'runtime/model-adapter/model-tool.c', 'runtime/model-adapter/script-settings.c',
                 'runtime/common/script-settings-store.h', 'hooks/robust/keeper_client.h',
                 'hooks/webd/app-extension.h', 'hooks/webd/app-extension-options.h',
                 'hooks/webd/shim225.c', 'runtime/doubao/src/json.c', 'runtime/doubao/src/json.h'):
        copy('源码/'+name, ROOT/name)
    tail = voice_source.read_bytes()
    marker = b'# Included independently in each upload.'
    if tail.count(marker) != 1:
        raise ValueError('explicit stable voice source required')
    include('源码/runtime/model-adapter/account-voice.sh', marker+tail.split(marker,1)[1])
    # Hunyuan fixtures deliberately reference the accepted rc23 tail by this
    # explicit path. Supply the public tail only, never the private full script.
    include('源码/build/rc23-scripts/grok_account.sh', marker+tail.split(marker,1)[1])
    copy('源码/scripts/package_provider_candidates.py', Path(__file__))
    copy('源码/scripts/export_github.py', ROOT/'scripts/export_github.py')
    copy('源码/scripts/sanitize_script_payloads.py', ROOT/'scripts/sanitize_script_payloads.py')
    copy('说明/新增账号平台状态.md', ROOT/'docs/new-account-providers-20261031.md')
    copy('验证/packed-arm-verification.json', report_path)
    for path in evidence:
        if path.suffix != '.json':
            raise ValueError('evidence must be a reviewed JSON report: '+str(path))
        copy('验证/'+path.name, path)
    copy('LICENSES/Gemini-CLI-Apache-2.0.txt', provider_root/'gemini/LICENSE')
    include('第三方说明.md', '''# 来源与许可证

Gemini协议适配参考Google官方Gemini CLI固定提交
6814e00d6b148c3a1d57244d5d7040f7c541009d，原项目采用Apache-2.0；
许可证全文保留在LICENSES/Gemini-CLI-Apache-2.0.txt及对应源码目录。
公开installed-application客户端常量为上游应用标识，不是用户密钥。

混元、元宝、国内千问的协议说明来自未登录官方网页的公开静态实现；
本包不复制官方整套前端JS、不包含浏览器设备状态或安全SDK。
这些平台的商标与服务属于各自权利人，候选不是官方客户端或官方背书。

ARM helper动态链接设备现有glibc；本包不分发glibc/动态加载器、交叉编译工具链、
固件镜像或OpenSSL二进制。编译/离线检查依赖见README和构建provenance。
项目自有源码沿用主项目许可状态；本说明不另行授予或改变其许可。
'''.encode('utf8'))
    include('README.md', '''# LX06 新增账号脚本测试包

本包独立于已冻结的rc23刷机包，不刷机、不自动部署。请先读“说明/新增账号平台状态.md”。

“用户脚本_待人工验收”里的候选可在Web88上传后通过扩展按步骤配置，但尚未完成真实
账户和语音验收；没有预存任何个人账户。包含Gemini及混元语音候选。Gemini使用Google Code Assist账户资格，
不保证Gemini网页订阅适用。登录只在官方页面完成，不把密码或token发给开发者。

“研究_仅登录无语音”里的千问、混元、元宝只供会话协议研究，不能唤醒对话，也不属于
稳定可用脚本。Claude目前只有可行性说明，没有假造的可用脚本。
混元语音候选和混元登录研究件使用同一平台账户目录，测试时只能二选一，勿同时上传。
元宝推理需要官方Qimei/Uskey设备安全状态，本包不伪造签名或宣称元宝已可语音对话。

源码保留生成器、平台协议、通用codec、fixtures和所选稳定voice tail。
构建脚本的--voice-source应指向“源码/runtime/model-adapter/account-voice.sh”。
ARM交叉编译需要项目glbic2.25兼容构建环境；只通过host编译不代表音箱可运行。
主机fixtures需要Linux/WSL、Python 3、gcc、OpenSSL开发库和POSIX工具；
真实ARM检查另需qemu-arm，打包镜像检查另需unsquashfs、qemu-arm-static与root网络隔离。
构建组件/provider-codec-tencent与每份脚本的嵌入件相同，SHA见校验清单及验证报告。
许可证与来源见第三方说明.md。源码/build/rc23-scripts/grok_account.sh仅是冻结公共tail。
源码包含host fixtures的C/header依赖；最终镜像、离线ARM验证及隐私打包仍需完整主项目、
冻结镜像和本地私有基线，不能只拿本脚本包重建整套固件。
验证报告只证明离线协议、扩展解析与配置，不证明服务器接纳、授权成功或低延迟。

This is a local account-adapter test bundle, not a firmware release. Voice candidates
still require real-account and acoustic acceptance. Login-only experiments are kept
separate. No account credential, browser state, recording or device dump is included.
'''.replace('glbic','glibc').encode('utf8'))
    include('GITHUB提交说明.md', '''# 本地新增账号脚本测试包：后续GitHub交接

目前没有commit、push、tag或Release授权，本包未发布。用户授权后再执行公开动作。

需要归集：providers目录全部源码/测试/README/协议清单、account-common相应修改、
平台状态文档、实际ARM验证入口、脚本生成器和构建来源；禁止只提交生成的shell文件。
应按实际firmware版本维护版本化脱敏模板，不能把本实验包改成一个虚假的新固件版本。
保持rc23完整刷机包原字节，未来音频固件继续rc24及以上编号。

公开前核对源码/嵌入压缩helper无私人端点或密钥、无账户状态、无验证码/令牌/录音/模型。
Google开源installed-application client常量不是用户凭据，必须保留准确来源和许可说明。
原始官方研究HTML/JS响应包含临时状态，不应整批导入仓库。

同步中英文项目说明、文件职责、版本日志、已知限制和待人工测试项。明确区分真正语音
候选、仅登录研究、未支持平台；不能称五个平台均已完成。任何AI接续应先读各README
及docs/rc23-development-handoff.md，不得从脱敏导出反盖私人开发源。
'''.encode('utf8'))
    index = {name: dict(bytes=len(raw), sha256=digest(raw)) for name,raw in data.items()}
    include('文件校验.json', (json.dumps(dict(kind='local-provider-candidates',
        voice_source_base_firmware='V20261031.1-rc23',
        verification_image_sha256=report['image_sha256'],
        verification_packed_binaries=report['packed_binaries'],
        real_account_acceptance=False,
        github_published=False, files=index), ensure_ascii=False, indent=2)+'\n').encode())
    destination.mkdir(parents=True)
    for name,raw in data.items():
        path = destination/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for name,raw in data.items():
            z.writestr(name,raw)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or len(z.namelist()) != len(data) or set(z.namelist()) != set(data):
            raise ValueError('ZIP member verification failed')
        for name,raw in data.items():
            if z.read(name) != raw or (destination/name).read_bytes() != raw:
                raise ValueError('ZIP/directory mismatch: '+name)
    result = dict(archive=str(archive), bytes=archive.stat().st_size,
                  sha256=digest(archive.read_bytes()), members_verified=len(data),
                  source_included=True, real_account_acceptance=False,
                  device_deployed=False, github_published=False)
    sidecar.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',required=True,type=Path)
    parser.add_argument('--report',required=True,type=Path)
    parser.add_argument('--destination',required=True,type=Path)
    parser.add_argument('--voice-source',required=True,type=Path)
    parser.add_argument('--evidence',action='append',default=[],type=Path,
                        help='additional reviewed JSON provenance/test reports, repeatable')
    args=parser.parse_args()
    print(json.dumps(package(args.work,args.report,args.destination,args.voice_source,args.evidence),ensure_ascii=False))
