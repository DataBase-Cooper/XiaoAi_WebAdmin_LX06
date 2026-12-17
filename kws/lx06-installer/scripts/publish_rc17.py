"""Private rc17 packaging recipe. Never executes uploads, flashes or opens doors.

Run with Linux Python after building the Windows EXE and ARM clients. Inputs
include the immutable private rc16 ZIP (for vendor tools/personal script settings).
Public distribution is produced separately by export_github.py, never this ZIP.
"""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
from release_payloads import sha256, verify_scripts
from write_github_handoff import render

ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261030.1-rc17'
SOURCE=ROOT/'build/releases/LX06Installer-V20261030.1-rc16.zip'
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
    prior=json.loads((ROOT/'build/package-V20261030.1-rc16-verification.json').read_text('utf8'))
    assert sha256(SOURCE)==prior['installer']['sha256']
    RELEASE.mkdir()
    with zipfile.ZipFile(SOURCE) as z:
        old=json.loads(z.read('文件校验.json'))['files']
        assert set(z.namelist())==set(old)|{'文件校验.json'}
        for name,item in old.items():
            data=z.read(name);assert hashlib.sha256(data).hexdigest()==item['sha256'],name
            dest=RELEASE/name;assert dest.resolve().is_relative_to(RELEASE.resolve())
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    shutil.copy2(ROOT/'build'/('LX06Installer-'+VERSION+'.exe'),RELEASE/'LX06Installer.exe')
    for flavor in ('official','official-ssh','official-hooked'):
        for p in (IMAGES/flavor).iterdir():
            if p.is_file():shutil.copy2(p,RELEASE/flavor/p.name)
        meta=json.loads((RELEASE/flavor/'firmware.json').read_text('utf8'))
        assert meta['version']==VERSION and sha256(RELEASE/flavor/'root.squashfs')==meta['sha256']
    scripts=RELEASE/'用户脚本';scripts.mkdir(exist_ok=True)
    old_meta=json.loads((SOURCE.parent/'LX06Installer-V20261030.1-rc16/official-ssh/firmware.json').read_text('utf8'))
    identities=old_meta['companion_scripts']
    verify_scripts(scripts,identities)
    for name,item in old.items():
        if name.startswith('用户脚本/'):assert sha256(RELEASE/name)==item['sha256'],name
    meta_path=RELEASE/'official-ssh/firmware.json';meta=json.loads(meta_path.read_text('utf8'))
    for key in ('companion_scripts','account_scripts','default_barge_modes'):meta[key]=old_meta[key]
    meta_path.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n','utf8')
    for source,dest in [('docs/rc17-人工验收.md','人工验收.md'),('docs/rc17-人工验收.md','docs/rc17-人工验收.md')]:
        shutil.copy2(ROOT/source,RELEASE/dest)
    (RELEASE/'README.txt').write_text(f'LX06 {VERSION} 个人完整版\n\n解压所有文件后运行 LX06Installer.exe。保留全部驱动、工具及镜像目录。\n用户脚本由 Web88 按需上传，不随刷机自动安装。小智默认打断词，豆包默认人声；ChatGPT/Grok 在扩展中登录。\n用户脚本含个人配置，严禁直接公开本包。GitHub 使用单独脱敏的完整版。\n本版改善唤醒漏报、降低多词检测计算量，增加训练进度提示；建议保留 DATA，无需重录。未自动刷机，刷机首启待人工验收。详见人工验收.md 和 GITHUB提交说明.md。\n','utf8')
    assert {p.name for p in (RELEASE/'init-apps').iterdir()}=={'README.txt'}
    run(sys.executable,'scripts/sha256sums.py',RELEASE)
    (RELEASE/'GITHUB提交说明.md').write_text(render(RELEASE),'utf8',newline='\n')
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
