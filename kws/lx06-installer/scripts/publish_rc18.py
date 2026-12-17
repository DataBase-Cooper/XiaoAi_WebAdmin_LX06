"""Private rc18 packaging recipe. Never executes uploads, flashes or opens doors.

Run with Linux Python after building the Windows EXE and ARM clients. Inputs
include the immutable private rc17 ZIP (for vendor tools/personal script settings).
Public distribution is produced separately by export_github.py, never this ZIP.
"""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
from release_payloads import sha256, verify_scripts
from write_github_handoff import render

ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261030.1-rc18'
SOURCE=ROOT/'build/releases/LX06Installer-V20261030.1-rc17.zip'
RELEASE=SOURCE.parent/('LX06Installer-'+VERSION)
IMAGES=ROOT/'build'/('firmware-'+VERSION)

def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args],cwd=ROOT,check=True,**kwargs)

def index(folder):
    entries={p.relative_to(folder).as_posix():{'sha256':sha256(p),'bytes':p.stat().st_size}
             for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='文件校验.json'}
    (folder/'文件校验.json').write_text(json.dumps({'version':VERSION,'acceptance_complete':False,'files':entries},ensure_ascii=False,indent=2)+'\n','utf8')
    return entries

def archive(folder):
    target=folder.parent/(folder.name+'.zip'); assert not target.exists()
    entries=index(folder)
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for name in [*entries,'文件校验.json']:z.write(folder/name,name)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None and set(z.namelist())==set(entries)|{'文件校验.json'}
        for name,item in entries.items():
            with z.open(name) as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==item['sha256'],name
        assert not any(name.startswith('data/') for name in z.namelist())
    return {'name':target.name,'sha256':sha256(target),'bytes':target.stat().st_size,'members_verified':len(entries)+1}

