"""Build an isolated rc11 image; preserve every existing firmware/package."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261029.1-rc11'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    base=ROOT/'build/root-V20261029.1-rc10.squashfs'
    assert sha(base)=='e67d555f11e7148f83076dd10e42fedc9e8e3a729b4e5953e3450da7950f1070'
    out=ROOT/'build/dual-mode-firmware';out.mkdir(exist_ok=True)
    image=out/'root.squashfs';assert not image.exists(),'preserve existing candidate'
    subprocess.run(['arm-linux-gnueabihf-gcc','-D_TIME_BITS=32','-D_FILE_OFFSET_BITS=32','-O2','-Wall','-Wextra','-static',
                    '-o',str(out/'official-router'),str(ROOT/'hooks/xiaoai/official-router.c'),str(ROOT/'runtime/doubao/src/json.c')],check=True)
    subprocess.run(['arm-linux-gnueabihf-strip',str(out/'official-router')],check=True)
    with tempfile.TemporaryDirectory(prefix='lx06-dual-mode-') as temp:
        tree=Path(temp)/'root'
        subprocess.run(['unsquashfs','-q','-d',str(tree),str(base)],check=True,stdout=subprocess.DEVNULL)
        before={str(p.relative_to(tree)):sha(p) for p in tree.rglob('*') if p.is_file() and not p.is_symlink()}
        assert sha(tree/'usr/lib/libaivs_sdk.so')=='6ba3668e9fc39d5580bfd0ee79bee1b54e1f6ee76a13dee805a3c945e4a5eb45'
        files={
            'usr/lib/lx06/xiaoai/control-asr-bridge.so':ROOT/'build/control-asr-probe/control-asr-probe.so',
            'usr/lib/lx06/xiaoai/official-router':out/'official-router',
            'usr/share/lx06/control-word-asr.md':ROOT/'docs/20261029-双模式控制词识别.md',
        }
        for dest,source in files.items():
            path=tree/dest;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,path)
            path.chmod(0o644 if dest.endswith('.md') else 0o755)
        init=tree/'etc/init.d/mico_aivs_lab';text=init.read_text()
        old='LD_PRELOAD=/usr/lib/lx06/xiaoai/official-play-gate.so'
        assert text.count(old)==1 and 'CONTROL_ASR' not in text
        init.write_text(text.replace(old,old+':/usr/lib/lx06/xiaoai/control-asr-bridge.so LX06_CONTROL_ASR_PROBE=1'))
        (tree/'lx06-firmware-version').write_text(VERSION+'\n')
        mpath=tree/'usr/lib/lx06/wake-stack.json';manifest=json.loads(mpath.read_text())
        manifest['control_word_asr']={'version':1,'identity':'existing speaker SDK Engine; no copied credentials',
            'nlp':False,'tts':False,'final_results_only':True,'max_pending_pcm_bytes':64000,
            'modes':{'0':'keyword control','1':'native voice interruption'},'state':'TMP only'}
        for name in list(files)+['etc/init.d/mico_aivs_lab']:manifest['files'][name]=sha(tree/name)
        mpath.write_text(json.dumps(manifest,indent=2)+'\n')
        changed={name for name,digest in before.items() if sha(tree/name)!=digest}
        assert changed=={'usr/lib/lx06/xiaoai/official-router','etc/init.d/mico_aivs_lab','lx06-firmware-version','usr/lib/lx06/wake-stack.json'},changed
        assert sha(tree/'usr/lib/lx06/wakeword/wakeword_template')=='fc9fa071548b3d93feecfef39ec02f692f479a131c151cdb938ace1bec97f454'
        assert not (tree/'data/lx06').exists() and not (tree/'data/wakeword').exists() and not (tree/'lx06-init.d').exists()
        subprocess.run(['mksquashfs',str(tree),str(image),'-noappend','-comp','xz','-b','131072','-tailends',
                        '-no-xattrs','-no-exports','-all-root','-processors','2','-no-progress'],check=True,stdout=subprocess.DEVNULL)
        assert image.stat().st_size<=41943040
        report={'version':VERSION,'image_sha256':sha(image),'bytes':image.stat().st_size,'flashed':False,
                'changed_files':{name:sha(tree/name) for name in sorted(changed|set(files))},'stock_audio_unchanged':True,
                'mfcc_unchanged':True,'no_data_payload':True}
        (out/'image-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    metadata=json.loads((ROOT/'official-ssh/firmware.json').read_text())
    metadata.update(version=VERSION,sha256=sha(image),release_notes='docs/20261029-双模式控制词识别.md',control_word_asr=1)
    clients={'doubao_watch.sh':ROOT/'runtime/doubao/build/doubao-client','xz_watch.sh':ROOT.parent/'scratch/xz-client-rewrite/build/armhf/xz_client'}
    for name,client in clients.items():
        script=ROOT/'build/private-doubao/xiaomi-candidate'/name
        metadata['companion_scripts'][name]={'sha256':sha(script),'client_sha256':sha(client)}
    (out/'firmware.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
