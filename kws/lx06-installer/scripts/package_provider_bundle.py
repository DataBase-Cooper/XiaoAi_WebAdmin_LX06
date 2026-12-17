"""Combine immutable provider candidates into a clear five-platform test bundle.

All source bytes come from the two pinned local ZIPs. Only the obsolete Claude
README is superseded in the merged source tree; both original ZIPs remain intact
inside the result. Fresh ARM extension checks use a disposable offline chroot.
Never uploads, runs an account script, accesses a speaker or publishes to GitHub.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import tempfile
import zipfile

from export_github import ROOT, private_values, secret_hits, generic_secret
sys.path.insert(0,str(ROOT/'runtime/model-adapter/providers'))
from verify_uploads_arm import verify, embedded_codec

BASE_SHA='208fde42daa175275c27779022e76014496443984abb03382e505358dbafec16'
CLAUDE_SHA='ec70cc84d3acc9dd5245532509b5afd2b6dc8fe0fa22b560982e686120f5c30e'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def load(path,expected,secrets):
    raw=path.read_bytes()
    if sha(raw)!=expected:raise ValueError('frozen input ZIP identity differs: '+path.name)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        if z.testzip() is not None or len(names)!=len(set(names)):raise ValueError('bad original ZIP CRC or duplicate')
        data={}
        for name in names:
            parts=PurePosixPath(name).parts
            if not parts or name.startswith('/') or '\\' in name or ':' in name or '..' in parts:raise ValueError('unsafe original member')
            value=z.read(name)
            if len(value)>8*1024*1024 or secret_hits(value,secrets) or generic_secret(value):raise ValueError('private/oversized original member: '+name)
            data[name]=value
    index=json.loads(data['文件校验.json'])['files']
    if set(data)!=set(index)|{'文件校验.json'}:raise ValueError('original manifest membership differs')
    for name,item in index.items():
        if len(data[name])!=item['bytes'] or sha(data[name])!=item['sha256']:raise ValueError('original manifest bytes differ')
    return raw,data


def package(base_zip,claude_zip,image,destination):
    archive=destination.parent/(destination.name+'.zip');sidecar=destination.parent/(destination.name+'-verification.json')
    if destination.exists() or archive.exists() or sidecar.exists():raise FileExistsError('never overwrite an existing bundle/evidence')
    secrets=private_values(ROOT/'build/releases/LX06Installer-V20261031.1-rc23')
    base_raw,base=load(base_zip,BASE_SHA,secrets);claude_raw,claude=load(claude_zip,CLAUDE_SHA,secrets)
    selections=[
        ('语音候选/Gemini/gemini_account.sh',base,'用户脚本_待人工验收/gemini_account.sh','base'),
        ('语音候选/混元/hunyuan_account.sh',base,'用户脚本_待人工验收/hunyuan_account.sh','base'),
        ('语音候选/Claude/claude_account.sh',claude,'用户脚本_待人工验收/claude_account.sh','claude'),
        ('仅登录研究_无法语音/国内千问/qianwen_account.sh',base,'研究_仅登录无语音/qianwen_account.sh','base'),
        ('仅登录研究_无法语音/元宝/yuanbao_login_test.sh',base,'研究_仅登录无语音/yuanbao_login_test.sh','base')]
    codecs={'base':base['构建组件/provider-codec-tencent'],'claude':claude['构建组件/provider-codec-claude']}
    for _,original,name,kind in selections:
        if embedded_codec(original[name])!=codecs[kind]:raise ValueError('embedded codec identity differs: '+name)
        if secret_hits(codecs[kind],secrets) or generic_secret(codecs[kind]):raise ValueError('private content in decoded codec')
    reports={}
    with tempfile.TemporaryDirectory(prefix='lx06-provider-test3-') as temporary:
        tree=Path(temporary)
        for kind in ('base','claude'):
            codec=tree/('codec-'+kind);codec.write_bytes(codecs[kind]);scripts=[]
            for label,original,name,owner in selections:
                if owner!=kind:continue
                path=tree/Path(name).name;path.write_bytes(original[name]);scripts.append(path)
            reports[kind]=verify(image,codec,scripts)
    members={};lineage={};overrides=[]
    def add(name,raw,origin=None):
        if name in members:raise ValueError('duplicate new member: '+name)
        if secret_hits(raw,secrets) or generic_secret(raw):raise ValueError('private new member: '+name)
        members[name]=raw
        if origin:lineage[name]=origin
    for label,original,name,kind in selections:
        add('用户脚本/'+label,original[name],dict(bundle_sha256=BASE_SHA if kind=='base' else CLAUDE_SHA,member=name,sha256=sha(original[name]),unchanged=True))
    for kind,data in (('base',base),('claude',claude)):
        for name,raw in data.items():
            if not name.startswith('源码/'):continue
            if name in members:
                if members[name]==raw:continue
                if name!='源码/runtime/model-adapter/providers/claude/README.md' or kind!='claude':raise ValueError('unreviewed source conflict: '+name)
                overrides.append(dict(path=name,old_sha256=sha(members[name]),new_sha256=sha(raw),reason='Replace pre-candidate Claude assessment with implemented candidate handoff; old bytes remain in pinned original ZIP'))
                del members[name];lineage.pop(name,None)
            add(name,raw,dict(bundle_sha256=BASE_SHA if kind=='base' else CLAUDE_SHA,member=name,sha256=sha(raw),unchanged=True))
    add('源码/scripts/package_provider_bundle.py',Path(__file__).read_bytes())
    add('构建组件/provider-codec-tencent',codecs['base'])
    add('构建组件/provider-codec-claude',codecs['claude'])
    for name,raw in base.items():
        if name.startswith('LICENSES/') or name=='第三方说明.md':add('来源与许可/test2/'+name,raw)
    add('来源与许可/Claude-UPSTREAM_NOTICE.md',claude['源码/runtime/model-adapter/providers/claude/UPSTREAM_NOTICE.md'])
    add('来源与验证/冻结原包/'+base_zip.name,base_raw)
    add('来源与验证/冻结原包/'+claude_zip.name,claude_raw)
    for kind,report in reports.items():add('来源与验证/test3-'+kind+'-packed-arm.json',(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    note=dict(schema='lx06-five-provider-test3-lineage-v1',source_zips=dict(test2=dict(name=base_zip.name,sha256=BASE_SHA),claude=dict(name=claude_zip.name,sha256=CLAUDE_SHA)),
              current_development_provider_bytes_read=False,uploads_mutated=False,source_overrides=overrides,members=lineage,
              real_account_acceptance=False,acoustic_acceptance=False,github_published=False)
    add('来源与验证/组合来源.json',(json.dumps(note,ensure_ascii=False,indent=2)+'\n').encode())
    add('README.md',('''# LX06 五个账号平台：独立测试包 test3

这是本地研究候选组合包，不是新固件。先看对应源码目录README，再上传对应脚本。
模型请求由音箱独立完成，手机/电脑只辅助正常授权；不使用用户API Key或电脑推理桥接。

| 目录 | 平台 | 已实现 | 仍未验证 |
| --- | --- | --- | --- |
| 用户脚本/语音候选 | Gemini | 官方Google Code Assist授权、身份/资格/模型、文字流与稳定语音壳 | 真实Google账号/资格、推理与声学 |
| 用户脚本/语音候选 | 混元 | 正常手机号会话、模型目录、文字流与稳定语音壳 | 真实账号/推理/声学；无跨轮TLS复用 |
| 用户脚本/语音候选 | Claude | 官方公开manual PKCE展码、身份/续期、模型、Messages SSE与稳定语音壳 | 独立客户端获准、真实订阅/推理/声学 |
| 用户脚本/仅登录研究_无法语音 | 国内千问 | qianwen.com国内手机号账号的正常APP扫码会话研究v3 | 真实登录及合法设备安全注册/刷新、签名chat和语音 |
| 用户脚本/仅登录研究_无法语音 | 元宝 | 官方手机号会话登录研究 | 真实登录、Qimei/Uskey安全状态、推理和语音 |

国内千问不是国际Qwen OAuth，不能把仅登录脚本当成可唤醒对话。此包不声称五个平台
都已完成语音。Claude授权页显示上游客户端Claude Code，填回完整“授权码#状态”；
未复制官方CLI billing头或system prompt，服务端拒绝必须如实处理。
三份语音候选都有登录→授权→配置三步扩展，模型来自实际接口，不保存密码/验证码。
当前语音来源仍是rc23稳定公共tail；实际rc24扩展解析通过不等于使用了rc24新音频链。

五个上传件来自两个已冻结原包，脚本原字节不变，test3再次对它们做实际rc24 ARM
扩展/settings隔离网络校验。已有fixtures的精确绑定见原包：test2提取源码6组62项；
Claude host17、实际ARM17、其ZIP提取源码17项。test3未重复全部旧fixtures。
原包ZIP逐字保留在来源与验证/冻结原包；其中历史README按当时状态，当前分类以本页为准。
来源原包中的混元仅登录备份不作为本包用户上传入口，避免与混元语音候选同时安装。
合并源码只用原包成员，唯一冲突是旧Claude说明由新Claude说明替换；双SHA在组合来源中。

本包包含完整相关源码、构建/fixture依赖、公开来源/许可和逐文件校验；不包含账号、
录音、模型、私人连接、闭源官方CLI、原始网页SDK、原厂库或固件。账号/推理/声学均
未自动验收，请按各平台README依次人工测试，遇到官方验证或限制不绕过。

This local research bundle contains three voice candidates and two login-only
experiments. Domestic qianwen.com is not international Qwen OAuth. Real-account,
server and acoustic acceptance remain unverified. It is not a firmware release.
''').encode('utf8'))
    add('GITHUB提交说明.md',('''# test3 本地组合包交接

本轮没有GitHub授权，没有commit、push、tag或Release。需用户明确要求后再公开。
保持两个输入冻结ZIP原字节、五上传件字节及来源/验证/许可；不得只交付shell或二进制。
若放入新版完整刷机包，路径为“用户脚本/账号平台测试”，同时保留本包README和完整
文件校验。不要把研究件伪称五平台语音已完成，不从脱敏归档覆盖私人开发源。
''').encode('utf8'))
    index={name:dict(bytes=len(raw),sha256=sha(raw)) for name,raw in members.items()}
    add('文件校验.json',(json.dumps(dict(schema='lx06-five-provider-test3-v1',voice_source_base_firmware='V20261031.1-rc23',
        verification_image_sha256=reports['base']['image_sha256'],voice_candidates=3,login_only=2,
        real_account_acceptance=False,github_published=False,files=index),ensure_ascii=False,indent=2)+'\n').encode())
    destination.mkdir(parents=True)
    for name,raw in members.items():
        path=destination/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for name,raw in members.items():z.writestr(name,raw)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or len(z.namelist())!=len(members) or set(z.namelist())!=set(members):raise ValueError('new ZIP CRC/member mismatch')
        for name,raw in members.items():
            if z.read(name)!=raw or (destination/name).read_bytes()!=raw:raise ValueError('new ZIP/directory mismatch: '+name)
    result=dict(archive=str(archive),bytes=archive.stat().st_size,sha256=sha(archive.read_bytes()),members_verified=len(members),
                immutable_inputs_verified=True,actual_packed_arm_scripts=5,voice_candidates=3,login_only=2,source_included=True,
                real_account_acceptance=False,device_deployed=False,github_published=False)
    sidecar.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-zip',required=True,type=Path)
    parser.add_argument('--claude-zip',required=True,type=Path)
    parser.add_argument('--image',required=True,type=Path)
    parser.add_argument('--destination',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(package(args.base_zip,args.claude_zip,args.image,args.destination),ensure_ascii=False))
