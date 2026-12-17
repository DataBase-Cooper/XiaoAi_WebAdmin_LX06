"""Build a new rc10 candidate from audited rc9; never alter an old release."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261029.1-rc10'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    original=ROOT/'build/root-V20261029.1-rc9.squashfs'
    assert sha(original)=='43b25b90e5b48552bf28098e322113deea8a25d639b904b9319c3ac797c7c5a3'
    output=ROOT/'build'/('root-'+VERSION+'.squashfs')
    if output.exists():raise RuntimeError('preserve existing image')
    with tempfile.TemporaryDirectory(prefix='lx06-official-router-') as tmp:
        tree=Path(tmp)/'root'
        subprocess.run(['unsquashfs','-q','-d',str(tree),str(original)],check=True,stdout=subprocess.DEVNULL)
        before={str(p.relative_to(tree)):sha(p) for p in tree.rglob('*') if p.is_file() and not p.is_symlink()}
        files={
            'usr/lib/lx06/xiaoai/official-router':'hooks/xiaoai/build/official-router',
            'usr/lib/lx06/xiaoai/official-play-gate.so':'hooks/xiaoai/build/official-play-gate.so',
            'etc/init.d/lx06officialrouter':'hooks/xiaoai/lx06officialrouter.init',
            'usr/share/lx06/official-command-router.md':'docs/official-command-router.md',
            'usr/sbin/lx06webd':'build/official-router-probe/lx06webd-rc10',
        }
        for dest,source in files.items():
            p=tree/dest;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/source).read_bytes());p.chmod(0o644 if dest.endswith('.md') else 0o755)
        init=tree/'etc/init.d/mico_aivs_lab';text=init.read_text()
        anchor='    procd_set_param command /usr/bin/mico_aivs_lab'
        assert text.count(anchor)==1 and 'LD_PRELOAD=' not in text
        init.write_text(text.replace(anchor,anchor+'\n    procd_set_param env LD_PRELOAD=/usr/lib/lx06/xiaoai/official-play-gate.so'))
        (tree/'etc/rc.d/S84lx06officialrouter').symlink_to('../init.d/lx06officialrouter')
        (tree/'lx06-firmware-version').write_text(VERSION+'\n')
        manifest_path=tree/'usr/lib/lx06/wake-stack.json';manifest=json.loads(manifest_path.read_text())
        manifest['official_command_router']={'version':1,'final_asr_only':True,'exact_phrase':True,
            'independent_scripts':True,'gate':'synchronous official ubus playback submission',
            'state':'TMP only; canceled dialog identities survive service restart'}
        for dest in list(files)+['etc/init.d/mico_aivs_lab']:manifest['files'][dest]=sha(tree/dest)
        manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
        changes={path for path,digest in before.items() if sha(tree/path)!=digest}
        assert changes=={'usr/sbin/lx06webd','etc/init.d/mico_aivs_lab','lx06-firmware-version','usr/lib/lx06/wake-stack.json'},changes
        assert sha(tree/'usr/lib/lx06/wakeword/wakeword_template')=='fc9fa071548b3d93feecfef39ec02f692f479a131c151cdb938ace1bec97f454'
        assert sha(tree/'usr/bin/mico_aivs_lab')==sha(ROOT/'build/official-router-probe/mico_aivs_lab')
        assert not (tree/'data/lx06').exists() and not (tree/'lx06-init.d').exists()
        subprocess.run(['mksquashfs',str(tree),str(output),'-noappend','-comp','xz','-b','131072','-tailends',
                        '-no-xattrs','-no-exports','-all-root','-processors','2','-no-progress'],check=True,stdout=subprocess.DEVNULL)
        assert output.stat().st_size<=41943040
        report={'version':VERSION,'image_sha256':sha(output),'bytes':output.stat().st_size,
                'changed_files':{p:sha(tree/p) for p in sorted(changes|set(files))},'flashed':False}
        (ROOT/'build'/('image-'+VERSION+'-delta.json')).write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    metadata=json.loads((ROOT/'official-ssh/firmware.json').read_text())
    metadata.update(version=VERSION,sha256=sha(output),release_notes='docs/rc10-人工验收.md',official_command_router=1)
    for name in metadata['companion_scripts']:
        metadata['companion_scripts'][name]['sha256']=sha(ROOT/'build'/('用户脚本-'+VERSION)/name)
    shutil.copy2(output,ROOT/'official-ssh/root.squashfs')
    (ROOT/'official-ssh/firmware.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
