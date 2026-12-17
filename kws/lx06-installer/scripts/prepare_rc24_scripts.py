"""Prepare rc24 private scripts and six sanitized templates; never deploy/pack.

Run with WSL Python. Read the immutable rc23 baseline and one finished audio
staging manifest. Consume its exact ROM helpers/scripts; never rebuild helpers.
DeepSeek is generated offline with rc23 auth/stream payloads. Other three
private scripts and their public templates retain rc23 bytes, including private
defaults only in the private output. Every output directory must be new.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261101.1-rc24'
BASE_VERSION='V20261031.1-rc23'
BASE=ROOT/'build/releases'/('LX06Installer-'+BASE_VERSION)
BASE_MANIFEST_SHA='ea14d17e316e5eb6e75f64252ced6c7904f65f3e84c00b5de22d63deed5c36ba'
NAMES=('chatgpt_account.sh','grok_account.sh','deepseek_account.sh','xz_watch.sh','doubao_watch.sh','door_open.sh')
INHERITED=NAMES[3:]
VOICE='# Included independently in each upload.'
PRODUCT_PATHS={
    'supervisor':'/usr/sbin/lx06-native-audio-supervisor',
    'hook':'/usr/lib/lx06/xiaoai/control-asr-bootstrap.so',
    'tap':'/usr/lib/lx06/xiaoai/processed-mic-tap.so',
    'reader':'/usr/lib/lx06/account-mic-read','voice':'/usr/lib/lx06/account-voice',
    'http':'/usr/lib/lx06/account-http','broker':'/usr/lib/lx06/native-tts-broker',
    'worker':'/usr/lib/lx06/native-tts-session-worker','client':'/usr/lib/lx06/native-config-lifecycle-client',
    'wrapper':'/usr/lib/lx06/native-tts-audio','decoder':'/usr/lib/lx06/native-url-audio'}
from export_github import private_values,secret_hits,generic_secret
from prepare_rc23_scripts import payload_identity,speed_payloads
from sanitize_script_payloads import payload_groups,decode,sanitize_payloads


def require(condition,message):
    if not condition:raise ValueError(message)


def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def read_json(path):return json.loads(path.read_text(encoding='utf8'))


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


def relative_file(root,name):
    require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'invalid manifest path')
    parts=PurePosixPath(name).parts
    require(not name.startswith('/') and all(part not in ('.','..','') for part in parts),'manifest path escape')
    path=root.joinpath(*parts)
    require(path.resolve().is_relative_to(root.resolve()),'manifest path escapes root')
    return path


def verify_file(path,entry,label):
    require(isinstance(entry,dict) and isinstance(entry.get('bytes'),int) and entry['bytes']>=0,label+': invalid bytes')
    require(re.fullmatch(r'[0-9a-f]{64}',entry.get('sha256','')) is not None,label+': invalid digest')
    require(path.is_file() and not path.is_symlink(),label+': missing/plain file required')
    require(path.stat().st_size==entry['bytes'] and sha(path)==entry['sha256'],label+': byte identity mismatch')


def verify_baseline():
    path=BASE/'文件校验.json'
    require(sha(path)==BASE_MANIFEST_SHA,'immutable rc23 manifest differs')
    manifest=read_json(path);require(manifest.get('version')==BASE_VERSION,'wrong baseline version')
    for name,entry in manifest['files'].items():verify_file(relative_file(BASE,name),entry,'rc23 '+name)
    require({p.name for p in (BASE/'用户脚本').glob('*.sh')}==set(NAMES),'rc23 needs exactly six root scripts')
    return manifest


def verify_stage(path,expected_sha=None):
    path=path.resolve();root=path.parent;manifest=read_json(path)
    if expected_sha is not None:
        require(re.fullmatch(r'[0-9a-f]{64}',expected_sha) is not None and sha(path)==expected_sha,'frozen staging manifest digest differs')
    require(manifest.get('schema')=='lx06-rc24-production-audio-staging-v1','unsupported audio staging schema')
    require(manifest.get('passed') is True and manifest.get('canonical_unchanged') is True,'audio staging is incomplete/changed')
    require(manifest.get('frozen_rc23_changed') is False,'staging changed rc23')
    require(manifest.get('status') in ('pending_acoustic','acoustic_accepted'),'unknown staging status')
    require(set(manifest.get('products',{}))==set(PRODUCT_PATHS),'complete reviewed ROM product set required')
    expected_files=set(manifest.get('files',{}));links=manifest.get('symlinks',{})
    actual_files={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and not p.is_symlink() and p!=path}
    actual_links={p.relative_to(root).as_posix():os.readlink(p) for p in root.rglob('*') if p.is_symlink()}
    require(actual_files==expected_files,'unindexed/missing staging file')
    require(actual_links==links,'unindexed/changed staging symlink')
    for name,entry in manifest['files'].items():verify_file(relative_file(root,name),entry,'stage '+name)
    for name,target in links.items():
        link=root.joinpath(*PurePosixPath(name).parts)
        require(not name.startswith('/') and '..' not in PurePosixPath(name).parts,'invalid symlink name')
        require(link.is_symlink() and os.readlink(link)==target,'staging symlink differs')
        require(link.resolve().is_relative_to((root/'rom').resolve()),'staging symlink escapes ROM')
    for role,target in PRODUCT_PATHS.items():
        product=manifest['products'][role]
        require(product.get('path')==target and manifest.get('rom_paths',{}).get(role)==target,'ROM path mismatch: '+role)
        require(product.get('stock_glibc_225') is True,'unverified stock ARM ABI: '+role)
        verify_file(relative_file(root,'rom/'+target[1:]),product,'ROM '+role)
    return root,manifest


def scan_public(data,secrets,label):
    require(not secret_hits(data,secrets) and not generic_secret(data),label+': private literal remains')
    cleaned,changes=sanitize_payloads(data,secrets)
    require(cleaned==data and changes==0,label+': private compressed literal remains')
    raw=[decode(value) for value in payload_groups(data).values()]+list(speed_payloads(data).values())
    for value in raw:
        require(not secret_hits(value,secrets) and not generic_secret(value),label+': decoded payload contains private value')
    return dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),
                embedded_helpers=payload_identity(data),decoded_payloads_scanned=len(raw))


def check_shell(path):
    require(b'\r' not in path.read_bytes(),path.name+': LF required')
    subprocess.run(['sh','-n',str(path)],check=True,capture_output=True)


def github_handoff():
    return f'''# {VERSION} · 本地交付准备与 GitHub 提交交接

本目录不是刷机包，私人脚本含用户真实配置，禁止直接公开。目前没有 GitHub commit、push、tag、Release 授权；禁止上传本目录或历史私人 ZIP。下一版本 {VERSION}，基于不可变 {BASE_VERSION}，RC连续递增，不能覆盖历史版本。

1. 权威开发根是 `kws/lx06-installer`；脱敏 Git 归集目录不能反向覆盖私人源码。完整提交此前未提交源码与本版，包括可读音频 C/C++、组合生成器/新ROM路径及启动代码、厂商头文件与许可证、MFCC多词/校准、UI分步控件、模型目录、增益、小智相邻 `kws/scratch/xz-client-rewrite`、测试和开发说明。不得只提交EXE或生成后的二进制。
2. 本版入口：`tools/stage_rc24_production_audio.py`、该次 staging 的 `src/`/`source-origins.json`/构建入口、`scripts/prepare_rc24_scripts.py`、`scripts/package_rc24.py`、`docs/rc24-delivery-preparation.md` 及对应音频验收记录。必须把阶段生成的可读组合源码纳入源码交接计划，不能只给已剥符号ARM文件；用全量 `source-manifest.json` 比对，避免生成源和邻接项目遗漏。
3. 每版Git保存 `scripts/examples/user-scripts/{VERSION}/` 六份脱敏模板，来源为本目录 `public-templates/{VERSION}/`：小智、豆包、ChatGPT、Grok、DeepSeek、door_open。仅在完成审计后复制至该新版本源目录。本目录根部六份脚本含私人配置，不得提交；私人API Key、门控手机号/设备号/密码、小智私人URL/令牌、OAuth记录、录音、模型、日志、DATA均不公开。壳文本和解压后的payload都要扫描。
4. 同步中英文README、AGENTS、CHANGELOG、AI_HANDOFF、DEVELOPMENT、TESTING、OFFICIAL_IMAGES、SOURCE_FILES、source-manifest、`releases/release-{VERSION}.json`。说明改了哪些官方文件、为什么改、保留了哪些原字节，区分host/ARM离线、声音实测、整机和清DATA刷机的证据。pending_acoustic不是已验收。
5. 正式完整包必须保留EXE、elevhelper、flash-tool全套Win10/11驱动和原厂工具、tools、init-apps、三种flavor镜像及元数据、说明和逐成员SHA；驱动工具按rc23清单原字节继承。公开另导出完整 `LX06Installer-{VERSION}-GitHub.zip`、补充 `LX06Firmware-{VERSION}-GitHub.zip`、SHA256SUMS及说明，私人脚本不进公开ZIP。不能只上传EXE或增量文件。
6. 等用户再次明确授权后才用 `scripts/export_github.py --project <Git目录> --artifacts <全新公开目录> --version {VERSION} --resume` 准备公开产物；导出本身不上传。运行 `tools/audit_public_release.py` 扫描全源码、逐ZIP成员、解包镜像与压缩客户端；核对全量源清单、六模板、完整工具和文件SHA。不要修改旧标签/资产。
7. 国内千问/混元/元宝/Claude/Gemini研究包独立于六份已用脚本；不能把登录研究或离线解析冒充五平台语音完成。DeepSeek仅离线生成；禁言账号不发送请求。账号凭据预备等独立实验未经本版准入不能混入ROM。
'''


def prepare(stage_manifest,output,expected_sha):
    require(not output.exists(),'preserve prior preparation outputs; use a new directory')
    baseline=verify_baseline();stage,manifest=verify_stage(stage_manifest,expected_sha)
    stage_sha=sha(stage_manifest);secrets=private_values(BASE)
    output.mkdir(parents=True);private=output
    public=output/'public-templates'/VERSION;public.mkdir(parents=True)
    for name in NAMES[:2]:shutil.copyfile(stage/'scripts'/name,private/name)
    # Generate only declarations/shell. Existing rc23 auth/PoW streamer ELF and
    # public encryption key remain exact; nothing is executed against a server.
    old=(BASE/'用户脚本/deepseek_account.sh').read_bytes();groups=payload_groups(old)
    der=re.search(rb"printf '((?:\\[0-3][0-7]{2})+)' > \"\$WORK/auth-public.der\"",old)
    require(der is not None,'rc23 DeepSeek public encryption key missing')
    public_der=bytes(int(value,8) for value in re.findall(rb'\\([0-3][0-7]{2})',der[1]))
    adapter=stage/'src/runtime/model-adapter'
    with tempfile.TemporaryDirectory(prefix='rc24-deepseek-offline-') as temporary:
        temporary=Path(temporary);sealer=temporary/'auth-seal';streamer=temporary/'deepseek-stream'
        sealer.write_bytes(decode(groups[b'$WORK/auth-seal.gz']));streamer.write_bytes(decode(groups[b'$WORK/streamer.gz']))
        code='import sys;sys.path.insert(0,sys.argv[1]);from build_deepseek_login import build;build(__import__("pathlib").Path(sys.argv[2]),sealer=sys.argv[3],public_key=sys.argv[4],voice=True,streamer=sys.argv[5],speed_runtime=False)'
        subprocess.run([sys.executable,'-c',code,str(adapter),str(private),str(sealer),
            base64.b64encode(public_der).decode(),str(streamer)],check=True,capture_output=True,
            env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONUTF8':'1'})
    for name in INHERITED:shutil.copyfile(BASE/'用户脚本'/name,private/name)
    tail=(adapter/'account-voice.sh').read_bytes()
    require(tail.count(VOICE.encode())==1,'ROM worker marker must be unique')
    for target in PRODUCT_PATHS.values():
        if target.endswith(('.so','supervisor')):continue
        require(target.encode() in tail,'formal helper path absent from worker: '+target)
    require(b'/tmp/lx06-native-managed' not in tail and b'/tmp/lx06-model-candidate' not in tail,'temporary stage path in worker')
    report=dict(schema='lx06-rc24-script-preparation-v1',version=VERSION,base_version=BASE_VERSION,
        status='prepared_pending_image_and_acoustic',release_ready=False,uploaded=False,executed=False,
        network_requests=0,deepseek_requested=False,research_platforms_independent=True,
        baseline_manifest_sha256=BASE_MANIFEST_SHA,stage_manifest_sha256=stage_sha,
        stage_status=manifest['status'],rom_products={role:dict(path=item['path'],sha256=item['sha256'],bytes=item['bytes'])
            for role,item in manifest['products'].items()},scripts={})
    for name in NAMES:
        path=private/name;data=path.read_bytes();check_shell(path)
        # The immutable door action is a one-shot script without an extension.
        # Keep that contract rather than altering its private rc23 bytes.
        extension_count=0 if name=='door_open.sh' else 1
        require(data.count(b'# LX06-EXTENSION-BEGIN')==extension_count and
            data.count(b'# LX06-EXTENSION-END')==extension_count,name+': extension contract differs')
        if name in INHERITED:
            require(data==(BASE/'用户脚本'/name).read_bytes(),name+': must inherit private bytes exactly')
            public_data=(ROOT/'scripts/examples/user-scripts'/BASE_VERSION/name).read_bytes()
        else:
            public_data=data
            require(not secret_hits(data,secrets) and not generic_secret(data),name+': unexpected inline private credential')
            if name in NAMES[:2]:require(data.endswith(tail),name+': must retain complete staged ROM tail')
            else:
                require(tail.rsplit(b'case "${1:-}" in',1)[0] in data,'DeepSeek ROM worker differs')
                required_payloads={key.decode():hashlib.sha256(decode(groups[key])).hexdigest()
                    for key in (b'$WORK/auth-seal.gz',b'$WORK/streamer.gz')}
                require(payload_identity(data)==required_payloads,'DeepSeek existing auth/stream helpers changed')
        (public/name).write_bytes(public_data);check_shell(public/name)
        public_info=scan_public(public_data,secrets,name)
        report['scripts'][name]=dict(sha256=sha(path),bytes=len(data),embedded_helpers=payload_identity(data),
            public=public_info,baseline_sha256=baseline['files']['用户脚本/'+name]['sha256'],
            inherited_private=name in INHERITED,voice_tail_rom=name in NAMES[:3])
    require({p.name for p in private.glob('*.sh')}==set(NAMES),'private script count differs')
    require({p.name for p in public.glob('*.sh')}==set(NAMES),'public script count differs')
    grok=(private/'grok_account.sh').read_text()
    require('provider_request_options()' in grok and 'grok-4.7|grok-4.6|grok-4.5' in grok and
        '"reasoning":{"effort":"low"}' in grok,'reviewed Grok low reasoning hook missing')
    require(re.search(rb'^export XZ_BARGE_ANY=[\'"]?0', (private/'xz_watch.sh').read_bytes(),re.M) is not None,'Xiaozhi default changed')
    require(re.search(rb'^export DB_BARGE_ANY=[\'"]?1', (private/'doubao_watch.sh').read_bytes(),re.M) is not None,'Doubao default changed')
    require(sha(stage_manifest)==stage_sha,'staging manifest changed while preparing')
    verify_stage(stage_manifest,stage_sha);verify_baseline()
    report.update(script_count=6,sanitized_template_count=6,compressed_payloads_scanned=True,
        inherited_private_values_preserved=True,grok_low_hook_preserved=True,
        generator_sha256=sha(Path(__file__)))
    (public/'README.md').write_text(f'# User Script Sources - {VERSION}\n\nSix sanitized templates. Supply your own private settings before use. Research providers are separate; DeepSeek was generated offline only.\n',encoding='utf8')
    (output/'GITHUB提交说明.md').write_text(github_handoff(),encoding='utf8',newline='\n')
    write_json(output/'provenance.json',report)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage-manifest',required=True,type=Path)
    parser.add_argument('--stage-sha',required=True)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    result=prepare(args.stage_manifest,args.output,args.stage_sha)
    print(json.dumps(dict(output=str(args.output),version=VERSION,status=result['status'],script_count=6,
        sanitized_template_count=6,network_requests=0,release_ready=False),ensure_ascii=False,indent=2))
