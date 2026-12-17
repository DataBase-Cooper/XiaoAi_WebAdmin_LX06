"""Original wake sources inside the existing real HTTP/settings review bundle."""
import ctypes as C
import fcntl
import importlib.util
import os
from pathlib import Path
import subprocess
import unittest

import test_web_review_bundle_draft as bundle
import test_web_writer_draft as writers

K = Path(__file__).resolve().parents[3]


class WakeReview(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged'):
        locals()[_name] = bundle.ReviewBundle.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        bundle.ReviewBundle.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('wake_review_extract', writers.DRAFT/'extract-wake-review.py')
        cls.extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.extractor)
        cls.reader_header = cls.work/'wake-readers.generated.h'
        cls.reader_pins = cls.extractor.extract(cls.webd, K/'hooks/xiaoai/official-bind.h', cls.reader_header)
        text = cls.wrapper.read_text().replace('#include "test-web-review-bundle.c"',
            '#include "wake-readers.generated.h"\n#include "ctl-wake-review.inc"\n'
            '#include "test-wake-review.c"\n#include "test-web-review-bundle.c"')
        cls.wrapper.write_text(text)
        cls.command += ['-DLX06_WAKE_REVIEW_FIXTURE','-Wl,--wrap=read','-Wl,--wrap=fopen']
        cls.wake_runners = []
        old = cls.lib
        for name, flags in (('wake-source.so', ['-shared','-fPIC','-Wl,-z,defs']),
            ('wake-source-runner', ['-DWEB_REVIEW_BUNDLE_RUNNER','-DWAKE_REVIEW_RUNNER']),
            ('wake-source-sanitized', ['-DWEB_REVIEW_BUNDLE_RUNNER','-DWAKE_REVIEW_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p = subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if name.endswith('.so'): cls.lib = C.CDLL(str(cls.work/name))
            else: cls.wake_runners.append(cls.work/name)
        for name, function in old.__dict__.items():
            if isinstance(function, C._CFuncPtr):
                getattr(cls.lib,name).argtypes = function.argtypes
                getattr(cls.lib,name).restype = function.restype
        cls.lib.wr_acquire.argtypes = [C.c_void_p,C.c_char_p,C.c_char_p]
        cls.lib.wr_word.argtypes, cls.lib.wr_word.restype = [C.c_uint], C.c_char_p
        cls.lib.wr_bound.restype = C.c_char_p
        cls.lib.uh_first_init();cls.addClassCleanup(cls.lib.uh_init)

    def setUp(self):
        bundle.ReviewBundle.setUp(self)
        self.lib.wr_fault(0)
        self.wake = self.work/'wake-source';self.locks = self.work/'wake-locks'
        for path in (self.wake,self.locks):
            if path.is_symlink():path.unlink()
            path.mkdir(exist_ok=True);path.chmod(0o700)
            for entry in path.iterdir():
                if entry.is_dir() and not entry.is_symlink():entry.rmdir()
                else:entry.unlink()
        self.lock = self.locks/'lx06-ww-mutate.lock';self.put(self.lock,b'')
        self.conf = self.wake/'wakeword.conf'
        self.switch = self.wake/'official_xiaoai'
        self.binding = self.wake/'official_bind'
        self.put(self.conf, 'word=音乐助手|threshold=0.18|enabled=1\n'
                            'word=测试词语|threshold=0.46|enabled=0\n'.encode())
        self.put(self.switch,b'0\n');self.put(self.binding,b'demo.sh\n')
        self.source_acquired = 0
        self.actions = {'acquire':self.source_acquire, 'current':lambda *args:self.lib.wr_current(),
                        'release':self.source_release}
        self.addCleanup(self.lib.wr_release)

    def hook(self, name, *args):
        return bundle.ReviewBundle.hook(self,name,*args)

    def put(self, path, data):
        path.write_bytes(data);path.chmod(0o600)

    def source_acquire(self, scope):
        rc = self.lib.wr_acquire(scope,os.fsencode(self.wake),os.fsencode(self.locks))
        if rc:return rc
        self.source_acquired += 1
        self.snapshot = tuple(self.lib.wr_word(i).decode() for i in range(self.lib.wr_count()))
        return 0

    def source_release(self, *args):
        rc = self.lib.wr_release()
        self.assertEqual(self.lib.wr_active(),0)
        with self.lock.open('rb') as lock:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return rc

    def source_send(self, **kwargs):
        def official(scope, out):
            self.assertEqual(self.lib.wr_current(),0)
            out[0] = self.lib.wr_official();return 0
        return self.send(official=official,**kwargs)

    def refused_acquire(self):
        self.decode(self.source_send(),503)
        self.assertEqual(self.source_acquired,0);self.assertEqual(self.released,0)
        self.assertEqual(self.lib.wr_active(),0);self.unchanged()

    def test_original_words_switch_binding_and_mutation_lock_are_consumed(self):
        def finish(*args):
            self.assertEqual(self.snapshot,('音乐助手','测试词语'))
            self.assertEqual((self.lib.wr_official(),self.lib.wr_binding(),self.lib.wr_bound()),(0,1,b'demo.sh'))
            with self.lock.open('rb') as lock:
                with self.assertRaises(BlockingIOError):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            return 0
        self.actions['finish'] = finish
        self.decode(self.source_send(),200);self.done(accepted=1,managed=0)
        self.assertEqual(self.snapshot,('音乐助手','测试词语'))
        self.assertFalse(self.reports[0]['runtime_authorized'])

    def test_original_matcher_rejects_a_declared_phrase_equal_to_an_enrolled_word(self):
        self.content = ('# LX06-PHONE-APPS: qishui\n# LX06-LOCAL-CHANNEL: 音乐助手\n'
                        '# LX06-EXIT-QISHUI: bye\nexit 2\n').encode()
        self.decode(self.source_send(),503);self.done();self.unchanged()
        self.assertFalse(self.reports[0]['saveable'])

    def test_missing_sources_are_explicit_empty_and_official_on(self):
        for path in (self.conf,self.switch,self.binding):path.unlink()
        def finish(*args):
            self.assertEqual((self.snapshot,self.lib.wr_official(),self.lib.wr_binding(),self.lib.wr_bound()),((),1,0,b''))
            return 0
        self.actions['finish'] = finish
        self.decode(self.source_send(),200);self.done(accepted=1,managed=0)

    def test_busy_lock_refuses_without_wait_or_unlocking_its_owner(self):
        with self.lock.open('rb') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.refused_acquire()
            with self.lock.open('rb') as second:
                with self.assertRaises(BlockingIOError):fcntl.flock(second,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_missing_lock_is_not_created_and_outside_scope_is_rejected(self):
        self.lock.unlink();self.refused_acquire();self.assertFalse(self.lock.exists())
        self.assertEqual(self.lib.wr_acquire(None,os.fsencode(self.wake),os.fsencode(self.locks)),-1)

    def test_unsafe_source_types_permissions_links_and_embedded_nul_refuse(self):
        for which, mode in (('conf','symlink'),('conf','fifo'),('conf','hardlink'),
                            ('switch','symlink'),('binding','nul'),('conf','nul'),
                            ('lock','symlink'),('lock','writeable'),('conf','directory')):
            with self.subTest(which=which,mode=mode):
                self.setUp();path=getattr(self,which);prior=path.read_bytes();path.unlink()
                if mode=='symlink':
                    target=self.work/'unsafe-target';self.put(target,prior);path.symlink_to(target)
                elif mode=='hardlink':os.link(self.switch,path)
                elif mode=='fifo':os.mkfifo(path,0o600)
                elif mode=='directory':path.mkdir()
                else:self.put(path,b'bad\0input' if mode=='nul' else prior);path.chmod(0o666 if mode=='writeable' else 0o600)
                self.refused_acquire()

    def test_capacity_and_invalid_binding_refuse_without_partial_snapshot(self):
        cases = [(self.conf,b'#'*8193),(self.switch,b'1'*8193),(self.binding,b'a'*80),
                 (self.binding,b'../invalid\n'),(self.conf,('\n'.join('word='+s for s in
                  ('甲甲','乙乙','丙丙','丁丁','戊戊','己己','庚庚'))+'\n').encode())]
        for path, data in cases:
            with self.subTest(path=path,data_size=len(data)):
                self.setUp();self.put(path,data);self.refused_acquire()

    def test_original_legacy_filtering_and_official_leading_byte_semantics(self):
        for value, expected in ((b'',1),(b'0anything',0),(b' 0',1),(b'1\0private',1)):
            self.setUp();self.put(self.switch,value)
            self.put(self.conf,'junk\nword=invalid|threshold=0.18\nword=旧词|threshold=0.46|enabled=0\n'.encode())
            def finish(*args):
                self.assertEqual(self.snapshot,('旧词',));self.assertEqual(self.lib.wr_official(),expected);return 0
            self.actions['finish']=finish
            self.decode(self.source_send(),200);self.done(accepted=1,managed=0)

    def test_full_bytes_replacement_missing_appearance_and_lock_identity_are_sticky(self):
        for mode in ('conf','switch-tail','binding','replace-same','lock-replace','missing'):
            self.setUp()
            if mode=='missing':self.conf.unlink()
            def finish(*args):
                if mode=='replace-same':
                    new=self.wake/'next';self.put(new,self.conf.read_bytes());new.replace(self.conf)
                elif mode=='lock-replace':self.lock.unlink();self.put(self.lock,b'')
                elif mode=='missing':self.put(self.conf,b'# new\n')
                else:
                    path={'conf':self.conf,'switch-tail':self.switch,'binding':self.binding}[mode]
                    with path.open('ab') as f:f.write(b'changed')
                self.assertEqual(self.lib.wr_current(),-1)
                self.assertEqual(self.lib.wr_current(),-1)
                return 0
            self.actions['finish']=finish
            self.decode(self.source_send(),503);self.done();self.unchanged()

    def test_directory_replacement_and_ancestor_symlinks_refuse(self):
        moved=self.work/'retired-wake'
        def finish(*args):
            self.wake.rename(moved);self.wake.mkdir(mode=0o700);return 0
        self.actions['finish']=finish
        try:self.decode(self.source_send(),503);self.done();self.unchanged()
        finally:
            self.wake.rmdir();moved.rename(self.wake)
        self.setUp()
        alias=self.work/'wake-alias';alias.symlink_to(self.work,target_is_directory=True)
        self.actions['acquire']=lambda scope:self.lib.wr_acquire(scope,os.fsencode(alias/'wake-source'),os.fsencode(self.locks))
        try:self.refused_acquire()
        finally:alias.unlink()

    def test_original_io_errors_cannot_become_empty_words_or_default_official_state(self):
        for mode in (1,2,3):
            self.setUp();self.lib.wr_fault(mode);self.refused_acquire()

    def test_change_at_original_fsync_preserves_old_target_and_accepted_audit(self):
        def finish(*args):
            expected=100+self.values(8)[0]+1
            def event(stage):
                if stage==expected:
                    with self.conf.open('ab') as f:f.write(b'# changed\n')
            self.event=bundle.EVENT(event);self.lib.uh_set_event(self.event);return 0
        self.actions['finish']=finish
        self.decode(self.source_send(),503);self.done(accepted=1)
        self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)

    def test_cancel_deadline_session_and_external_owner_still_control_commit(self):
        for action in (1,2,3,4,5):
            self.setUp()
            def finish(*args):self.lib.ud_boundary(action);return 0
            self.actions['finish']=finish
            self.decode(self.source_send(),503);self.done();self.unchanged()
        self.setUp()
        self.actions['finish']=lambda *args:setattr(self,'valid',False) or 0
        self.decode(self.source_send(),503);self.done();self.unchanged()

    def test_normal_and_sanitized_original_http_runner_with_real_wake_component(self):
        source=self.work/'wake-header.txt';source.write_bytes(self.header)
        for runner in self.wake_runners:
            p=subprocess.run([str(runner),str(source),str(self.wake),str(self.locks)],capture_output=True,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertIn(b'cases=100',p.stdout);self.assertIn(b'fd_stable=1',p.stdout)

    def test_extraction_pin_output_and_fixture_guards_refuse(self):
        with self.assertRaises(ValueError):
            self.extractor.extract(self.webd,K/'hooks/xiaoai/official-bind.h',self.reader_header)
        drift=self.work/'drift.c';drift.write_bytes(self.webd.read_bytes()+b'\n')
        with self.assertRaises(ValueError):
            self.extractor.extract(drift,K/'hooks/xiaoai/official-bind.h',self.work/'new-readers.h')
        p=subprocess.run(['cc','-x','c','-c','-o','/dev/null','-'],cwd=writers.DRAFT,
            input=b'#include "ctl-wake-review.inc"\n',capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'wake review component is fixture-only',p.stderr)


if __name__ == '__main__':unittest.main()
