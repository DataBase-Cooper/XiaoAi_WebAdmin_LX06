import importlib.util
from pathlib import Path
import subprocess
import shutil
import json
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[5]
SCRIPT=ROOT/'kws/lx06-installer/scripts/parallel_build.py'
spec=importlib.util.spec_from_file_location('build_preflight',SCRIPT)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


class BuildTest(unittest.TestCase):
    def test_missing_oem_cannot_produce_green_report(self):
        sha=m.git_output(['git','-C',str(ROOT),'rev-parse','HEAD']).decode().strip()
        with tempfile.TemporaryDirectory(dir='/tmp') as d:
            out=Path(d)/'attempt'
            with self.assertRaisesRegex(ValueError,'OEM'):
                m.preflight(sha,Path(d)/'missing',['webd'],out)
            self.assertFalse(out.exists())
            with self.assertRaisesRegex(ValueError,'SHA'):
                m.preflight('0'*40,Path(d),['webd'],out)
            sr=ROOT/'kws/lx06-installer/sysroot/oem-glibc-2.25/lib'
            report=m.preflight(sha,sr,['webd','processed-mic','official-router'],out)
            self.assertEqual(report['stage'],'preflight_only_not_relinked')
            self.assertEqual(len(report['sysroot_files']),7)
            # Transport and production-core headers have exact package provenance;
            # retain an exact inventory count for this complete pinned tree.
            self.assertEqual(len(report['sysroot_manifest']['directory_files']),244)
            self.assertEqual(report['relink_implementation_pending'],[])
            self.assertTrue(all(row['arm_load']=='pending' for row in report['components']))
            self.assertEqual(json.loads((out/'preflight.json').read_text()),report)
            self.assertIn('crt/elf-init.o',report['sysroot_manifest']['directory_files'])
            with self.assertRaisesRegex(ValueError,'official revision 13 pin'):
                m.relink(sha,sr,['webd'],Path(d)/'bad-pin','0'*64)
            self.assertFalse((Path(d)/'bad-pin').exists())
            # Independent cloned fixed tree, using the same source gate at its
            # normal relative path. Tamper only this Linux temporary copy.
            installer=Path(d)/'clone/kws/lx06-installer'
            (installer/'scripts').mkdir(parents=True)
            policy=installer/'scripts/parallel_sysroot.py'
            policy.write_bytes(SCRIPT.with_name('parallel_sysroot.py').read_bytes())
            shutil.copytree(sr.parent,installer/'sysroot/oem-glibc-2.25')
            spec=importlib.util.spec_from_file_location('cloned_sysroot',policy)
            gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
            baseline=gate.snapshot(gate.LIBDIR)
            extra=gate.LIBDIR.parent/'extra.h';extra.write_text('unexpected\n')
            with self.assertRaisesRegex(ValueError,'unlisted'):gate.snapshot(gate.LIBDIR)
            extra.unlink()
            crt=gate.LIBDIR.parent/'crt/elf-init.o';saved=crt.read_bytes();crt.unlink()
            with self.assertRaisesRegex(ValueError,'missing'):gate.snapshot(gate.LIBDIR)
            crt.write_bytes(saved)
            header=gate.LIBDIR.parent/'include/sys/stat.h';original=header.read_bytes()
            header.write_bytes(original+b'\n')
            with self.assertRaisesRegex(ValueError,'content mismatch'):gate.snapshot(gate.LIBDIR)
            header.write_bytes(original)
            self.assertEqual(gate.snapshot(gate.LIBDIR),baseline)


if __name__=='__main__': unittest.main()
