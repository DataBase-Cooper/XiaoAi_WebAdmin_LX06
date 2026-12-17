"""Build rc18 from immutable rc17 images and current sources; never flash.

Requires WSL, squashfs-tools, ARM GCC and legitimately obtained vendor ABI
libraries. Only the explicit enhanced-image paths below may change. Upload
scripts/accounts remain outside ROM; platform-neutral helpers live in ROM.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'V20261030.1-rc18'
SOURCE = ROOT/'build/firmware-V20261030.1-rc17'
OUT = ROOT/'build'/('firmware-'+VERSION)
BIN = ROOT/'build/rc18-components'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(args, **kwargs):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True, **kwargs)


def main():
    assert not OUT.exists(), 'preserve prior images'
    BIN.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, LX06_LIB=str(ROOT/'build/model-adapter-v1/abi'), LX06_FW_VERSION=VERSION)
    run(['bash','scripts/build_webd_standalone.sh',BIN/'lx06webd'],env=env)
    for name in ('wakeword_template','wakeword_calibrate'):
        flags=['-DWW_MFCC=3'] if name=='wakeword_template' else []
        run(['arm-linux-gnueabihf-gcc','-O3','-mcpu=cortex-a53','-mfpu=neon-vfpv4','-static','-ffast-math',*flags,'-o',BIN/name,'hooks/wakeword/'+name+'.c','-lm'])
        run(['arm-linux-gnueabihf-strip',BIN/name])
    run(['bash','scripts/build_keeper.sh',BIN/'lx06-keeper'])
    run(['arm-linux-gnueabihf-gcc','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-O2','-Wall','-Wextra','-static','-o',BIN/'official-router','hooks/xiaoai/official-router.c','runtime/doubao/src/json.c'])
    replacements = {
        'usr/bin/lx06-keeper': BIN/'lx06-keeper',
        'usr/lib/lx06/xiaoai/official-router': BIN/'official-router',
        'usr/sbin/lx06webd': BIN/'lx06webd',
        'usr/lib/lx06/web/index.html': ROOT/'hooks/webd/index.html',
        **{'usr/lib/lx06/wakeword/'+name:BIN/name for name in ('wakeword_template','wakeword_calibrate')},
        **{'usr/lib/lx06/wakeword/'+name:ROOT/'hooks/wakeword'/name for name in ('watch-ww.sh','ww-train.sh')},
    }
    OUT.mkdir()
    for flavor in ['official','official-ssh','official-hooked']:
        source = SOURCE/flavor; dest = OUT/flavor; dest.mkdir()
        meta = json.loads((source/'firmware.json').read_text())
        base = source/'root.squashfs'; assert sha(base)==meta['sha256']
        image = dest/'root.squashfs'; changes = {}; added = []
        if flavor!='official-ssh':
            shutil.copyfile(base,image)
        else:
            with tempfile.TemporaryDirectory(prefix='lx06-rc18-') as td:
                tree=Path(td)/'root'
                run(['unsquashfs','-q','-d',tree,base],stdout=subprocess.DEVNULL)
                def inventory():
                    return {p.relative_to(tree).as_posix():sha(p) for p in tree.rglob('*') if p.is_file() and not p.is_symlink()}
                before=inventory()
                for name,path in replacements.items():
                    target=tree/name;target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(path,target);target.chmod(0o644 if name.endswith('.html') else 0o755)
                (tree/'lx06-firmware-version').write_text(VERSION+'\n')
                wp=tree/'usr/lib/lx06/wake-stack.json';wake=json.loads(wp.read_text())
                wake.update(version=VERSION,threshold_policy='duration-bank1-holdout1',calibration_identity='mfcc-lifter32:8:duration-bank1-holdout1')
                for name in replacements: wake['files'][name]=sha(tree/name)
                wp.write_text(json.dumps(wake,indent=2)+'\n')
                after=inventory();assert not set(before)-set(after),'unexpected removed file'
                changes={n:h for n,h in after.items() if before.get(n)!=h}
                added=sorted(set(after)-set(before))
                assert set(changes) <= set(replacements)|{'lx06-firmware-version','usr/lib/lx06/wake-stack.json'}
                assert {'usr/sbin/lx06webd','usr/lib/lx06/web/index.html','usr/bin/lx06-keeper','usr/lib/lx06/xiaoai/official-router','usr/lib/lx06/wakeword/wakeword_template'} <= set(changes)
                assert set(added)=={n for n in replacements if n not in before}
                meta['mfcc_binary_sha256']=sha(tree/'usr/lib/lx06/wakeword/wakeword_template')
                meta['calibration_identity']='mfcc-lifter32:8:duration-bank1-holdout1'
                assert not (tree/'data/lx06').exists() and not (tree/'data/wakeword').exists()
                assert not (tree/'lx06-init.d').exists()
                run(['mksquashfs',tree,image,'-noappend','-comp','xz','-b','131072','-tailends','-no-xattrs','-no-exports','-all-root','-processors','2','-no-progress'],stdout=subprocess.DEVNULL)
                # Re-extract what users will actually flash, not just staging.
                verified=Path(td)/'verified'
                run(['unsquashfs','-q','-d',verified,image],stdout=subprocess.DEVNULL)
                actual={p.relative_to(verified).as_posix():sha(p) for p in verified.rglob('*') if p.is_file() and not p.is_symlink()}
                assert actual==after,'packed image differs from audited tree'
                for name in replacements:
                    assert (verified/name).stat().st_mode&0o777==(0o644 if name.endswith('.html') else 0o755)
        assert image.stat().st_size<=41943040
        audit=dict(version=VERSION,flavor=flavor,base_version='V20261030.1-rc17',base_sha256=sha(base),sha256=sha(image),bytes=image.stat().st_size,changed_files=changes,added_files=added,other_original_files_identical=True,flashed=False,acceptance_complete=False)
        (dest/'image-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
        for key in ['companion_scripts','script_variants']:meta.pop(key,None)
        meta.update(version=VERSION,sha256=sha(image),release_notes='docs/rc18-人工验收.md',acceptance_complete=False,include_init_apps=False)
        if flavor=='official-ssh':meta.update(script_extensions=1,model_adapter=1,keeper_slots=32,keeper_concurrent_jobs=8)
        (dest/'firmware.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
        (dest/'version.txt').write_text(VERSION+'\n')
        (dest/'SOURCE.txt').write_text('Vendor LX06 1.94.13; audited rc17 baseline; see image-audit.json.\n')
        (dest/'SHA256SUMS.txt').write_text(f'{sha(image)}  {image.stat().st_size}  root.squashfs\n')
        print(json.dumps(audit),flush=True)


if __name__=='__main__': main()