def main():
    assert not RELEASE.exists(),'never overwrite a published package'
    prior=json.loads((ROOT/'build/package-V20261030.1-rc17-verification.json').read_text('utf8'))
    # rc17 private ZIP may have been archived externally; its indexed folder
    # is also accepted after checking every file, with no unlisted files copied.
    if SOURCE.exists():
        assert sha256(SOURCE)==prior['installer']['sha256']
        with zipfile.ZipFile(SOURCE) as z:
            old=json.loads(z.read('文件校验.json'))['files']
            assert set(z.namelist())==set(old)|{'文件校验.json'}
            source_data={name:z.read(name) for name in old}
    else:
        previous=SOURCE.with_suffix('')
        # with_suffix would strip the version's last dot segment; use name.
        previous=SOURCE.parent/SOURCE.name[:-4]
        old=json.loads((previous/'文件校验.json').read_text())['files']
        source_data={name:(previous/name).read_bytes() for name in old}
    for name,item in old.items():
        assert hashlib.sha256(source_data[name]).hexdigest()==item['sha256'],name
    RELEASE.mkdir()
    for name,data in source_data.items():
        dest=RELEASE/name;assert dest.resolve().is_relative_to(RELEASE.resolve())
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    del source_data
    shutil.copy2(ROOT/'build'/('LX06Installer-'+VERSION+'.exe'),RELEASE/'LX06Installer.exe')
    for flavor in ('official','official-ssh','official-hooked'):
        for p in (IMAGES/flavor).iterdir():
            if p.is_file():shutil.copy2(p,RELEASE/flavor/p.name)
        meta=json.loads((RELEASE/flavor/'firmware.json').read_text('utf8'))
        assert meta['version']==VERSION and sha256(RELEASE/flavor/'root.squashfs')==meta['sha256']
    scripts=RELEASE/'用户脚本';scripts.mkdir(exist_ok=True)
    old_meta=json.loads((SOURCE.parent/'LX06Installer-V20261030.1-rc17/official-ssh/firmware.json').read_text('utf8'))
    identities=old_meta['companion_scripts']
    verify_scripts(scripts,identities)
    for name,item in old.items():
        if name.startswith('用户脚本/'):assert sha256(RELEASE/name)==item['sha256'],name
    # Preserve embedded clients and personal defaults; use reviewed script updates.
    updated=ROOT/'build/用户脚本-20261030-扩展绑定码与卸载修复'
    for name in ('xz_watch.sh','grok_account.sh'):shutil.copy2(updated/name,scripts/name)
    chat=scripts/'chatgpt_account.sh';text=chat.read_text()
    if '# LX06-COPY-CODES: on' not in text:text=text.replace('#!/bin/sh\n','#!/bin/sh\n# LX06-COPY-CODES: on\n',1)
    voice=(ROOT/'runtime/model-adapter/account-voice.sh').read_text()
    text=text[:text.index('voice_worker() {')]+voice[voice.index('voice_worker() {'):]
    chat.write_text(text)
    for p in scripts.glob('*.sh'):run('sh','-n',p)
    identities={name:{**item,'sha256':sha256(scripts/name)} for name,item in identities.items()}
    verify_scripts(scripts,identities)
    old_meta['companion_scripts']=identities
    old_meta['account_scripts']={name:{**item,'sha256':sha256(scripts/name)} for name,item in old_meta['account_scripts'].items()}
    (scripts/'使用说明.md').write_text('用户脚本按需上传，不随刷机安装。小智默认打断词，豆包默认人声。小智扩展点击获取绑定码；Grok 扩展点击登录账户，验证码旁可复制。刷新浏览器加载新版页面。卸载账户脚本会清理本地授权，重装需登录。私人配置不得公开。\n','utf8')
    meta_path=RELEASE/'official-ssh/firmware.json';meta=json.loads(meta_path.read_text('utf8'))
    for key in ('companion_scripts','account_scripts','default_barge_modes'):meta[key]=old_meta[key]
    meta_path.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n','utf8')
    for source,dest in [('docs/rc18-人工验收.md','人工验收.md'),('docs/rc18-人工验收.md','docs/rc18-人工验收.md')]:
        shutil.copy2(ROOT/source,RELEASE/dest)
    (RELEASE/'README.txt').write_text(f'LX06 {VERSION} 个人完整版\n\n解压所有文件后运行 LX06Installer.exe。保留全部驱动、工具及镜像目录。\n用户脚本由 Web88 按需上传，不随刷机自动安装。小智默认打断词，豆包默认人声；ChatGPT/Grok 在扩展中登录。\n用户脚本含个人配置，严禁直接公开本包。GitHub 使用单独脱敏的完整版。\n本版集成多词唤醒判定、统一日志、脚本调用开关、验证码复制及卸载清理修复；建议保留 DATA，无需重录。未自动刷机，刷机首启待人工验收。详见人工验收.md 和 GITHUB提交说明.md。\n','utf8')
    for p in (ROOT/'docs').glob('*followup.md'):shutil.copy2(p,RELEASE/'docs'/p.name)
    shutil.copy2(ROOT/'docs/rc18-development-handoff.md',RELEASE/'docs/rc18-development-handoff.md')
    assert {p.name for p in (RELEASE/'init-apps').iterdir()}=={'README.txt'}
    run(sys.executable,'scripts/sha256sums.py',RELEASE)
    (RELEASE/'GITHUB提交说明.md').write_text('本版仅生成本地测试包。未经用户再次明确授权，禁止提交、推送、打标签或创建 GitHub Release。\n\n'+render(RELEASE),'utf8',newline='\n')
    installer=archive(RELEASE)
    fw=RELEASE.parent/('LX06Firmware-'+VERSION);assert not fw.exists();fw.mkdir()
    for flavor in ('official','official-ssh'):shutil.copytree(RELEASE/flavor,fw/flavor)
    shutil.copytree(scripts,fw/'用户脚本');shutil.copytree(RELEASE/'docs',fw/'docs')
    for name in ('人工验收.md','GITHUB提交说明.md'):shutil.copy2(RELEASE/name,fw/name)
    firmware=archive(fw)
    report={'version':VERSION,'installer':installer,'firmware':firmware,'scripts':identities,'default_barge_modes':meta['default_barge_modes'],'flashed':False,'acceptance_complete':False}
    (ROOT/'build'/('package-'+VERSION+'-verification.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
