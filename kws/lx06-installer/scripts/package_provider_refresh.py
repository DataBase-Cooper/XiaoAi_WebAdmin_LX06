"""Create immutable test4: frozen test3 + the reviewed Qianwen v4 upload.

No device, provider, account script, Git or firmware operation is performed.
The extracted source must rebuild Qianwen byte-for-byte and pass its 25 offline
fixtures; the five actual uploads are checked by the explicit image's ARM tools.
"""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

from export_github import ROOT, generic_secret, private_values, secret_hits
from package_provider_bundle import load

BASE_SHA='32b7fe1f674553fb28c11841032aef0b79924a5981f232afc73e68e63973114e'
QW_SHA='4dd161dc6e64885025903d82d9b396060dbd29ed09035cb0ee31ef1ca412e3fc'
QW_REPORT_SHA='3668e5a306cdb00d7c3171515afedd271d09b7e48865dacebb4e5221740c3d72'
QW_MEMBER='用户脚本/仅登录研究_无法语音/国内千问/qianwen_account.sh'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def package(base_zip,qianwen,image,destination):
    archive=destination.parent/(destination.name+'.zip');sidecar=destination.parent/(destination.name+'-verification.json')
    if any(p.exists() for p in (destination,archive,sidecar)):raise FileExistsError('Never replace an existing bundle, archive or evidence')
    secrets=private_values(ROOT/'build/releases/LX06Installer-V20261031.1-rc23')
    scans={'leaf_members':0,'nested_archives':0,'total_leaf_bytes':0}
    def private_scan(raw,name,depth=0):
        if depth>4 or len(raw)>8*1024*1024:raise ValueError('bounded privacy scan rejected member: '+name)
        if secret_hits(raw,secrets) or generic_secret(raw):raise ValueError('private member rejected: '+name)
        if raw[:4]==b'PK\x03\x04':
            scans['nested_archives']+=1
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if z.testzip() is not None or len(z.namelist())!=len(set(z.namelist())):raise ValueError('nested ZIP integrity failed')
                for n in z.namelist():private_scan(z.read(n),name+'/'+n,depth+1)
        else:
            scans['leaf_members']+=1;scans['total_leaf_bytes']+=len(raw)
            if scans['total_leaf_bytes']>128*1024*1024:raise ValueError('privacy scan aggregate limit')
    raw,base=load(base_zip,BASE_SHA,secrets)
    report_raw=(qianwen/'report.json').read_bytes()
    if sha(report_raw)!=QW_REPORT_SHA:raise ValueError('reviewed Qianwen report identity changed')
    report=json.loads(report_raw);upload=(qianwen/'qianwen_account.sh').read_bytes()
    if sha(upload)!=QW_SHA or report['candidate']['sha256']!=QW_SHA:raise ValueError('Qianwen upload identity changed')
    if not(report['host_tests']==dict(passed=True,count=25,log_sha256=report['host_tests']['log_sha256']) and report['actual_arm_parser_passed'] and
       not report['real_provider_requests'] and not report['voice_acceptance'] and not report['account_login_acceptance']):raise ValueError('Qianwen evidence contract differs')
    if sha((qianwen/'actual-arm-parser.json').read_bytes())!=report['actual_arm_parser_report_sha256'] or sha((qianwen/'unittest.log').read_bytes())!=report['host_tests']['log_sha256']:raise ValueError('Qianwen evidence hashes differ')
    members={n:v for n,v in base.items() if n not in ('文件校验.json','README.md','GITHUB提交说明.md')}
    overrides=[];source_origins={}
    def add(name,value,origin,replace=False):
        if name in members and members[name]!=value:
            if not replace:raise ValueError('unreviewed source conflict: '+name)
            overrides.append(dict(path=name,old_sha256=sha(members[name]),new_sha256=sha(value),reason=origin))
        members[name]=value;source_origins[name]=dict(sha256=sha(value),origin=origin)
    unchanged={n:sha(v) for n,v in members.items() if n.startswith('用户脚本/') and n!=QW_MEMBER}
    if len(unchanged)!=4:raise ValueError('expected exactly four unchanged platform uploads')
    add(QW_MEMBER,upload,'reviewed immutable domestic Qianwen session-v4 attempt2',True)
    for item in report['source_inputs']:
        p=ROOT/item['path'];value=p.read_bytes()
        if sha(value)!=item['sha256']:raise ValueError('reviewed source input changed: '+item['path'])
        add('源码/'+item['path'],value,'Qianwen v4 report pinned source '+item['sha256'],True)
    add('源码/scripts/package_provider_refresh.py',Path(__file__).read_bytes(),'this immutable test4 packaging implementation')
    add('来源与验证/冻结原包/'+base_zip.name,raw,'unaltered test3 input '+BASE_SHA)
    add('来源与验证/test3-README.md',base['README.md'],'unaltered prior classification; superseded by root README')
    for name in ('report.json','actual-arm-parser.json','unittest.log'):
        add('来源与验证/国内千问v4-原验证/'+name,(qianwen/name).read_bytes(),'reviewed immutable Qianwen attempt2 evidence')
    codec=members['构建组件/provider-codec-tencent']
    if sha(codec)!=report['codec']['sha256']:raise ValueError('Qianwen and test3 codec mismatch')
    packed={};fixture_summary={}
    with tempfile.TemporaryDirectory(prefix='lx06-provider-test4-') as temporary:
        tree=Path(temporary);source=tree/'source'
        for name,value in members.items():
            if name.startswith('源码/'):
                p=source/name[len('源码/'):];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value)
        provider=source/'runtime/model-adapter/providers';v4=provider/'qianwen/session-v4'
        cp=tree/'provider-codec-tencent';cp.write_bytes(codec)
        regenerated=tree/'qianwen-regenerated.sh'
        subprocess.run([sys.executable,str(v4/'build_qianwen.py'),str(regenerated),'--codec',str(cp)],check=True,capture_output=True,timeout=30)
        if regenerated.read_bytes()!=upload:raise ValueError('extracted source failed byte-exact Qianwen rebuild')
        result=subprocess.run(['unshare','-n',sys.executable,'-m','unittest','discover','-s',str(v4),'-p','test_qianwen_v4.py','-v'],capture_output=True,timeout=120)
        output=result.stdout+result.stderr;count=re.search(rb'Ran (\d+) tests',output)
        if result.returncode or count is None or int(count[1])!=25:raise ValueError('extracted-source Qianwen fixtures failed')
        add('来源与验证/test4-千问提取源码-fixtures.log',output,'fresh disconnected test4 extracted-source fixtures; synthetic identities only')
        fixture_summary=dict(count=25,passed=True,network_namespace_isolated=True,byte_exact_upload_rebuilt=True,real_provider_requests=False)
        verifier=module('test4_packed_verifier',provider/'verify_uploads_arm.py')
        for kind,codec_name in (('tencent','provider-codec-tencent'),('claude','provider-codec-claude')):
            cp=tree/codec_name;cp.write_bytes(members['构建组件/'+codec_name]);scripts=[]
            for name,value in members.items():
                if not name.startswith('用户脚本/'):continue
                if (name.endswith('/claude_account.sh'))!=(kind=='claude'):continue
                if verifier.embedded_codec(value)!=cp.read_bytes():raise ValueError('embedded ARM codec differs')
                p=tree/Path(name).name;p.write_bytes(value);subprocess.run(['sh','-n',p],check=True,capture_output=True);scripts.append(p)
            packed[kind]=verifier.verify(image,cp,scripts)
            add('来源与验证/test4-'+kind+'-packed-arm.json',(json.dumps(packed[kind],ensure_ascii=False,indent=2)+'\n').encode(),'fresh actual-upload ARM parser/settings check; scripts never executed')
    if any(sha(members[n])!=v for n,v in unchanged.items()):raise ValueError('an unchanged upload was modified')
    note=dict(schema='lx06-five-provider-test4-lineage-v1',base_test3_sha256=BASE_SHA,qianwen_v4_report_sha256=QW_REPORT_SHA,
       qianwen_upload_sha256=QW_SHA,unchanged_uploads=unchanged,source_overrides=overrides,source_origins=source_origins,
       extracted_source_qianwen=fixture_summary,voice_candidates=3,login_only=2,real_account_acceptance=False,acoustic_acceptance=False,
       firmware_modified=False,formal_rc24_packager_modified=False,device_access=False,github_published=False)
    add('来源与验证/test4-组合来源.json',(json.dumps(note,ensure_ascii=False,indent=2)+'\n').encode(),'current test4 lineage')
    add('README.md',README.encode(),'current test4 handoff and truthful classification')
    add('GITHUB提交说明.md',GITHUB.encode(),'local-only publication handoff')
    for name,value in list(members.items()):private_scan(value,name)
    privacy=dict(schema='lx06-provider-test4-privacy-v1',passed=True,known_private_value_hits=0,generic_private_value_hits=0,
                 decoded_codecs_scanned=True,nested_archives_scanned=True,**scans)
    add('来源与验证/test4-隐私扫描.json',(json.dumps(privacy,ensure_ascii=False,indent=2)+'\n').encode(),'bounded recursive scan of all members and uncompressed nested archives')
    index={n:dict(bytes=len(v),sha256=sha(v)) for n,v in members.items()}
    add('文件校验.json',(json.dumps(dict(schema='lx06-five-provider-test4-v1',voice_candidates=3,login_only=2,
        voice_source_base_firmware='V20261031.1-rc23',verification_image_sha256=packed['tencent']['image_sha256'],
        real_account_acceptance=False,github_published=False,files=index),ensure_ascii=False,indent=2)+'\n').encode(),'complete membership index')
    destination.mkdir(parents=True)
    for name,value in members.items():
        p=destination/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value)
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for name,value in members.items():z.writestr(name,value)
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None or set(z.namelist())!=set(members) or len(z.namelist())!=len(members):raise ValueError('final ZIP integrity differs')
        for name,value in members.items():
            if z.read(name)!=value or (destination/name).read_bytes()!=value:raise ValueError('final ZIP and directory differ')
    result=dict(archive=str(archive),sha256=sha(archive.read_bytes()),bytes=archive.stat().st_size,members_verified=len(members),
      base_test3_sha256=BASE_SHA,qianwen_upload_sha256=QW_SHA,unchanged_platform_uploads=4,actual_packed_arm_scripts=5,
      extracted_qianwen_fixture_count=25,voice_candidates=3,login_only=2,source_included=True,privacy_scan_passed=True,
      real_account_acceptance=False,device_deployed=False,firmware_modified=False,formal_rc24_packager_modified=False,github_published=False)
    sidecar.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    if sha(base_zip.read_bytes())!=BASE_SHA or sha((qianwen/'report.json').read_bytes())!=QW_REPORT_SHA:raise ValueError('immutable inputs changed')
    return result

