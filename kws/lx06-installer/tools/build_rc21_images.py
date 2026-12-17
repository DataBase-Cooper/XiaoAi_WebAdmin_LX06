"""Build rc21 from immutable rc20. Explicit replacements; never flash or erase.

Requires stock glibc 2.25 inputs, WSL ARM toolchain and squashfs-tools. Provider
login/UI policy and Doubao's client remain independently uploadable scripts.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from build_rc20_images import inventory,sha,write_json,run

ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261031.1-rc21'
BASE=ROOT/'build/releases/LX06Installer-V20261031.1-rc20'
OUT=ROOT/'build'/('firmware-'+VERSION)
BIN=ROOT/'build/rc21-components'
SCRIPTS=ROOT/'build/rc21-scripts'
REPLACEMENTS={
    'usr/sbin/lx06webd':BIN/'lx06webd',
    'usr/lib/lx06/script-settings':BIN/'script-settings',
    'usr/lib/lx06/web/index.html':ROOT/'hooks/webd/index.html',
    'usr/bin/lx06-model-tool':BIN/'model-tool',
    **{'usr/lib/lx06/wakeword/'+n:BIN/n for n in ('wakeword_template','wakeword_calibrate')},
    **{'usr/lib/lx06/wakeword/'+n:ROOT/'hooks/wakeword'/n for n in ('watch-ww.sh','ww-train.sh')},
}
CALIBRATION='mfcc-lifter32:8:duration-bank2-candidate1'

def components():
    BIN.mkdir(exist_ok=True,parents=True)
    env={**os.environ,'LX06_LIB':str(ROOT/'build/model-adapter-v1/abi'),'LX06_FW_VERSION':VERSION}
    for script,name in [('build_webd_standalone.sh','lx06webd'),('build_script_settings.sh','script-settings')]:
        subprocess.run(['bash',str(ROOT/'scripts'/script),str(BIN/name)],cwd=ROOT,env=env,check=True)
    subprocess.run(['bash',str(ROOT/'runtime/model-adapter/build.sh'),str(BIN/'model-tool'),'model-tool.c'],cwd=ROOT,check=True)
    for name in ('wakeword_template','wakeword_calibrate'):
        flags=['-DWW_MFCC=3'] if name=='wakeword_template' else []
        run('arm-linux-gnueabihf-gcc','-O3','-mcpu=cortex-a53','-mfpu=neon-vfpv4','-static','-ffast-math',*flags,
            '-o',BIN/name,ROOT/'hooks/wakeword'/(name+'.c'),'-lm')
        run('arm-linux-gnueabihf-strip',BIN/name)
    subprocess.run(['bash',str(ROOT/'runtime/doubao/build.sh')],cwd=ROOT,check=True)
    write_json(BIN/'source-build.json',{'version':VERSION,'components':{p.name:sha(p) for p in BIN.iterdir() if p.is_file() and p.name!='source-build.json'}})

def main():
    p=argparse.ArgumentParser();p.add_argument('--components-only',action='store_true');a=p.parse_args()
    components()
    if a.components_only:return
    assert not OUT.exists(),'never overwrite an existing image'
    inputs=json.loads((BASE/'文件校验.json').read_text())['files']
    for flavor in ('official','official-ssh','official-hooked'):
        assert sha(BASE/flavor/'root.squashfs')==inputs[flavor+'/root.squashfs']['sha256']
    assert len(list(SCRIPTS.glob('*.sh')))==6,'build companion scripts first'
    OUT.mkdir()
    for flavor in ('official','official-ssh','official-hooked'):
        dest=OUT/flavor;dest.mkdir();source=BASE/flavor;base=source/'root.squashfs';image=dest/'root.squashfs'
        meta=json.loads((source/'firmware.json').read_text());assert sha(base)==meta['sha256']
        changed={}
        if flavor!='official-ssh':shutil.copyfile(base,image)
        else:
            with tempfile.TemporaryDirectory(prefix='lx06-rc21-') as td:
                tree=Path(td)/'root';run('unsquashfs','-q','-d',tree,base);before=inventory(tree)
                for name,path in REPLACEMENTS.items():
                    shutil.copyfile(path,tree/name);(tree/name).chmod(0o644 if name.endswith('.html') else 0o755)
                (tree/'lx06-firmware-version').write_text(VERSION+'\n')
                wp=tree/'usr/lib/lx06/wake-stack.json';wake=json.loads(wp.read_text())
                wake.update(version=VERSION,threshold_policy='duration-bank2-candidate1',calibration_identity=CALIBRATION)
                for name,path in REPLACEMENTS.items():wake['files'][name]=sha(path)
                write_json(wp,wake);after=inventory(tree)
                assert before.keys()==after.keys(),'no added/removed nodes'
                names={n for n in before if before[n]!=after[n]}
                assert names==set(REPLACEMENTS)|{'lx06-firmware-version','usr/lib/lx06/wake-stack.json'},names
                changed={n:after[n]['sha256'] for n in sorted(names)}
                assert not (tree/'data/lx06').exists() and not (tree/'data/wakeword').exists()
                run('mksquashfs',tree,image,'-noappend','-comp','xz','-b','131072','-tailends','-no-xattrs','-no-exports','-all-root','-processors','2','-no-progress')
                verified=Path(td)/'verified';run('unsquashfs','-q','-d',verified,image)
                assert inventory(verified)==after
                checks=[]
                for folder in (SCRIPTS,BASE/'用户脚本',ROOT/'scripts/examples/user-scripts'/VERSION):
                    for script in sorted(folder.glob('*.sh')):
                        expected=b'# LX06-EXTENSION-BEGIN' in script.read_bytes()[:16384]
                        result=subprocess.run(['qemu-arm','-L',str(verified),str(verified/'usr/sbin/lx06webd'),'--check-extension',str(script)],capture_output=True,text=True,timeout=20)
                        assert result.returncode==(0 if expected else 1),script.name
                        check=json.loads(result.stdout);assert check['ok']==expected
                        if expected:
                            sample=Path(td)/script.name
                            data=script.read_bytes();end=data.index(b'# LX06-EXTENSION-END')+len(b'# LX06-EXTENSION-END')
                            sample.write_bytes(data[:end]+b'\nexit 0\n');sample.chmod(0o600)
                            env={k:v for k,v in os.environ.items() if not k.startswith('LX06_EXTENSION_')}
                            read=subprocess.run(['qemu-arm','-L',str(verified),str(verified/'usr/lib/lx06/script-settings'),'show',str(sample)],capture_output=True,text=True,env=env,timeout=20)
                            assert read.returncode==0 and 'values' in json.loads(read.stdout),script.name
                        checks.append({'script':script.name,'source':'rc21' if folder==SCRIPTS else ('rc20' if folder==BASE/'用户脚本' else 'sanitized'),'extension':expected})
                info=subprocess.check_output(['qemu-arm',str(verified/'usr/lib/lx06/wakeword/wakeword_template'),'info'],text=True)
                assert 'calibration=duration-bank2-candidate1' in info
                # Check the exact packed catalog tool with repeated mappings.
                catalog=json.dumps({'data':[{'id':f'model-{n}','name':f'Model {n}'} for n in range(40)]})
                args=['qemu-arm','-L',str(verified),str(verified/'usr/bin/lx06-model-tool'),'list-options','model']
                for _ in range(4):args+=['data','id','name','-','-']
                result=subprocess.run(args,input=catalog,capture_output=True,text=True,check=True)
                assert len(json.loads(result.stdout)['options']['model'])==40
                write_json(OUT/'extension-verification.json',{'version':VERSION,'actual_packed_arm_binary':True,'checks':checks,'catalog_40_models_4_mappings':True,'calibration_identity':CALIBRATION})
                meta.update(mfcc_binary_sha256=sha(BIN/'wakeword_template'),calibration_identity=CALIBRATION,internal_web_version=VERSION)
        assert image.stat().st_size<=41943040
        audit={'version':VERSION,'flavor':flavor,'base_version':'V20261031.1-rc20','base_sha256':sha(base),'sha256':sha(image),'bytes':image.stat().st_size,
               'changed_files':changed,'added_files':[],'removed_files':[],'other_original_files_identical':True,'file_modes_nodes_links_verified':flavor=='official-ssh','flashed':False,'acceptance_complete':False}
        write_json(dest/'image-audit.json',audit)
        meta.update(version=VERSION,sha256=sha(image),release_notes='docs/rc21-workflows-wake.md',acceptance_complete=False)
        write_json(dest/'firmware.json',meta)
        (dest/'version.txt').write_text(VERSION+'\n')
        (dest/'SHA256SUMS.txt').write_text(f'{sha(image)}  {image.stat().st_size}  root.squashfs\n')
        (dest/'SOURCE.txt').write_text('rc21: audited rc20 baseline; generic script workflow/catalog + independently calibrated MFCC. See image-audit.json.\n')
        print(json.dumps(audit),flush=True)

if __name__=='__main__':main()
