"""Build three audited images in isolation; never flash or overwrite originals."""
import hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261029.1-rc13'
SOURCE=ROOT/'build/releases/LX06Installer-V20261029.1-rc10-ui1'
OUT=ROOT/'build'/('firmware-'+VERSION)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert not OUT.exists(),'preserve prior output'
    old=json.loads((SOURCE/'文件校验.json').read_text())
    test=json.loads((ROOT/'build/did-width-fix/test-result.json').read_text())
    device=json.loads((ROOT/'build/did-width-fix/device-test.json').read_text())
    assert test['pass'] and device['pass']
    fix=ROOT/'build/did-width-fix/did-width-fix.so';assert sha(fix)==test['fix_sha256']
    asr=ROOT/'build/dual-mode-firmware'
    meta=json.loads((asr/'firmware.json').read_text());assert sha(asr/'root.squashfs')==meta['sha256']
    OUT.mkdir()
    for flavor in ('official','official-ssh','official-hooked'):
        dest=OUT/flavor;dest.mkdir()
        base=asr/'root.squashfs' if flavor=='official-ssh' else SOURCE/flavor/'root.squashfs'
        if flavor!='official-ssh':assert sha(base)==old['files'][flavor+'/root.squashfs']['sha256']
        with tempfile.TemporaryDirectory(prefix='lx06-rc13-') as td:
            tree=Path(td)/'root'
            subprocess.run(['unsquashfs','-q','-d',str(tree),str(base)],check=True,stdout=subprocess.DEVNULL)
            before={p.relative_to(tree).as_posix():sha(p) for p in tree.rglob('*') if not p.is_symlink() and p.is_file()}
            assert sha(tree/'usr/bin/miio_helper')==test['stock_helper_sha256']
            lib=tree/'usr/lib/lx06/did-width-fix.so';lib.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(fix,lib);lib.chmod(0o755)
            init=tree/'etc/init.d/miio';s=init.read_text()
            anchor='    procd_set_param command /usr/bin/miio_helper'
            assert s.count(anchor)==1 and 'LD_PRELOAD' not in s
            init.write_text(s.replace(anchor,anchor+'\n    procd_set_param env LD_PRELOAD=/usr/lib/lx06/did-width-fix.so'))
            support={'version':1,'base_helper_sha256':test['stock_helper_sha256'],'library_sha256':sha(lib),
                'scope':'miio_helper response_dinfo did only','atoi_return_pc':'0x1e670','json_return_pc':'0x1e680',
                'identity_source':'original call-site string','json_type':'signed int64','writes_data':False}
            mp=tree/'usr/share/lx06/did-width-fix.json';mp.parent.mkdir(parents=True,exist_ok=True)
            mp.write_text(json.dumps(support,indent=2)+'\n');mp.chmod(0o644)
            expected={'etc/init.d/miio'}
            if flavor=='official-ssh':
                (tree/'lx06-firmware-version').write_text(VERSION+'\n')
                wpath=tree/'usr/lib/lx06/wake-stack.json';wake=json.loads(wpath.read_text())
                wake['did_width_fix']=support
                guide='usr/share/lx06/control-word-asr.md'
                shutil.copyfile(ROOT/'docs/20261029-双模式控制词识别.md',tree/guide)
                wake['files'][guide]=sha(tree/guide)
                wake['control_word_asr']['repeated_controls']='reply-scoped final recognition; idempotent cancellation'
                for name in ('etc/init.d/miio','usr/lib/lx06/did-width-fix.so','usr/share/lx06/did-width-fix.json'):
                    wake['files'][name]=sha(tree/name)
                wpath.write_text(json.dumps(wake,indent=2)+'\n')
                expected|={'lx06-firmware-version','usr/lib/lx06/wake-stack.json',guide}
                assert sha(tree/'usr/lib/lx06/wakeword/wakeword_template')==meta['mfcc_binary_sha256']
                assert sha(tree/'usr/lib/lx06/xiaoai/control-asr-bridge.so')=='20ae3da7fa2db50298c915f0ea55812170402274e88c9bd030e6fc762d50e011'
                assert not (tree/'data/lx06').exists() and not (tree/'data/wakeword').exists() and not (tree/'lx06-init.d').exists()
            changed={name for name,digest in before.items() if sha(tree/name)!=digest}
            assert changed==expected,changed
            added={p.relative_to(tree).as_posix() for p in tree.rglob('*') if not p.is_symlink() and p.is_file()}-set(before)
            assert added=={'usr/lib/lx06/did-width-fix.so','usr/share/lx06/did-width-fix.json'},added
            image=dest/'root.squashfs'
            subprocess.run(['mksquashfs',str(tree),str(image),'-noappend','-comp','xz','-b','131072',
                '-tailends','-no-xattrs','-no-exports','-all-root','-processors','2','-no-progress'],check=True,stdout=subprocess.DEVNULL)
            assert image.stat().st_size<=41943040
            audit={'version':VERSION,'flavor':flavor,'base_sha256':sha(base),'sha256':sha(image),'bytes':image.stat().st_size,
                'changed_files':{k:sha(tree/k) for k in sorted(changed|added)},'other_original_files_identical':True,
                'flashed':False,'large_did_cloud_device_tested':False}
            (dest/'image-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
        metadata=dict(meta) if flavor=='official-ssh' else {}
        if flavor=='official-ssh':
            clients={'doubao_watch.sh':ROOT/'runtime/doubao/build/doubao-client',
                'xz_watch.sh':ROOT.parent/'scratch/xz-client-rewrite/build/armhf/xz_client'}
            metadata['companion_scripts']={name:{'sha256':sha(ROOT/'build/private-doubao/xiaomi-candidate'/name),
                'client_sha256':sha(client)} for name,client in clients.items()}
            metadata['repeated_control_fix']=1
        metadata.update(version=VERSION,sha256=sha(image),flavor=flavor,did_width_fix=1,base_official_version='1.94.13',
            acceptance_complete=False,channel='manual-test',release_notes='docs/rc13-人工验收.md')
        (dest/'firmware.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({'flavor':flavor,'sha256':sha(image),'bytes':image.stat().st_size}),flush=True)
if __name__=='__main__':main()