README='''# LX06 五个账号平台：独立测试包 test4

本包用于人工测试，不是新固件。保留test3的Claude、Gemini、混元、元宝四个上传件原字节，仅把国内千问升级为已经过25项离线检查的session-v4 attempt2。四平台SHA与千问新SHA在“来源与验证/test4-组合来源.json”；旧test3及其来源ZIP均原样保留，不覆盖旧版本。

| 分类 | 平台 | 当前范围 | 人工验收仍缺 |
| --- | --- | --- | --- |
| 语音候选 | Gemini | Google Code Assist授权、模型目录、文字流和rc23公共语音壳 | 用户账号/资格、推理、真实声学 |
| 语音候选 | 混元 | 正常手机号会话、模型目录、文字流和rc23公共语音壳 | 用户账号、推理、真实声学；尚无跨轮TLS复用 |
| 语音候选 | Claude | 官方公开manual PKCE、身份/续期、模型、Messages SSE和rc23公共语音壳 | 独立客户端是否获准、订阅、推理、真实声学 |
| 仅登录研究，无法语音 | 国内千问 | qianwen.com国内手机号账户的APP请求等待与身份检查研究v4 | 真实APP确认、音箱Cookie续期、合法设备注册与安全状态、推理和语音 |
| 仅登录研究，无法语音 | 元宝 | 官方手机号会话研究 | 真实登录、Qimei/Uskey、推理和语音 |

国内千问不是国际Qwen OAuth。先在官方千问APP登录国内手机号账户，再按扩展“准备请求→APP确认→身份结果”操作。官方确认页依赖APP的Hybrid/Ucc账户桥，普通手机浏览器能否批准并未证实。重复点击复用有效请求；短暂网络错误保留等待；本机180秒截止后不接受迟到成功；取消失败如实提示服务器请求可能仍有效。官网按钮只打开官网，不新建登录请求。

当前通用扩展没有QR/image控件。本脚本只显示音箱本次官方确认链接，不能把官网另生成的二维码当作这次请求，也不使用第三方二维码服务。受控APP扫码方法与限制见“源码/runtime/model-adapter/providers/qianwen/session-v4/APP_AUTH_TEST_PLAN_20261101.md”。身份检查通过仍不代表千问推理或语音完成。

三份语音候选保留登录→授权→配置扩展流程；模型来自实际接口，不保存密码和验证码。Claude授权页面仍可能显示上游客户端Claude Code，需按官方manual流程回填完整“授权码#状态”。四个未变平台沿用test3验收边界，不虚称此次重新跑过它们全部历史fixtures。语音公共tail仍为rc23；在rc24的ARM解析通过，不代表已经使用rc24的新音频链。

本次从最终包的“源码”提取目录重新生成千问，逐字节匹配上传件，并断网运行25项实际shell/C fixtures；五个最终上传件都经过指定镜像的实际ARM扩展与settings检查，上传件本身没有运行。旧包已有各平台fixtures和完整依赖保留。源码提取后可在Linux/WSL中执行：

```sh
cd 源码
sudo unshare -n python3 -m unittest discover \\
  -s runtime/model-adapter/providers/qianwen/session-v4 \\
  -p test_qianwen_v4.py -v
```

重建千问使用同源build_qianwen.py与包内“构建组件/provider-codec-tencent”；该ARM codec的SHA为e0009993dc8f14e0bc23a7afeffc0444f69ab38ca62892648f564784303f2e04。ARM验证还需显式指定本地镜像和root/chroot/qemu环境，不包含原厂库、固件、闭源CLI或私人账号。全部成员含字节数/SHA256；隐私检查包括嵌入解码codec及嵌套ZIP解压内容。未部署音箱、未访问真实平台、未提交GitHub，正式rc24打包器未改。

This local test4 bundle preserves four test3 uploads byte-for-byte and updates only domestic qianwen.com to the reviewed session-v4 research candidate. It still contains three voice candidates and two login-only experiments. Qianwen APP approval, lawful speaker-owned renewable sessions/security registration, inference and acoustics remain unverified. It is not a five-platform voice release.
'''
GITHUB='''# test4 本地测试包交接

本轮没有GitHub发布授权，未commit、push、tag或Release。正式rc24打包入口没有修改；根代理审阅后决定是否纳入新版完整刷机包。

经明确授权提交时，保留整个test4目录或ZIP、同名-verification.json、全部源码、fixtures、来源/许可、冻结输入ZIP与文件校验；不能只交付五个shell。不得覆盖test3、把研究脚本宣传为完整语音，或从公开脱敏包覆盖私人开发源。
'''
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base-zip',required=True,type=Path);p.add_argument('--qianwen-candidate',required=True,type=Path)
    p.add_argument('--image',required=True,type=Path);p.add_argument('--destination',required=True,type=Path)
    a=p.parse_args();print(json.dumps(package(a.base_zip,a.qianwen_candidate,a.image,a.destination),ensure_ascii=False))
