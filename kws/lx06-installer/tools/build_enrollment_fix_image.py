"""Build rc9 from the audited rc8 image, changing only enrollment/Web components."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
VERSION='V20261029.1-rc9'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original=ROOT/'build/root-V20261029.1-rc8.squashfs'
    assert sha(original)=='033da9cd000715bf2f9e20e30b2a00bbe7a4f1b5c9e4f1825dfe796a70c21d62'
    output=ROOT/'build'/('root-'+VERSION+'.squashfs')
    if output.exists():raise RuntimeError('preserve existing candidate')
    with tempfile.TemporaryDirectory(prefix='lx06-rc9-') as tmp:
        tree=Path(tmp)/'root'
        subprocess.run(['unsquashfs','-q','-d',str(tree),str(original)],check=True,stdout=subprocess.DEVNULL)
        before={str(p.relative_to(tree)):sha(p) for p in tree.rglob('*') if p.is_file() and not p.is_symlink()}
        changes={
            'usr/lib/lx06/wakeword/wakeword_calibrate':ROOT/'build/enrollment-analysis/wakeword_calibrate-arm',
            'usr/sbin/lx06webd':ROOT/'build/enrollment-analysis/lx06webd-rc9',
            'usr/lib/lx06/web/index.html':ROOT/'hooks/webd/index.html',
        }
        for dest,source in changes.items():
            content=source.read_bytes()
            if source.suffix=='.html':content=content.replace(b'\r\n',b'\n')
            (tree/dest).write_bytes(content)
        (tree/'lx06-firmware-version').write_text(VERSION+'\n')
        manifest_path=tree/'usr/lib/lx06/wake-stack.json'
        manifest=json.loads(manifest_path.read_text())
        manifest['threshold_policy']='Cross-record consistency <=0.35; live full-model three-window/four-phase maximum plus 10%+0.01 margin <=0.35; exact model binding'
        for dest in changes:manifest['files'][dest]=sha(tree/dest)
        manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
        actual_changes={path for path,digest in before.items() if sha(tree/path)!=digest}
        assert actual_changes==set(changes)|{'lx06-firmware-version','usr/lib/lx06/wake-stack.json'},actual_changes
        assert sha(tree/'usr/lib/lx06/wakeword/wakeword_template')=='fc9fa071548b3d93feecfef39ec02f692f479a131c151cdb938ace1bec97f454'
        subprocess.run(['mksquashfs',str(tree),str(output),'-noappend','-comp','xz','-b','131072',
                        '-tailends','-no-xattrs','-no-exports','-all-root','-processors','2','-no-progress'],check=True,stdout=subprocess.DEVNULL)
        assert output.stat().st_size<=41943040
        report={'version':VERSION,'image_sha256':sha(output),'bytes':output.stat().st_size,
                'changed_files':{p:sha(tree/p) for p in sorted(actual_changes)},'flashed':False}
        (ROOT/'build'/('image-'+VERSION+'-delta.json')).write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    shutil.copy2(ROOT/'build/enrollment-analysis/wakeword_calibrate-arm',ROOT/'hooks/wakeword/build/wakeword_calibrate')


if __name__=='__main__':main()
