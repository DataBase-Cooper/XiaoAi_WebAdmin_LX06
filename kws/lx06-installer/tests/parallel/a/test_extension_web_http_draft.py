"""Original authenticated HTTP + full catalog/wake review + shared mutation gate."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_wake_review_source_draft as wake
import test_web_review_bundle_draft as bundle
import test_web_writer_draft as writers

DRAFT = writers.DRAFT


class SaveReceipt(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('attempted', 'writer_result', 'advanced')]


class ExtensionWebHTTP(wake.WakeReview):
    @classmethod
    def setUpClass(cls):
        wake.WakeReview.setUpClass.__func__(cls)
        cls.previous_library = cls.lib
        spec = importlib.util.spec_from_file_location('web_http_prepare',
            DRAFT/'prepare-extension-web-http.py')
        cls.preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.preparer)
        cls.composition = cls.preparer.prepare(cls.wrapper, cls.work)
        cls.original_wrapper = cls.wrapper
        cls.wrapper = Path(cls.composition['wrapper'])
        driver = (DRAFT/'test-web-review-bundle.c').read_bytes()
        if hashlib.sha256(driver).hexdigest() != '81bd115081881ae179928478b969bdb7561a64ef86c26ccd2c9528e208eb246c':
            raise AssertionError('original HTTP runner drift')
        driver = driver.decode()
        for old, new in [
            ('return br_mode==9?-1:ctl_writer_current(scope);',
             'if(br_mode==0) rku_native_original();\n    return br_mode==9?-1:ctl_writer_current(scope);'),
            ('if(br_mode==2) wc_fault(1);',
             'if(br_mode==2) {wc_fault(1);uh_event=rku_native_event;}'),
            ('return br_mode==4?-1:ctl_writer_current(scope);',
             'if(br_mode==4) rku_native_late_save();\n    return br_mode==4?-1:ctl_writer_current(scope);'),
            ('close(sv[1]);cases++;if(br_fds()!=before) return 15;',
             'rku_native_clean();close(sv[1]);cases++;if(br_fds()!=before) return 15;'),
            ('free(header);free(script);free(wire);uh_init();',
             'rku_native_assert();free(header);free(script);free(wire);uh_init();')]:
            if driver.count(old)!=1:raise AssertionError('native instrumentation seam: '+old)
            driver=driver.replace(old,new,1)
        (cls.work/'http-mutation-driver.generated.h').write_text(driver)
        text=cls.wrapper.read_text()
        text=text.replace('\n#include "extension-web-http.inc"\n','\n')
        text=text.replace('#include "test-web-review-bundle.c"',
            '#include "extension-web-http.inc"\n'
            '#ifdef WEB_REVIEW_BUNDLE_RUNNER\n'
            'static void rku_native_original(void);\nstatic void rku_native_late_save(void);\n'
            'static void rku_native_event(int);\nstatic void rku_native_clean(void);\n'
            'static void rku_native_assert(void);\n#endif\n'
            '#include "http-mutation-driver.generated.h"')
        cls.wrapper.write_text(text)
        # Existing native codecs create both pending versions; no Python codec.
        samples = []
        for name, symbol, pin in [
            ('test-extension-intent-store.c', 'rki_test_sample',
             '885292bb48d201ed5766bf959e382595dbc33c939d0ac4cbf683a52639d797ef'),
            ('test-extension-job-store.c', 'rkj_test_sample_job',
             'a8bbbdf75affb47609d2c0a0437f3d26cd67f9d4f134582597fe275d0ba0797d')]:
            raw = (DRAFT/name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != pin:
                raise AssertionError('sample drift: '+name)
            text = raw.decode(); start = text.index('void '+symbol+'(')
            samples.append(text[start:text.index('\n}', start)+2])
        with cls.wrapper.open('a') as out:
            out.write('\n'.join(samples)+'\n#include "test-extension-web-http.c"\n')
        cls.command = [str(cls.wrapper) if p == str(cls.original_wrapper) else p
                       for p in cls.command]+cls.composition['flags']+['-I'+str(cls.work)]
        cls.commands = []; cls.native_results = []; cls.wake_runners = []
        old = cls.lib
        for name, flags in [('http-mutation.so', ['-shared','-fPIC','-Wl,-z,defs']),
            ('http-mutation-normal', ['-DWEB_REVIEW_BUNDLE_RUNNER','-DWAKE_REVIEW_RUNNER']),
            ('http-mutation-sanitized', ['-DWEB_REVIEW_BUNDLE_RUNNER','-DWAKE_REVIEW_RUNNER',
                '-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            command = [*cls.command,*flags,'-o',str(cls.work/name)]
            p = subprocess.run(command,capture_output=True,text=True)
            if p.returncode: raise AssertionError(p.stderr)
            cls.commands.append(command)
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.wake_runners.append(cls.work/name)
        for name, function in old.__dict__.items():
            if isinstance(function, C._CFuncPtr):
                getattr(cls.lib,name).argtypes = function.argtypes
                getattr(cls.lib,name).restype = function.restype
        cls.lib.rku_test_save.argtypes = [C.c_char_p,C.c_size_t,C.POINTER(SaveReceipt)]
        cls.lib.rku_test_pending.argtypes = [C.c_int,C.c_void_p]
        cls.lib.uh_first_init(); cls.addClassCleanup(cls.lib.uh_init)

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_EXTENSION_WEB_HTTP_REPORT')
        if report and hasattr(cls, 'commands'):
            destination = Path(report).parent/'generated'; destination.mkdir(exist_ok=True)
            for path in cls.work.iterdir():
                if path.is_file() and (path.suffix in ('.c','.h','.so') or path in cls.wake_runners):
                    (destination/path.name).write_bytes(path.read_bytes())
            Path(report).write_text(json.dumps(dict(commands=cls.commands,
                composition=cls.composition,native=cls.native_results),indent=2)+'\n')

    def setUp(self):
        wake.WakeReview.setUp(self)
        self.put(self.record,b'{"opaque":"synthetic_private"}')
        self.orphan = self.hcls.store/'orphan.json'
        self.orphan.unlink(missing_ok=True)
        self.addCleanup(self.orphan.unlink, missing_ok=True)

    def save(self, raw=b'{"opaque":"synthetic_private","model":"new"}'):
        receipt = SaveReceipt(77,77,77)
        rc = self.lib.rku_test_save(raw,len(raw),C.byref(receipt))
        return rc, tuple(getattr(receipt,n) for n,_ in receipt._fields_)

    def pending(self, version):
        raw = C.create_string_buffer(8193)
        self.assertEqual(self.lib.rku_test_pending(version,raw),0)
        return json.dumps({'lx06_extension_intent_v1':raw.value.decode()}).encode()

    def test_pending_target_or_orphan_stops_before_review_and_actual_http_reports_failure(self):
        for target in (False,True):
            for raw in (self.pending(1),self.pending(2),b'{"lx06_extension_intent_v1":"bad"}'):
                self.setUp(); self.put(self.record if target else self.orphan,raw)
                self.decode(self.source_send(),503)
                self.assertEqual((self.acquired,self.released,self.finished),(0,0,0))
                self.assertEqual(self.values(3,4,5),(0,0,-1))
                self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)
                self.assertEqual(self.lib.rku_test_active(),0)

    def test_prior_full_http_chain_accepts_orphan_pending_new_chain_refuses(self):
        pending=self.pending(2);self.put(self.orphan,pending)
        current=self.lib
        try:
            self.lib=self.previous_library
            self.lib.uh_first_init();self.setUp();self.put(self.orphan,pending)
            self.decode(self.source_send(),200);self.done(accepted=1,managed=0)
        finally:
            self.lib=current;self.lib.uh_first_init()
        self.setUp();self.put(self.orphan,self.pending(2))
        self.decode(self.source_send(),503)
        self.assertEqual((self.acquired,self.released),(0,0))

    def test_original_phase_save_advances_then_catalog_reads_same_complete_record(self):
        raw=b'{"opaque":"synthetic_private","lx06_ctl_v1":"{}","model":"new"}'
        def original(scope, *args):
            self.assertEqual(self.save(raw),(0,(1,0,1)))
            return 0
        self.decode(self.source_send(original=original),200)
        self.done(accepted=1,managed=0)
        self.assertEqual(self.record.read_bytes(),raw)
        self.assertEqual(self.lib.rku_test_active(),0)

    def test_late_save_rejects_before_io_and_cannot_reuse_borrow(self):
        for stage in ('consume','finish','current'):
            self.setUp(); before=self.record.read_bytes()
            def late(*args):
                self.assertEqual(self.save(),(-1,(77,77,77)))
                return 0
            self.actions[stage]=late
            self.decode(self.source_send(),503)
            self.assertEqual(self.record.read_bytes(),before)
            self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)
            self.assertEqual(self.lib.rku_test_active(),0)

    def test_wake_loss_at_settings_file_fsync_refuses_settings_rename(self):
        before=self.record.read_bytes();fired=[]
        def original(*args):
            expected=100+self.values(8)[0]+1
            def event(stage):
                if stage==expected:
                    fired.append(stage);self.put(self.conf,b'# changed during settings IO\n')
            self.event=bundle.EVENT(event);self.lib.uh_set_event(self.event)
            self.assertEqual(self.save(),(-1,(1,-1,0)))
            return 0  # Ignoring the failed save cannot re-enable script commit.
        self.decode(self.source_send(original=original),503)
        self.done();self.assertTrue(fired)
        self.assertEqual(self.record.read_bytes(),before)
        self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)

    def test_settings_directory_fsync_failure_is_not_reported_as_no_change(self):
        raw=b'{"opaque":"synthetic_private","model":"new"}'
        def original(*args):
            self.lib.uh_config(0,0,self.values(8)[0]+2,0)
            self.assertEqual(self.save(raw),(-1,(1,1,0)))
            return 0
        self.decode(self.source_send(original=original),503)
        self.done();self.assertEqual(self.record.read_bytes(),raw)
        self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)

    def test_full_record_and_escaped_values_survive_complete_http_chain(self):
        base=b'{"opaque":"\\u0061","model":""}'
        raw=base[:-2]+b'x'*(8192-len(base))+base[-2:]
        self.assertEqual(len(raw),8192)
        def original(*args):
            self.assertEqual(self.save(raw),(0,(1,0,1)))
            return 0
        self.decode(self.source_send(original=original),200)
        self.done(accepted=1,managed=0)
        self.assertEqual(self.record.read_bytes(),raw)

    def test_invalid_postimage_poisoning_survives_ignored_save_refusal(self):
        for raw in (b'[]',b'{}\0tail',b'x'*8193,self.pending(1),self.pending(2)):
            self.setUp();before=self.record.read_bytes()
            def original(*args):
                self.assertEqual(self.save(raw),(-1,(77,77,77)))
                return 0
            self.decode(self.source_send(original=original),503);self.done()
            self.assertEqual(self.record.read_bytes(),before)
            self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)

    def test_pending_arrival_after_real_file_fsync_blocks_first_script_rename(self):
        fired=[]
        def finish(*args):
            expected=100+self.values(8)[0]+1
            def event(stage):
                if stage==expected:
                    fired.append(stage);self.put(self.orphan,self.pending(2))
            self.event=bundle.EVENT(event);self.lib.uh_set_event(self.event)
            return 0
        self.actions['finish']=finish
        self.decode(self.source_send(),503);self.done(accepted=1)
        self.assertTrue(fired)
        self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)

    def test_peer_settings_change_is_checked_alongside_both_script_directories(self):
        for mode in ('orphan-create','orphan-replace','peer-temporary','peer-persistent','metadata'):
            self.setUp();self.put(self.orphan,b'{}');self.peer('peer.sh')
            def finish(*args):
                if mode=='orphan-create':self.orphan.unlink()
                elif mode=='orphan-replace':
                    tmp=self.hcls.store/'next';self.put(tmp,b'{}');tmp.replace(self.orphan)
                elif mode.startswith('peer-'):
                    self.peer('late.sh',b'exit 2\n',temporary=mode.endswith('temporary'))
                else:self.put(self.meta,b'peer.sh|1\n')
                return 0
            self.actions['finish']=finish
            self.decode(self.source_send(),503);self.done()
            self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)

    def test_expired_save_has_no_authority(self):
        self.decode(self.source_send(),200);self.done(accepted=1,managed=0)
        self.assertEqual(self.save(),(-1,(77,77,77)))
        self.assertEqual(self.lib.rku_test_active(),0)

    def test_normal_and_sanitized_original_http_runner_with_real_wake_component(self):
        source=self.work/'http-header.txt';source.write_bytes(self.header)
        for runner in self.wake_runners:
            command=[str(runner),str(source),str(self.wake),str(self.locks)]
            p=subprocess.run(command,capture_output=True,text=True,timeout=60,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((p.returncode,p.stderr),(0,''),p.stdout+p.stderr)
            self.assertIn('cases=100',p.stdout);self.assertIn('fd_stable=1',p.stdout)
            self.assertIn('saves=10 late_refused=10 pending_v1_v2_refused=10 borrowed_clean=1',p.stdout)
            self.native_results.append(dict(command=command,stdout=p.stdout,stderr=p.stderr))

    def test_http_composition_refuses_non_tmp_reuse_and_missing_fixture_macro(self):
        with self.assertRaises(ValueError):self.preparer.prepare(self.original_wrapper,DRAFT)
        with self.assertRaises(ValueError):self.preparer.prepare(self.original_wrapper,self.work)
        p=subprocess.run([*self.command,'-ULX06_EXTENSION_WEB_HTTP_FIXTURE','-fsyntax-only'],
            capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn('extension web HTTP composition is fixture-only',p.stderr)


if __name__=='__main__':unittest.main()
