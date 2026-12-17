"""Package the independent Claude research candidate; never a firmware update.

Inputs must already pass isolated host, actual ARM codec and packed ARM extension
checks. Preserve all earlier bundles. No account, device, GitHub or model call.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

from export_github import ROOT, private_values, secret_hits, generic_secret

sys.path.insert(0,str(ROOT/'runtime/model-adapter/providers'))
from verify_uploads_arm import embedded_codec


def sha(data):return hashlib.sha256(data).hexdigest()


def package(work,destination,voice_source):
    archive=destination.parent/(destination.name+'.zip')
    sidecar=destination.parent/(destination.name+'-verification.json')
    if destination.exists() or archive.exists() or sidecar.exists():raise FileExistsError('never overwrite earlier candidates or evidence')
    generation=json.loads((work/'generation.json').read_text('utf8'))
    reports={name:json.loads((work/name).read_text('utf8')) for name in ('host-fixtures.json','actual-arm-fixtures.json','packed-arm-verification.json')}
    for name,report in reports.items():
        if not report['network_namespace_isolated'] or report['provider_requests'] or report['speaker_access']:raise ValueError('offline verification boundary changed: '+name)
    for name in ('host-fixtures.json','actual-arm-fixtures.json'):
        if reports[name]['passed'] is not True or reports[name]['tests']!=17:raise ValueError('expected 17 passing fixtures: '+name)
    codec=(work/'provider-codec-claude').read_bytes();script=(work/'claude_account.sh').read_bytes()
    if codec[:4]!=b'\x7fELF' or codec[18:20]!=b'\x28\x00' or embedded_codec(script)!=codec:raise ValueError('actual embedded ARM codec mismatch')
    packed=reports['packed-arm-verification.json'];entry=packed['scripts']
    if len(entry)!=1 or entry[0]['name']!='claude_account.sh':raise ValueError('expected one independently verified Claude upload')
    entry=entry[0]
    if not (entry['actual_packed_arm_parser'] and entry['actual_packed_arm_settings'] and entry['settings_save_show_exec']):raise ValueError('packed verification incomplete')
    if entry['sha256']!=sha(script) or entry['codec_sha256']!=sha(codec) or generation['script']['sha256']!=sha(script) or generation['codec']['sha256']!=sha(codec):raise ValueError('generation/packed byte identity mismatch')
    if reports['actual-arm-fixtures.json']['codec_sha256']!=sha(codec):raise ValueError('actual ARM fixtures used another codec')
    secrets=private_values(ROOT/'build/releases/LX06Installer-V20261031.1-rc23');members={}
    def add(name,raw):
        if name in members or Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('invalid member')
        if secret_hits(raw,secrets) or generic_secret(raw):raise ValueError('private literal in candidate: '+name)
        members[name]=raw
    add('用户脚本_待人工验收/claude_account.sh',script)
    add('构建组件/provider-codec-claude',codec)
    for name,record in generation['sources'].items():
        path=ROOT/name;raw=path.read_bytes()
        if sha(raw)!=record['sha256'] or len(raw)!=record['bytes']:raise ValueError('source changed after verification: '+name)
        add('源码/'+name,raw)
    voice=voice_source.read_bytes();marker=b'# Included independently in each upload.'
    if voice.count(marker)!=1:raise ValueError('expected explicit reviewed voice source')
    tail=marker+voice.split(marker,1)[1]
    if sha(tail)!=generation['voice_source']['tail_sha256']:raise ValueError('stable voice source changed')
    add('源码/scripts/examples/user-scripts/V20261031.1-rc23/grok_account.sh',tail)
    add('源码/scripts/package_claude_candidate.py',Path(__file__).read_bytes())
    add('源码/scripts/export_github.py',(ROOT/'scripts/export_github.py').read_bytes())
    add('源码/scripts/sanitize_script_payloads.py',(ROOT/'scripts/sanitize_script_payloads.py').read_bytes())
    for name in ('generation.json',*reports):add('验证/'+name,(work/name).read_bytes())
    add('README.md',('''# Claude 独立账号与语音研究候选

先阅读“源码/runtime/model-adapter/providers/claude/README.md”和UPSTREAM_NOTICE.md。
上传“用户脚本_待人工验收/claude_account.sh”，点扩展依次完成登录→官网展码→配置。
网页会显示上游公开客户端Claude Code；请填写完整授权码#状态，无需电脑监听端口。
此候选不是官方CLI，不用API Key，不导入密码/Cookie，不借电脑推理。

17项host/UBSAN与同17项实际ARM codec fixtures通过，完整生成件也通过实际rc24
扩展/settings检查。验证全断网，不证明真实账号、订阅调用、模型、续期或声学通过。
语音来源仍为rc23公共tail，未冒用rc24新音频链实机验收。
模型目录最多64项，未分页，has_more=true会保留旧目录；没有猜测模型。
服务端拒绝独立客户端或订阅令牌时应停止，不伪造CLI头或系统提示绕过。

源码包含生成器、协议、C codec、fixtures和实际依赖，可在Linux/WSL复现host tests。
构建ARM另需项目原厂兼容库/固定交叉环境；本包不含原厂库、SDK、CLI或固件。
源码里的rc23 grok_account.sh仅是公开voice tail，供显式选择及fixture使用。
验证报告和完整逐文件清单随包提供；任何账号数据和原始官方研究缓存均不进入包。

This independent research upload is not a firmware release. Real-account/server
acceptance and acoustic behavior are unverified. No account credential, browser
state, API key, proprietary CLI/SDK, stock libraries or recording is included.
''').encode('utf8'))
    add('GITHUB提交说明.md',('''# 后续GitHub交接

目前没有commit、push、tag或Release授权，本独立研究包没有发布。
用户授权后，应提交claude目录全部协议/源码/生成器/fixtures/来源说明、独立打包入口、
版本化脱敏模板和完整验证说明；不能只提交生成shell或ARM二进制。
不得修改冻结test2/rc23或用公开导出反盖私人源。真实账户/推理/声学验收未完成必须
如实保留；官方CLI缓存、原始前端、账号、录音、密钥不得提交。
''').encode('utf8'))
    index={name:dict(bytes=len(raw),sha256=sha(raw)) for name,raw in members.items()}
    add('文件校验.json',(json.dumps(dict(schema='lx06-claude-local-candidate-v1',voice_source_base_firmware='V20261031.1-rc23',
        verification_image_sha256=packed['image_sha256'],verification_packed_binaries=packed['packed_binaries'],
        real_account_acceptance=False,acoustic_acceptance=False,github_published=False,files=index),ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    destination.mkdir(parents=True)
    for name,raw in members.items():
        path=destination/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for name,raw in members.items():z.writestr(name,raw)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or len(z.namelist())!=len(members) or set(z.namelist())!=set(members):raise ValueError('ZIP membership/CRC mismatch')
        for name,raw in members.items():
            if z.read(name)!=raw or (destination/name).read_bytes()!=raw:raise ValueError('ZIP/directory bytes differ: '+name)
    result=dict(archive=str(archive),bytes=archive.stat().st_size,sha256=sha(archive.read_bytes()),members_verified=len(members),
                source_included=True,real_account_acceptance=False,device_deployed=False,github_published=False)
    sidecar.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',required=True,type=Path)
    parser.add_argument('--destination',required=True,type=Path)
    parser.add_argument('--voice-source',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(package(args.work,args.destination,args.voice_source),ensure_ascii=False))
