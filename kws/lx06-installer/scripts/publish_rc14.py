"""Publish the audited local manual-test package; preserve older releases."""
import hashlib,json,re,shutil,subprocess,sys,zipfile
from pathlib import Path
from release_payloads import sha256,verify_scripts
ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261029.1-rc14'
SOURCE=ROOT/'build/releases/LX06Installer-V20261029.1-rc13'
SOURCE_ZIP=SOURCE.parent/(SOURCE.name+'.zip')
IMAGES=ROOT/'build'/('firmware-'+VERSION)
RELEASE=SOURCE.parent/('LX06Installer-'+VERSION)
ARCHIVE=RELEASE.parent/(RELEASE.name+'.zip')
GO=Path(r'C:\Users\developer\toolchains\go\bin\go.exe')

def run(*args,**kwargs):return subprocess.run([str(x) for x in args],cwd=ROOT,check=True,**kwargs)
def write_index(folder):
    files={p.relative_to(folder).as_posix():{'sha256':sha256(p),'bytes':p.stat().st_size}
        for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='文件校验.json'}
    (folder/'文件校验.json').write_text(json.dumps({'version':VERSION,'acceptance_complete':False,'files':files},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return files
def zip_verify(folder,archive):
    assert not archive.exists()
    files={p.relative_to(folder).as_posix():p for p in folder.rglob('*') if p.is_file()}
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for name,p in sorted(files.items()):z.write(p,name)
    index=json.loads((folder/'文件校验.json').read_text(encoding='utf-8'))['files']
    assert set(index)==set(files)-{'文件校验.json'}
    with zipfile.ZipFile(archive) as z:
        assert set(z.namelist())==set(files) and z.testzip() is None
        for name,p in files.items():
            with z.open(name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha256(p)
            if name in index:assert index[name]=={'sha256':sha256(p),'bytes':p.stat().st_size}
        assert not any(n.startswith('data/') for n in files)
    return len(files)
def main():
    assert not RELEASE.exists() and not ARCHIVE.exists(),'preserve old packages'
    checks=json.loads((ROOT/'build/repeated-control-verification.json').read_text(encoding='utf-8'))
    assert checks['host_doubao_tests']==24 and checks['host_xiaozhi_full_regression']
    assert all(r['same_connection_followup'] and r['one_goodbye'] and r['fresh_session'] for r in checks['mixed_acoustic'].values())
    for name,digest in checks['client_sha256'].items():
        metadata=json.loads((IMAGES/'official-ssh/firmware.json').read_text(encoding='utf-8'))
        assert metadata['companion_scripts'][name]['client_sha256']==digest
    assert sha256(SOURCE_ZIP)==json.loads((ROOT/'build/package-V20261029.1-rc13-verification.json').read_text(encoding='utf-8'))['zip_sha256']
    with zipfile.ZipFile(SOURCE_ZIP) as source_zip:
        old=json.loads(source_zip.read('文件校验.json'))
        assert set(source_zip.namelist())==set(old['files'])|{'文件校验.json'}
        for name,entry in old['files'].items():
            with source_zip.open(name) as content:
                assert hashlib.file_digest(content,'sha256').hexdigest()==entry['sha256'],name
    # Copy manifest-listed files only, never live browser data, cookies or logs.
    for flavor in ('official','official-ssh','official-hooked'):
        m=json.loads((IMAGES/flavor/'firmware.json').read_text(encoding='utf-8'))
        assert m['version']==VERSION and sha256(IMAGES/flavor/'root.squashfs')==m['sha256']
    run(GO,'vet','./...')
    executable=ROOT/'build'/('LX06Installer-'+VERSION+'.exe')
    run(GO,'build','-trimpath',f'-ldflags=-s -w -H=windowsgui -X main.version={VERSION} -X main.buildDate=2026-10-29','-o',executable,'.')
    assert subprocess.check_output([str(executable),'--version'],text=True).strip()==VERSION
    RELEASE.mkdir()
    with zipfile.ZipFile(SOURCE_ZIP) as source_zip:
        for name in old['files']:
            target=RELEASE/name
            assert target.resolve().is_relative_to(RELEASE.resolve())
            target.parent.mkdir(parents=True,exist_ok=True)
            with source_zip.open(name) as source, target.open('wb') as output:
                shutil.copyfileobj(source,output)
    shutil.copy2(executable,RELEASE/'LX06Installer.exe')
    for flavor in ('official','official-ssh','official-hooked'):
        for name in ('root.squashfs','firmware.json','image-audit.json'):
            shutil.copy2(IMAGES/flavor/name,RELEASE/flavor/name)
    metadata=json.loads((RELEASE/'official-ssh/firmware.json').read_text(encoding='utf-8'))
    candidates=ROOT/'build/private-doubao/xiaomi-candidate'
    verify_scripts(candidates,metadata['companion_scripts'])
    variants={}
    for mode,label in ((0,'打断词打断'),(1,'人声打断')):
        folder=RELEASE/'用户脚本'/label;folder.mkdir(exist_ok=True)
        variants[label]={}
        for name,expected in metadata['companion_scripts'].items():
            var='DB_BARGE_ANY' if name=='doubao_watch.sh' else 'XZ_BARGE_ANY'
            data=candidates.joinpath(name).read_text(encoding='utf-8')
            data,n=re.subn(r'^export '+var+r'=[^\n]*$',f'export {var}={mode}',data,flags=re.M)
            assert n==1
            (folder/name).write_text(data,encoding='utf-8',newline='\n')
            assert b'\r' not in (folder/name).read_bytes()
            script_path=(folder/name).resolve().as_posix()
            wsl_path='/mnt/'+script_path[0].lower()+script_path[2:]
            run('wsl','-d','Debian','--','sh','-n',wsl_path)
            variants[label][name]={'sha256':sha256(folder/name),'client_sha256':expected['client_sha256']}
        verify_scripts(folder,variants[label])
    for name in metadata['companion_scripts']:
        (RELEASE/'用户脚本'/name).unlink(missing_ok=True)
    metadata['companion_scripts']=variants['打断词打断'];metadata['script_variants']=variants
    (RELEASE/'official-ssh/firmware.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for source,target in [('README.txt','README.txt'),('docs/用户脚本使用说明.md','用户脚本/使用说明.md'),
            ('docs/rc14-人工验收.md','人工验收.md'),('docs/rc14-人工验收.md','docs/rc14-人工验收.md'),
            ('docs/20261029-DID位宽只读核查.md','docs/DID修复前核查.md')]:
        shutil.copy2(ROOT/source,RELEASE/target)
    shutil.copy2(ROOT/'build/did-width-fix/test-result.json',RELEASE/'docs/DID离线验证.json')
    shutil.copy2(ROOT/'build/did-width-fix/device-test.json',RELEASE/'docs/DID真机独立验证.json')
    shutil.copy2(ROOT/'build/repeated-control-verification.json',RELEASE/'docs/连续混合控制词验证.json')
    # Preserve user door script exactly and never execute it.
    assert sha256(RELEASE/'用户脚本/door_open.sh')==old['files']['用户脚本/door_open.sh']['sha256']
    assert {p.name for p in (RELEASE/'init-apps').iterdir()}=={'README.txt'}
    run(sys.executable,'scripts/sha256sums.py',RELEASE)
    for flavor in ('official','official-ssh','official-hooked'):
        p=RELEASE/flavor;fields=(p/'SHA256SUMS.txt').read_text().split()
        assert fields==[sha256(p/'root.squashfs'),str((p/'root.squashfs').stat().st_size),'root.squashfs']
    verify_scripts(RELEASE/'用户脚本/打断词打断',metadata['companion_scripts'])
    run(sys.executable,'scripts/write_github_handoff.py',RELEASE)
    write_index(RELEASE);members=zip_verify(RELEASE,ARCHIVE)
    fw=SOURCE.parent/('LX06Firmware-'+VERSION);assert not fw.exists();fw.mkdir()
    for flavor in ('official','official-ssh'):
        shutil.copytree(RELEASE/flavor,fw/flavor)
    shutil.copytree(RELEASE/'用户脚本',fw/'用户脚本')
    shutil.copytree(RELEASE/'docs',fw/'docs')
    shutil.copy2(RELEASE/'人工验收.md',fw/'人工验收.md')
    write_index(fw);fwzip=fw.parent/(fw.name+'.zip');firmware_members=zip_verify(fw,fwzip)
    # Only after both published artifacts verify, update development pointers.
    backup=ROOT/'build'/('before-'+VERSION);assert not backup.exists();backup.mkdir()
    for flavor in ('official','official-ssh','official-hooked'):
        for base in (ROOT,ROOT/'build'):
            destination=base/flavor;destination.mkdir(exist_ok=True)
            if base==ROOT:
                shutil.copytree(destination,backup/flavor,ignore=shutil.ignore_patterns('root.squashfs.*','*.bak'))
            for name in ('root.squashfs','firmware.json','SHA256SUMS.txt','version.txt','SOURCE.txt','image-audit.json'):
                shutil.copy2(RELEASE/flavor/name,destination/name)
    shutil.copy2(executable,ROOT/'build/LX06Installer.exe')
    companion=ROOT/'build'/('用户脚本-'+VERSION);assert not companion.exists()
    shutil.copytree(RELEASE/'用户脚本',companion)
    report={'version':VERSION,'release':str(RELEASE),'zip':str(ARCHIVE),'zip_sha256':sha256(ARCHIVE),
        'firmware_zip':str(fwzip),'firmware_zip_sha256':sha256(fwzip),'installer_members_verified':members,
        'firmware_members_verified':firmware_members,'script_variants':variants,'flashed':False,'acceptance_complete':False}
    (ROOT/'build'/('package-'+VERSION+'-verification.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
