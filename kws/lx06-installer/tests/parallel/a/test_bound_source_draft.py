"""Existing settings scope retained before original binding poll and WINDOW.

Host-only source integrity/lock tests; no production lease or device audio.
"""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest

import test_bound_caller_draft as prior


class BoundSource(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt',
                  'attach', 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged',
                  'hook', 'put', 'source_acquire', 'source_release', 'source_send',
                  'snapshot_files', 'assert_free', 'effects', 'run_caller', 'fixture', 'poll', 'take'):
        locals()[_name] = prior.BoundCaller.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.BoundCaller.setUpClass.__func__(cls)
        draft = prior.callers.writers.DRAFT
        for name in ('test-bound-source.c',):
            (cls.work/name).write_bytes((prior.bound.WT1/name).read_bytes())
        (cls.work/'ctl-bound-source.inc').write_bytes((draft/'ctl-bound-source.inc').read_bytes())
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "test-bound-source.c"\n')
        cls.command += ['-DLX06_BOUND_SOURCE_FIXTURE']
        old=cls.lib;cls.source_runners=[]
        for name,flags in (('bound-source.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('bound-source-runner',['-DBOUND_SOURCE_RUNNER']),
            ('bound-source-sanitized',['-DBOUND_SOURCE_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode:raise AssertionError(p.stderr.decode())
            if name.endswith('.so'):cls.lib=C.CDLL(str(cls.work/name))
            else:cls.source_runners.append(cls.work/name)
        for name,f in old.__dict__.items():
            if isinstance(f,C._CFuncPtr):
                getattr(cls.lib,name).argtypes=f.argtypes;getattr(cls.lib,name).restype=f.restype
        cls.lib.bs_prepare.argtypes=[C.c_char_p,C.c_char_p,C.c_uint64,C.c_uint64]
        cls.lib.bs_attach.argtypes=[C.c_void_p]
        cls.lib.bs_identity.argtypes=[C.c_char_p,C.c_uint64,C.c_uint64]

    def setUp(self):
        self.lib.bs_release()
        prior.BoundCaller.setUp(self)
        self.lib.bs_review_config(0)
        self.script=self.persistent/'demo.sh'
        self.record=self.hcls.store/'demo.sh.json'
        self.put(self.script,self.full_header+b'exit 2\n')

    def tearDown(self):
        self.lib.bs_release()  # before fixture cleanups free the ASR owner

    def prepare(self, expected=0):
        self.assertEqual(self.lib.bs_prepare(os.fsencode(self.persistent),b'demo.sh',3,4),expected)

    def start(self):
        self.prepare();f=self.fixture();self.assertEqual(self.lib.bs_attach(f),0)
        self.put(self.signal,b'demo.sh\n')
        self.assertEqual(self.run_caller(),(0,(1,0,0)))
        return f

    def save_record(self, channel='用户{query}'):
        self.put(self.record,json.dumps({'opaque':'fixture_private', 'lx06_ctl_v1':json.dumps(
            {'LX06-LOCAL-CHANNEL':channel},ensure_ascii=False)},ensure_ascii=False).encode())

    def test_retained_settings_lock_survives_writer_scope_and_original_wake_return(self):
        f=self.start()
        with (self.hcls.store/'.lock').open('rb') as fd:
            with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.assertEqual(self.poll(f,'播放晴天')[1].status,1)
        rc,d=self.take(f);self.assertEqual((rc,d.script,d.match.vars[0].value),(0,b'demo.sh','晴天'.encode()))
        self.lib.bs_release()
        with (self.hcls.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_user_overlay_from_same_original_record_drives_window(self):
        self.save_record();f=self.start()
        self.assertEqual(self.poll(f,'用户晴天')[1].status,1)
        rc,d=self.take(f);self.assertEqual((rc,d.match.vars[0].value),(0,'晴天'.encode()))
        self.assertNotIn(b'fixture_private',bytes(d))

    def test_empty_overlay_is_legacy_without_reader(self):
        self.save_record('');f=self.start();rc,d=self.take(f)
        self.assertEqual((rc,d.legacy,self.lib.bc_stat(f,0)),(0,1,0))

    def test_script_body_change_after_header_revokes_before_late_hit(self):
        self.put(self.script,self.full_header+b'exit 2\n#'+b'x'*40000+b'\n')
        f=self.start()
        with self.script.open('ab') as fd:fd.write(b'# changed body\n')
        self.assertEqual(self.poll(f,'播放晴天')[1].status,6)
        self.assertEqual((self.take(f)[0],self.lib.bc_stat(f,2)),(-1,0))

    def test_same_bytes_new_script_inode_is_stale_and_sticky(self):
        f=self.start();old=self.script.with_suffix('.old');self.script.rename(old)
        self.put(self.script,old.read_bytes());self.assertEqual(self.lib.bs_current(),-1)
        self.script.unlink();old.rename(self.script)
        self.assertEqual(self.lib.bs_current(),-1)
        self.assertEqual(self.poll(f,'播放晴天')[1].status,6);self.assertEqual(self.take(f)[0],-1)

    def test_settings_missing_then_appearing_and_same_bytes_replacement_revoke(self):
        for present in (False,True):
            with self.subTest(present=present):
                self.lib.bs_release()
                if present:self.save_record('播放{query}')
                f=self.start()
                if self.record.exists():
                    replacement=self.record.with_suffix('.new');self.put(replacement,self.record.read_bytes())
                    replacement.replace(self.record)
                else:self.save_record()
                self.assertEqual(self.poll(f,'播放晴天')[1].status,6)
                self.assertEqual(self.take(f)[0],-1)

    def test_hit_then_record_change_refuses_take_without_second_match(self):
        f=self.start();self.assertEqual(self.poll(f,'播放晴天')[1].status,1)
        n=self.lib.bc_matches();self.save_record()
        self.assertEqual(self.take(f)[0],-1);self.assertEqual(self.lib.bc_matches(),n)
        self.assertEqual(self.lib.bc_stat(f,5),0)

    def test_lock_replacement_invalidates_source(self):
        f=self.start();lock=self.hcls.store/'.lock';lock.unlink();self.put(lock,b'')
        self.assertEqual(self.poll(f,'播放晴天')[1].status,6);self.assertEqual(self.take(f)[0],-1)

    def test_script_directory_replacement_invalidates_named_root(self):
        f=self.start();old=self.persistent.with_name('persistent-before-source');self.persistent.rename(old)
        self.persistent.mkdir(mode=0o700)
        try:
            self.assertEqual(self.poll(f,'播放晴天')[1].status,6);self.assertEqual(self.take(f)[0],-1)
        finally:self.persistent.rmdir();old.rename(self.persistent)

    def test_identity_mismatch_is_sticky(self):
        self.prepare();self.assertEqual(self.lib.bs_identity(b'other.sh',3,4),-1)
        self.assertEqual(self.lib.bs_current(),-1)

    def test_unsafe_script_and_record_refuse_without_handoff(self):
        before=self.lib.be_handoffs()
        for target in (self.script,self.record):
            with self.subTest(target=target.name):
                self.save_record();target.chmod(0o666)
                self.prepare(-1);self.assertEqual(self.lib.be_handoffs(),before)
                target.chmod(0o600)

    def test_busy_settings_lock_does_not_consume_event(self):
        before=self.lib.be_handoffs()
        self.put(self.hcls.store/'.lock',b'');self.put(self.signal,b'demo.sh\n')
        with (self.hcls.store/'.lock').open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);self.prepare(-1)
        self.assertTrue(self.signal.exists());self.assertEqual(self.lib.be_handoffs(),before)

    def test_changed_binding_does_not_resolve_another_script(self):
        self.prepare();f=self.fixture();self.assertEqual(self.lib.bs_attach(f),0)
        self.put(self.persistent/'other.sh',b'# LX06-OFFICIALWAKEUP: on\nexit 2\n')
        self.put(self.binding,b'other.sh\n');self.put(self.signal,b'demo.sh\n')
        self.run_caller()
        self.assertEqual(self.lib.bc_stat(f,0),0);self.assertEqual(self.take(f)[0],-1)
        self.assertFalse(self.signal.exists());self.assertEqual(self.lib.bs_current(),-1)

    def test_release_cancels_active_reader_exactly_once(self):
        f=self.start();self.assertEqual(self.lib.bc_stat(f,2),1)
        self.lib.bs_release();self.lib.bs_release()
        self.assertEqual((self.lib.bc_stat(f,1),self.lib.bc_stat(f,2)),(1,0))

    def test_corrupt_record_is_rejected_before_any_window(self):
        for raw in (b'',b'{}\x00suffix',b'{"opaque":true}',b'{"lx06_ctl_v1":"bad"}'):
            with self.subTest(raw=raw):
                self.put(self.record,raw);self.prepare(-1)

    def test_required_review_refuses_once_before_any_wake_or_reader(self):
        self.lib.bs_review_config(-1);self.prepare(-1)
        self.assertEqual(self.lib.bs_review_count(),1)
        self.assertEqual(self.lib.bs_current(),-1)
        with (self.hcls.store/'.lock').open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)

    def test_script_change_inside_review_rejects_the_pre_review_snapshot(self):
        self.lib.bs_review_config(2);self.prepare(-1)
        self.assertEqual(self.lib.bs_review_count(),1)
        self.assertTrue(self.script.read_bytes().endswith(b'# changed in review\n'))
        self.lib.bs_review_config(0);self.prepare()

    def test_normal_and_sanitized_cycles_retain_and_release_all_resources(self):
        for runner in self.source_runners:
            p=subprocess.run([str(runner)],capture_output=True,timeout=30,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode());self.assertIn(b'sink=30 fd_stable=1',p.stdout)
            self.assertEqual(p.stderr,b'')

    def test_source_macro_is_required(self):
        p=subprocess.run([*[v for v in self.command if v!='-DLX06_BOUND_SOURCE_FIXTURE'],
            '-shared','-fPIC','-o',str(self.work/'must-refuse-source.so')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'bound settings source',p.stderr)


if __name__=='__main__':unittest.main()
