"""Isolated idle-reap candidate and frozen original regression; no daemon/RPC."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
DRAFT = ROOT/'docs/plan/parallel-evidence/a/settings-draft'
KEEPER = ROOT/'kws/lx06-installer/hooks/robust/keeper.c'
API = ROOT/'kws/lx06-installer/hooks/webd/app-extension-api.h'
spec = importlib.util.spec_from_file_location('reap_candidate', DRAFT/'prepare-extension-reap.py')
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class ExtensionReapCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='lx06-reap-', dir='/tmp')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        cls.sources = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (KEEPER, API, API.with_name('webd.c'))}
        cls.candidate = cls.work/'candidate'
        cls.metadata = prepare.prepare(KEEPER, API, cls.candidate)
        cls.flags = ['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
                     '-I'+str(KEEPER.parent), '-I'+str(cls.candidate)]
        cls.executed = []
        cls.commands = []
        cls.binaries = []
        for name, extra in (
            ('original',['-DREAP_ORIGINAL']), ('candidate',[]),
            ('sanitized',['-O1','-g','-fsanitize=address,undefined',
                          '-fno-omit-frame-pointer','-fno-pie','-no-pie']),
        ):
            target = cls.work/('reap-'+name)
            cmd = [*cls.flags, '-DLX06_EXTENSION_REAP_FIXTURE', *extra,
                   str(DRAFT/'test-extension-reap.c'), '-o', str(target)]
            p = subprocess.run(cmd,capture_output=True,text=True,timeout=30)
            if p.returncode: raise AssertionError(p.stderr)
            cls.commands.append(cmd);cls.binaries.append(target)
        # Compile the complete candidate daemon source, not only the extracted
        # function. Do not execute it. The OEM/ARM link gate belongs to B/T09.
        target = cls.work/'keeper-candidate.o'
        cmd = [*cls.flags,'-c',str(cls.candidate/'keeper.c'),'-o',str(target)]
        p = subprocess.run(cmd,capture_output=True,text=True,timeout=30)
        if p.returncode: raise AssertionError(p.stderr)
        cls.commands.append(cmd);cls.object_file=target
        cls.web_object=cls.work/'webd-candidate.o'
        cmd=['gcc','-std=c11','-O2','-Werror=implicit-function-declaration',
             '-I'+str(API.parent),'-I'+str(KEEPER.parent),'-c',str(cls.candidate/'webd.c'),
             '-o',str(cls.web_object)]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        if p.returncode:raise AssertionError(p.stderr)
        cls.web_compile_diagnostics=p.stderr;cls.commands.append(cmd)
        if os.environ.get('LX06_EXTENSION_REAP_REPORT'):
            def report():
                paths = [*cls.binaries,cls.object_file,cls.web_object,*cls.candidate.iterdir()]
                Path(os.environ['LX06_EXTENSION_REAP_REPORT']).write_text(json.dumps(dict(
                    preparation=cls.metadata,compile_commands=cls.commands,
                    web_compile_diagnostics=cls.web_compile_diagnostics,
                    actually_executed=cls.executed,
                    artifact_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                    original_sources_unchanged=all(hashlib.sha256(p.read_bytes()).hexdigest()==sha
                                                   for p,sha in cls.sources.items())),indent=2)+'\n')
            cls.addClassCleanup(report)

    def execute(self, binary, scenario):
        with tempfile.TemporaryDirectory(prefix='case-',dir=self.work) as path:
            p = subprocess.run([str(binary),path,scenario],capture_output=True,text=True,timeout=10,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:abort_on_error=1',
                         UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
            self.assertIn('actual_rpc=0 actual_signal=0',p.stdout)
            self.executed.append(dict(binary=binary.name,scenario=scenario,stdout=p.stdout,stderr_empty=True))
            return p.stdout

    def test_original_race_reproduces_stop_and_candidate_preserves_new_job(self):
        self.assertIn('stops=1 forget=1',self.execute(self.binaries[0],'race'))
        for binary in self.binaries[1:]:
            self.assertIn('stops=0 forget=1',self.execute(binary,'race'))

    def test_original_explicit_uninstall_and_legacy_behavior_recorded(self):
        for scenario in ('uninstall-busy','legacy','idle','regular-shaped-busy'):
            self.execute(self.binaries[0],scenario)

    def test_original_sources_and_frozen_protocol_bytes_unchanged(self):
        for path,sha in self.sources.items():
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),sha)
        for name in ('validate','request','begin_start','stop_job','remove_tree'):
            self.assertIn(name,self.metadata['unchanged_anchors_lf_sha256'])
        self.assertNotIn('LK_FORGET',prepare.NAME_HELPER) # helper is just name classification

    def test_prepare_rejects_source_drift_and_untrusted_or_existing_destination(self):
        for original in self.sources:
            folder=self.work/('drift-'+original.name);folder.mkdir()
            for source in self.sources:
                (folder/source.name).write_bytes(source.read_bytes()+(b'\n' if source==original else b''))
            with self.assertRaises(ValueError):
                prepare.prepare(folder/'keeper.c',folder/'app-extension-api.h',self.work/'refused')
        for dest in (self.candidate,ROOT/'_input/refuse-reap',Path('/tmp/refuse-reap')):
            with self.assertRaises(ValueError):prepare.prepare(KEEPER,API,dest)

    def test_missing_fixture_guard_rejects_extracted_native(self):
        p=subprocess.run([*self.flags,'-fsyntax-only',str(DRAFT/'test-extension-reap.c')],
                         capture_output=True,text=True,timeout=10)
        self.assertNotEqual(p.returncode,0);self.assertIn('reap is fixture-only',p.stderr)

    def test_review_patch_applies_only_three_candidate_files(self):
        with tempfile.TemporaryDirectory(prefix='apply-',dir=self.work) as path:
            root=Path(path)
            for source in self.sources:
                target=root/source.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(source.read_bytes().replace(b'\r\n',b'\n'))
            p=subprocess.run(['patch','-p1','--batch','--forward','-i',str(self.candidate/'extension-reap.patch')],
                             cwd=root,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            for source in self.sources:
                self.assertEqual((root/source.relative_to(ROOT)).read_bytes(),
                                 (self.candidate/source.name).read_bytes())
        golden=DRAFT/'rev13-extension-reap.patch'
        self.assertEqual(golden.read_bytes(),(self.candidate/'extension-reap.patch').read_bytes())


def candidate_case(scenario):
    def test(self):
        for binary in self.binaries[1:]:self.execute(binary,scenario)
    return test


for _scenario in ('active','unavailable','idle','descendants','scan-error','root-descendants',
                  'persist-broken','remove-error','legacy','name-boundary','uninstall-busy',
                  'stop-absent','stop-error','uninstall-idle','forget-absent','forget-error',
                  'explicit-completion','orphan-live-uid','invalid-slots','regular-shaped-busy',
                  'regular-shaped-idle','regular-stop-error','regular-stop-absent'):
    setattr(ExtensionReapCandidate,'test_candidate_'+_scenario.replace('-','_'),candidate_case(_scenario))

if __name__=='__main__':unittest.main()
