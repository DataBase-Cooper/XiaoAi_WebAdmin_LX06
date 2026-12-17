"""Complete local rc22 candidate from immutable rc21. Never deploy or publish."""
from __future__ import annotations
import hashlib
import json
import shutil
import subprocess
import zipfile
from package_rc19 import ROOT,GO,sha,json_file
from sanitize_script_payloads import decode,payload_groups

VERSION='V20261031.1-rc22'
BASE_VERSION='V20261031.1-rc21'
CHANGES={'usr/sbin/lx06webd','usr/lib/lx06/script-settings','usr/lib/lx06/web/index.html',
         'lx06-firmware-version','usr/lib/lx06/wake-stack.json'}


def main():
    baseline=ROOT/'build/releases'/('LX06Installer-'+BASE_VERSION)
    release=baseline.parent/('LX06Installer-'+VERSION)
    archive=release.parent/(release.name+'.zip')
    images=ROOT/'build'/('firmware-'+VERSION)
    scripts=ROOT/'build/rc22-scripts'
    assert not release.exists() and not archive.exists(),'never overwrite a candidate'
    files=json.loads((baseline/'文件校验.json').read_text('utf8'))['files']
    for name,entry in files.items():
        path=baseline/name
        assert path.resolve().is_relative_to(baseline.resolve()) and not name.startswith('data/')
        assert sha(path)==entry['sha256'] and path.stat().st_size==entry['bytes'],name
    companion=sorted(scripts.glob('*.sh'));assert len(companion)==6
    client=ROOT.parent/'scratch/xz-client-rewrite/build/armhf/xz_client'
    data=(scripts/'xz_watch.sh').read_bytes()
    assert decode(payload_groups(data)[b'$WORK/xz_client.gz'])==client.read_bytes()
    assert sha(client).encode() in data and b'XZ_INPUT_GAIN_DB' in client.read_bytes()
    check=json.loads((images/'extension-verification.json').read_text('utf8'))
    assert check['version']==VERSION and check['actual_packed_arm_binary'] and check['decimal_controls']['save_show_exec'] and check['arm_gain_unit']
    image_info={}
    for flavor in ('official','official-ssh','official-hooked'):
        image=images/flavor/'root.squashfs'
        meta=json.loads((images/flavor/'firmware.json').read_text('utf8'))
        audit=json.loads((images/flavor/'image-audit.json').read_text('utf8'))
        assert meta['version']==VERSION and meta['sha256']==sha(image)==audit['sha256']
        assert audit['base_sha256']==files[flavor+'/root.squashfs']['sha256']
        if flavor=='official-ssh':
            assert meta['internal_web_version']==VERSION and set(audit['changed_files'])==CHANGES
            assert audit['file_modes_nodes_links_verified'] and audit['other_original_files_identical']
        else:assert not audit['changed_files'] and sha(image)==files[flavor+'/root.squashfs']['sha256']
        image_info[flavor]={'sha256':sha(image),'bytes':image.stat().st_size,'changed_files':sorted(audit['changed_files'])}
    exe=ROOT/'build'/('LX06Installer-'+VERSION+'.exe')
    subprocess.run([str(GO),'build','-trimpath','-ldflags',
        '-H=windowsgui -X main.version='+VERSION+' -X main.buildDate=2026-10-31','-o',str(exe),'.'],cwd=ROOT,check=True)
    assert subprocess.check_output([str(exe),'-version'],text=True).strip()==VERSION
    release.mkdir()
    for name in files:
        output=release/name;output.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(baseline/name,output)
    shutil.copy2(exe,release/'LX06Installer.exe')
    for flavor in image_info:
        for path in (images/flavor).iterdir():
            if path.is_file():shutil.copy2(path,release/flavor/path.name)
    for path in companion:shutil.copy2(path,release/'用户脚本'/path.name)
    (release/'用户脚本/使用说明.md').write_text(
        '# rc22 配套脚本（私人配置）\n\n先刷本版增强固件，再上传所需脚本，避免旧固件不认识新步骤声明。'
        '小智默认关键词打断，豆包默认人声打断；已保存配置优先。ChatGPT/Grok/DeepSeek需本人登录，'
        '账号和登录不放进固件。door_open.sh内容未改，上传/运行前由用户确认私人门控设置。'
        '本目录含私人值，禁止公开上传；Git使用对应版本的脱敏模板。\n','utf8',newline='\n')
    note=ROOT/'docs/rc22-controls-input-gain.md'
    for name in ('人工验收.md','刷机软件更新说明.md','docs/rc22-controls-input-gain.md'):shutil.copy2(note,release/name)
    shutil.copy2(images/'extension-verification.json',release/'docs/rc22-extension-verification.json')
    metadata={'installer_version':VERSION,'firmware_version':VERSION,'base_installer_version':BASE_VERSION,
              'rc_sequence':'continuous across dates; next rc23','images':image_info,
              'xiaozhi_client_sha256':sha(client),'embedded_client_verified':True,
              'flashed':False,'acceptance_complete':False,'published':False}
    json_file(release/'installer-release.json',metadata)
    (release/'README.txt').write_text(
        f'LX06 {VERSION} 个人完整版 · 本地候选\n\n'
        '完整解压后运行 LX06Installer.exe，保留驱动、工具和镜像目录。\n'
        '本版加入小智连续增益滑块及统一扩展控件，继承rc21多词唤醒和分步配置修复。\n'
        '增强固件和配套脚本需一起更新；旧录音按新校准策略复核，未通过会提示重录。\n'
        '标准官方镜像字节保持rc21。没有自动刷机、清DATA或更改您的当前账号。\n'
        '真实远距离/家庭长期背景及完整刷机验收仍待进行，详见人工验收.md。\n'
        '个人包包含私人脚本，禁止公开上传。尚未获GitHub提交或发布授权。\n','utf8',newline='\n')
    (release/'GITHUB提交说明.md').write_text(f'''# {VERSION} · 源码与完整包提交交接

本版仅本地候选；没有提交、推送、打标签或发布授权。下版rc23，RC连续递增。历史发布目录/标签/资产不可覆盖。

1. 修改原开发目录，再运行 `scripts/export_github.py` 归集到本地Git项目。必须带上尚未提交的rc19驱动/布局、rc20 DATA确认/解析器修复，以及本版源码，不能只交EXE。
2. 本版入口见 `docs/rc22-controls-input-gain.md`：`hooks/webd/app-extension.h`/页面、`runtime/model-adapter/extension_flow.py`/账户及配对UI、`runtime/doubao`客户端/验证、`hooks/wakeword`检测/校准/脚本、`flash.go`重复回执显示、新增测试、`tools/build_rc22_images.py`、`scripts/prepare_rc22_scripts.py`、`replace_script_payload.py`、`sanitize_script_payloads.py`、`package_rc22.py`以及小智客户端 `input_gain.h`/`main.c`/Makefile/ARM构建脚本/增益及打断回归全部纳入。rc21未发布中间候选及其源码仍须保留。
3. `scripts/examples/user-scripts/{VERSION}/`保留六份脱敏脚本，包含小智、豆包、ChatGPT、Grok、DeepSeek、门控。`runtime/doubao/doubao_watch.sh.tpl`是必须导出的唯一占位符模板；其他私人模板排除。账号、Key、门控私人字段、录音、模型、设备日志、DATA和本个人ZIP禁止公开。
4. 中英文README、AGENTS、CHANGELOG、AI_HANDOFF、DEVELOPMENT、TESTING、OFFICIAL_IMAGES、SOURCE_FILES、source-manifest及`releases/release-{VERSION}.json`同步，写明设备已刷rc20、本版未刷、真实远场未验收、ChatGPT仍需手动回跳地址。
5. 获明确新授权后才做Git提交/推送/Release。公开资产必须是完整`LX06Installer-{VERSION}-GitHub.zip`、补充`LX06Firmware-{VERSION}-GitHub.zip`、SHA256SUMS和说明。不能只上传EXE；保留elevhelper、flash-tool/驱动、tools、两种可选镜像、元数据、完整校验和本文。
6. 运行`tools/audit_public_release.py`扫描源码、所有ZIP成员及解包固件；核对实际打包ARM的脚本声明/配置读取/模型目录检查。增强镜像相对rc21只允许本版审计列出的五路径变化，官方及隐藏镜像字节保持rc21。校准身份必须与二进制、watch、训练脚本、wake-stack一致。
7. 用原目录的`scripts/export_github.py --project <Git目录> --artifacts <全新公开产物目录> --version {VERSION} --resume`生成本地公开包；此命令不上传。后续仅补源码可用`--source-only --resume`，不能反向覆盖私人开发文件或覆盖已发布资产。

完整产物的校验以`文件校验.json`和构建验证报告为准。当前候选未刷机、未完成真人远场及清DATA整机验收，不得把离线模拟回归写成所有用户环境零误触。
''','utf8',newline='\n')
    for name,entry in files.items():
        if name.startswith(('flash-tool/','tools/')) or name=='elevhelper.exe':assert sha(release/name)==entry['sha256'],name
    for path in companion:assert sha(release/'用户脚本'/path.name)==sha(path)
    indexed={p.relative_to(release).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size}
             for p in sorted(release.rglob('*')) if p.is_file() and p.name!='文件校验.json'}
    json_file(release/'文件校验.json',{'version':VERSION,'firmware_version':VERSION,'user_scripts_included':True,
              'acceptance_complete':False,'files':indexed})
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for name in [*indexed,'文件校验.json']:z.write(release/name,name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist())==set(indexed)|{'文件校验.json'}
        for name,entry in indexed.items():
            with z.open(name) as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==entry['sha256'],name
    report={**metadata,'installer':{'name':archive.name,'sha256':sha(archive),'bytes':archive.stat().st_size,
                                   'members_verified':len(indexed)+1}}
    json_file(ROOT/'build'/('package-'+VERSION+'-verification.json'),report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
