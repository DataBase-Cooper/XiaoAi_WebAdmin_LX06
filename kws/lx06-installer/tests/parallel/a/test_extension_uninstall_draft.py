"""Full original HTTP uninstall/binding participates in shared rkm/rhn admission."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_uninstall_binding_http_draft as prior

DRAFT = prior.DRAFT


class ExtensionUninstall(prior.RecognitionUninstallBindingHttp):
    @classmethod
    def build(cls, name, extra=()):
        command=[*cls.flags,*extra,*cls.sources,'-o',str(cls.work/name)]
        cls.extension_commands.append(command)
        p=subprocess.run(command,capture_output=True,text=True)
        if p.returncode:raise AssertionError(p.stderr)

    @classmethod
    def setUpClass(cls):
        cls.extension_commands=[]
        prior.RecognitionUninstallBindingHttp.setUpClass.__func__(cls)
        cls.previous_library = cls.http_lib
        spec = importlib.util.spec_from_file_location('extension_uninstall_prepare',
            DRAFT/'prepare-extension-uninstall.py')
        cls.preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.preparer)
        cls.composition = cls.preparer.prepare(cls.wrapper, cls.work)
        driver = (DRAFT/'test-recognition-uninstall-binding-http.c').read_text()
        old = ('    return rec_conn_uninstall_binding_body_run_observed(c,r,deadline,clock,clock_ctx,\n'
            '        dependency,dependency_ctx,body,review,review_ctx,removed,sync,ubh_result,NULL,\n'
            '        &ubh_observation,&ubh_options,ub_wake,ubh_locks,&ubh_receipt);')
        new = old.replace('rec_conn_uninstall_binding_body_run_observed', 'rkn_conn_run').replace(
            '&ubh_receipt);', '&ubh_receipt,rkn_test_owner,NULL);')
        driver = cls.preparer.once(driver, old, new)
        driver = cls.preparer.once(driver, '    http_init();printf("20 binding HTTP cycles;',
            '    rkn_native_cases(wake,locks,binding);\n    http_init();printf("20 binding HTTP cycles;')
        samples = []
        for name, symbol, pin in [
            ('test-extension-intent-store.c', 'rki_test_sample',
             '885292bb48d201ed5766bf959e382595dbc33c939d0ac4cbf683a52639d797ef'),
            ('test-extension-job-store.c', 'rkj_test_sample_job',
             'a8bbbdf75affb47609d2c0a0437f3d26cd67f9d4f134582597fe275d0ba0797d')]:
            raw = (DRAFT/name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != pin: raise AssertionError('sample drift')
            text = raw.decode();start = text.index('void '+symbol+'(')
            samples.append(text[start:text.index('\n}', start)+2])
        (cls.work/'extension-uninstall-driver.generated.h').write_text('\n'.join(samples)+
            '\n#include "test-extension-uninstall.c"\n'
            '#ifdef UNINSTALL_BINDING_HTTP_RUNNER\n'
            'static void rkn_native_cases(const char *,const char *,const char *);\n#endif\n'+driver+
            '\n#include "test-extension-uninstall-runner.c"\n')
        cls.sources[1] = cls.composition['wrapper']
        cls.flags += cls.composition['flags']
        cls.build('extension-uninstall.so', ['-shared','-fPIC','-Wl,-z,defs'])
        cls.http_library = cls.work/'extension-uninstall.so'
        cls.http_lib = C.CDLL(str(cls.http_library))
        for name, function in cls.previous_library.__dict__.items():
            if isinstance(function, C._CFuncPtr):
                getattr(cls.http_lib,name).argtypes = function.argtypes
                getattr(cls.http_lib,name).restype = function.restype
        cls.http_lib.rkn_test_config.argtypes = [C.c_int]
        cls.http_lib.rkn_test_pending.argtypes = [C.c_int,C.c_void_p]
        cls.http_lib.uc_first_init();cls.addClassCleanup(cls.http_lib.http_init)
        cls.http_runners = [];cls.http_outputs = []
        for name, flags in [('extension-uninstall-normal', []), ('extension-uninstall-sanitized',
            ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name, ['-DUNINSTALL_BINDING_HTTP_RUNNER',*flags])
            cls.http_runners.append(cls.work/name)
        cls.extension_report = dict(composition=cls.composition)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXTENSION_UNINSTALL_REPORT')
        if report and hasattr(cls, 'extension_report'):
            destination = Path(report).parent/'generated';destination.mkdir(exist_ok=True)
            for path in cls.work.iterdir():
                if path.is_file() and (path.suffix in ('.c','.h','.so') or path in cls.http_runners):
                    (destination/path.name).write_bytes(path.read_bytes())
            cls.extension_report.update(native=cls.http_outputs,commands=cls.extension_commands,
                generated_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in destination.iterdir() if p.is_file()})
            Path(report).write_text(json.dumps(cls.extension_report,indent=2)+'\n')

    def setUp(self):
        super().setUp();self.lib.rkn_test_config(0)
        self.orphan = self.store/'orphan.json'
        self.orphan.unlink(missing_ok=True);self.addCleanup(self.orphan.unlink,missing_ok=True)

    def pending(self, version):
        raw = C.create_string_buffer(8193)
        self.assertEqual(self.lib.rkn_test_pending(version,raw),0)
        return json.dumps({'lx06_extension_intent_v1':raw.value.decode()}).encode()

    def write_record(self, path, raw):
        path.write_bytes(raw);path.chmod(0o600)

    def assert_released(self):
        super().assert_released()
        if self.lib is not self.previous_library:
            self.assertEqual(self.lib.rkn_test_active(),0)

    def test_pending_target_or_orphan_refuses_before_first_external_owner(self):
        for target in (False,True):
            for raw in (self.pending(1),self.pending(2),b'{"lx06_extension_intent_v1":"bad"}'):
                self.fresh();self.lib.rkn_test_config(0)
                self.write_record(self.record if target else self.orphan,raw)
                stages=[];self.events(stages.append)
                self.assertEqual(self.attempt(),503)
                self.assertEqual([s for s in stages if 1<=s<=12],[])
                self.assertEqual(self.state(),(True,True,True,True))
                self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
                self.orphan.unlink(missing_ok=True)

    def test_prior_full_chain_accepts_orphan_pending_new_chain_refuses(self):
        pending=self.pending(2);self.write_record(self.orphan,pending)
        current=self.http_lib
        try:
            self.http_lib=self.previous_library;self.lib=self.previous_library
            self.fresh();self.write_record(self.orphan,pending)
            self.assertEqual(self.attempt(),200)
        finally:
            self.http_lib=current;self.lib=current
        self.fresh();self.write_record(self.orphan,self.pending(2))
        self.assertEqual(self.attempt(),503)

    def test_required_owner_refusal_and_reentry_poison_before_external_action(self):
        for mode in (1,2):
            self.fresh();self.lib.rkn_test_config(mode);stages=[];self.events(stages.append)
            self.assertEqual(self.attempt(),503)
            self.assertEqual([s for s in stages if 1<=s<=12],[])
            self.assertGreater(self.lib.rkn_test_count(),0)
            self.assertEqual(self.state(),(True,True,True,True))

    def test_orphan_arriving_in_external_stop_blocks_next_original_checkpoint(self):
        for version in (1,2):
            self.fresh();self.orphan.unlink(missing_ok=True);seen=[]
            def event(stage):
                seen.append(stage)
                if stage==1:self.write_record(self.orphan,self.pending(version))
            self.events(event)
            self.assertEqual(self.attempt(),503)
            self.assertEqual(self.state(),(True,True,True,True))
            self.assertEqual([s for s in seen if 1<=s<=12],[1])
            self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_peer_record_change_or_inode_replace_across_external_callback_refuses(self):
        for change in ('bytes','inode','remove','add'):
            self.fresh();self.orphan.unlink(missing_ok=True)
            if change!='add':self.write_record(self.orphan,b'{"opaque":"old"}')
            def event(stage):
                if stage!=1:return
                if change=='remove':self.orphan.unlink()
                elif change=='inode':
                    temp=self.store/'test-replacement';self.write_record(temp,self.orphan.read_bytes());temp.replace(self.orphan)
                else:self.write_record(self.orphan,b'{"opaque":"changed"}')
            self.events(event);self.assertEqual(self.attempt(),503)
            self.assertEqual(self.state(),(True,True,True,True))

    def test_target_change_between_original_locked_stages_is_not_rebaselined(self):
        for change in ('bytes','inode'):
            self.fresh();changed=[]
            def event(stage):
                if stage<1000 or (self.uploads/self.name).exists() or changed:return
                if change=='bytes':self.record.write_bytes(b'{"model":"unreviewed"}')
                else:
                    p=self.store/'replacement';self.write_record(p,self.record.read_bytes());p.replace(self.record)
                changed.append(stage)
            self.events(event);self.assertEqual(self.attempt(),503)
            self.assertTrue(changed)
            self.assertTrue(self.record.exists());self.assertTrue(self.meta.exists())
            self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_orphan_clean_record_survives_complete_uninstall_with_inode(self):
        self.write_record(self.orphan,b'{"opaque":"preserve"}')
        before=self.orphan.read_bytes(),self.orphan.stat().st_ino
        self.assertEqual(self.attempt(),200)
        self.assertEqual((self.orphan.read_bytes(),self.orphan.stat().st_ino),before)
        self.assertEqual(self.receipt(),[6,1,1,1,0,0,0])

    def test_new_fixture_opt_in_required(self):
        flags=[f for f in self.flags if f!='-DLX06_EXTENSION_UNINSTALL_FIXTURE']
        p=subprocess.run([*flags,*self.sources,'-shared','-fPIC','-o',str(self.work/'forbidden-extension.so')],
            capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn('extension uninstall composition is fixture-only',p.stderr)

    def test_absent_responsibility_owner_preserves_slot_and_all_outputs(self):
        self.assertEqual(self.lib.rkn_test_invalid(),0)

    def test_native_ordinary_and_sanitized_http_joint_lifecycle(self):
        super().test_native_ordinary_and_sanitized_http_joint_lifecycle()
        for result in self.http_outputs:
            self.assertIn('pending_v1_v2_cases=40 borrowed_clean=1 fd_stable=1',result['stdout'])

    def test_settings_namespace_capacity_and_unsafe_records_refuse_before_stop(self):
        for unsafe in ('capacity','oversize','fifo','symlink'):
            self.fresh();self.orphan.unlink(missing_ok=True);paths=[]
            try:
                if unsafe=='capacity':
                    for i in range(32):
                        p=self.store/('extra%d.json'%i);paths.append(p);self.write_record(p,b'{}')
                elif unsafe=='oversize':self.write_record(self.orphan,b'{"opaque":"'+b'x'*8190+b'"}')
                elif unsafe=='fifo':os.mkfifo(self.orphan,0o600)
                else:self.orphan.symlink_to(self.record)
                stages=[];self.events(stages.append)
                self.assertEqual(self.attempt(),503)
                self.assertEqual([s for s in stages if 1<=s<=12],[])
                self.assertEqual(self.state(),(True,True,True,True))
            finally:
                for p in paths:p.unlink(missing_ok=True)
                self.orphan.unlink(missing_ok=True)

    def test_exact_target_delete_then_reappearance_stops_binding_without_rollback(self):
        inserted=[]
        def event(stage):
            if stage>=1000 and not self.record.exists() and not inserted:
                self.write_record(self.record,b'{"model":"late replacement"}');inserted.append(stage)
        self.events(event);self.assertEqual(self.attempt(),503)
        self.assertTrue(inserted);self.assertEqual(self.value(2),1)
        self.assertEqual(self.record.read_bytes(),b'{"model":"late replacement"}')
        self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n');self.assertTrue(self.meta.exists())

    def test_already_missing_target_record_and_maximum_peer_are_not_new_grants(self):
        for missing in (False,True):
            self.fresh()
            if missing:self.record.unlink()
            self.write_record(self.orphan,b'{"opaque":"'+b'x'*(8192-13)+b'"}')
            self.assertEqual(self.orphan.stat().st_size,8192)
            self.assertEqual(self.attempt(),200)
            self.assertFalse(self.record.exists());self.assertEqual(self.orphan.stat().st_size,8192)


if __name__=='__main__':unittest.main()
