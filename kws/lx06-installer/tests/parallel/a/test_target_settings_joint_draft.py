"""Complete editors -> authenticated HTTP -> original joint save/readback."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time

import test_target_settings_form_draft as prior
from target_settings_joint_draft import JointTargetSave, JointTargetSettingsHttpService
from settings_draft import Invalid

DRAFT = prior.prior.prior.prior.DRAFT


class TargetSettingsJointTest(prior.TargetSettingsHttpTest):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.lib
        spec = importlib.util.spec_from_file_location('target_joint_prepare',
            DRAFT/'prepare-target-settings-joint.py')
        cls.joint_preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.joint_preparer)
        official = cls.webd.parent.parent/'xiaoai/official-bind.h'
        cls.joint_composition = cls.joint_preparer.prepare(cls.wrapper, cls.work, cls.webd, official)
        cls.wrapper = Path(cls.joint_composition['wrapper'])
        text = cls.wrapper.read_text()
        marker = '#include "test-recognition-target-preview.c"'
        text = cls.joint_preparer.once(text,marker,
            '#ifdef RJT_RUNNER\n#define RTP_RUNNER\n#define main rjt_prior_preview_main\n#endif\n'+marker+
            '\n#ifdef RJT_RUNNER\n#undef main\n#endif')
        cls.wrapper.write_text(text+'\nvoid ru_io_config(const char *,int);\n#include "test-target-settings-joint.c"\n')
        cls.flags += cls.joint_composition['flags']
        io = (DRAFT/'test-recognition-catalog-io.c').read_text()
        (cls.work/'recognition-unbind-base-io.generated.h').write_text(
            cls.joint_preparer.once(io, 'int __wrap_fsync(int fd)', 'int ru_prior_fsync(int fd)'))
        cls.sources[1] = str(cls.wrapper)
        cls.sources[-1] = str(DRAFT/'test-recognition-unbind-io.c')
        cls.build('target-settings-joint.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'target-settings-joint.so';cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.lib, name)
                target.argtypes, target.restype = fn.argtypes, fn.restype
        cls.lib.ru_io_config.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_io_stat.argtypes = [C.c_int]
        cls.joint_runners = []
        for name,extra in [('target-joint-normal',[]),('target-joint-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name,['-DRJT_RUNNER',*extra]);cls.joint_runners.append(cls.work/name)
        cls.joint_outputs = []

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        report = os.environ.get('LX06_TARGET_JOINT_REPORT')
        if report:
            names = ['target-joint.generated.h', cls.wrapper.name, 'joint-unbind-original.generated.h',
                     'joint-wake-readers.generated.h', 'recognition-unbind-base-io.generated.h',
                     'target-settings-joint.so',*[p.name for p in cls.joint_runners]]
            Path(report).write_text(json.dumps(dict(composition=cls.joint_composition,
                artifacts={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                native_joint_outputs=cls.joint_outputs), indent=2)+'\n')

    def setUp(self):
        super().setUp()
        self.service.dispose()
        self.wake = self.base/'wake';self.wake.mkdir(mode=0o700)
        self.locks = self.base/'locks';self.locks.mkdir(mode=0o700)
        self.wake_lock = self.locks/'lx06-ww-mutate.lock';self.wake_lock.touch(mode=0o600)
        self.binding = self.wake/'official_bind';self.binding.write_bytes(b'target.sh\n');self.binding.chmod(0o600)
        self.session._joint_wake, self.session._joint_locks = self.wake, self.locks
        self.lib.ru_io_config(os.fsencode(self.wake), 0)
        self.service = JointTargetSettingsHttpService(self.session, self.audit_observer,
            lambda:self.h.jh_gate()==0, fixture_only=True)
        self.addCleanup(self.service.dispose)
        self.assertEqual(self.h.jh_begin(self.cookie, self.service.callback), 0)

    def visible(self):
        return [(p.read_bytes(),p.stat().st_ino,p.stat().st_mtime_ns) if p.exists() else None
                for p in (self.record,self.binding,self.script)]

    def test_complete_target_off_and_ctl_save_use_joint_owner_once(self):
        view = self.load_both();before = self.visible()
        request = self.patch(view, changes={'official.mode':'off'})
        status, review, _ = self.attempt(1, request)
        self.assertEqual((status,review['saveable'],review['joint']['required'],review['joint']['attempted']),
                         (200,True,1,0))
        self.assertEqual(self.visible(),before)
        self.assertEqual(len(review['ctl']['apps'][0]['rows']),287)
        saved = self.attempt(2,request)[1]
        self.assertEqual((saved['rc'],saved['outcome'],saved['joint']['attempted']),(0,'confirmed',1))
        self.assertEqual(saved['view']['ctl'],review['ctl']);self.assertEqual(self.binding.read_bytes(),b'')
        stored = json.loads(self.record.read_bytes())
        self.assertEqual(json.loads(stored['fixture_rec'])['channels']['official']['mode'],'off')
        self.assertEqual(json.loads(stored['lx06_ctl_v1'])['LX06-QISHUI-CTL-TIMEOUT'],'end')
        self.assertEqual(self.lib.ru_io_stat(0),1);self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertEqual(self.attempt(2,request)[0],503)
        before = self.visible();staged = self.attempt(3)[1]
        self.assertEqual(staged['observation'],dict(binding=1,official_mode=0,official_kws_enabled=1,unbind_required=0))
        self.assertEqual(self.visible(),before)
        self.assertEqual(self.attempt(4,dict(revision=staged['view']['revision']))[0],200)
        self.assertEqual(self.visible(),before)

    def test_partial_uncertain_and_lost_response_never_retry_on_readback(self):
        for fault in ('partial','uncertain','lost'):
            self.service.dispose()
            self.service = JointTargetSettingsHttpService(self.session,self.audit_observer,
                lambda:self.h.jh_gate()==0,fixture_only=True)
            self.addCleanup(self.service.dispose);self.h.jh_begin(self.cookie,self.service.callback)
            self.binding.write_bytes(b'target.sh\n');self.policy(name='target.sh',opaque='synthetic_private')
            view = self.load_both();request = self.patch(view,changes={'official.mode':'off'})
            self.lib.ru_io_config(os.fsencode(self.wake),{'partial':1,'uncertain':2,'lost':0}[fault])
            self.h.jh_config(32 if fault=='lost' else 0,0,0)
            status,saved,_ = self.attempt(2,request)
            self.h.jh_config(0,0,0);self.lib.ru_io_config(os.fsencode(self.wake),0)
            if fault=='lost': self.assertIsNone(status)
            else:
                self.assertEqual((status,saved['rc'],saved['outcome']),
                                 (200,2,'unbind_failed') if fault=='partial' else (200,1,'uncertain'))
                self.assertNotIn('view',saved)
            before = self.visible();self.assertEqual(self.attempt(2,request)[0],503)
            staged = self.attempt(3)[1]
            self.assertEqual(staged['observation']['binding'],2 if fault=='partial' else 1)
            self.assertEqual(staged['observation']['unbind_required'],int(fault=='partial'))
            self.assertEqual(self.visible(),before)
            self.assertEqual(self.attempt(4,dict(revision=staged['view']['revision']))[0],200)
            self.assertEqual(self.visible(),before)

    def test_joint_read_audit_under_both_locks_and_callback_cancel(self):
        original = self.audit_observer.inspect
        # Observe through the original audit, not a permissive replacement.
        calls = []
        def inspect(candidate):
            for lock in (self.store/'.lock',self.wake_lock):
                with lock.open('rb') as fd:
                    with self.assertRaises(BlockingIOError):fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(Invalid):self.service.form.readback()
            calls.append(1);return original(candidate)
        self.audit_observer.inspect = inspect
        self.load_both();self.assertEqual(len(calls),1)
        before = self.visible()
        def cancel(candidate):
            result = original(candidate);self.service.dispose();return result
        self.audit_observer.inspect = cancel
        self.assertEqual(self.attempt(3)[0],503)
        self.assertEqual(self.visible(),before);self.assertEqual(self.lib.rtv_test_live(),0)

    def test_missing_empty_other_bindings_kws_and_malformed_reads(self):
        self.full()
        for raw,kind in [(None,0),(b' \r\n',1),(b'other.sh\n',3),(b'target.sh\n',2)]:
            if raw is None:self.binding.unlink(missing_ok=True)
            else:self.binding.write_bytes(raw)
            switch = self.wake/'official_xiaoai';switch.write_bytes(b'0');switch.chmod(0o600)
            before = self.visible();staged = self.attempt(3)[1]
            self.assertEqual((staged['observation']['binding'],staged['observation']['official_kws_enabled']),(kind,0))
            self.assertEqual(self.visible(),before)
            self.assertNotIn('other.sh',json.dumps(staged))
        self.binding.write_bytes(b'bad\x00')
        self.assertEqual(self.attempt(3)[0],503)
        self.assertEqual(self.lib.rtv_test_live(),0)

    def test_source_change_lock_busy_invalid_half_and_full_record_refuse_all(self):
        view = self.load_both();request = self.patch(view,changes={'official.mode':'off'},
            values={'LX06-QISHUI-CTL':'same => control op=pause\nsame => control op=resume'})
        before = self.visible()
        self.assertFalse(self.attempt(1,request)[1]['saveable'])
        self.assertNotEqual(self.attempt(2,request)[1]['rc'],0);self.assertEqual(self.visible(),before)
        view = self.adopt_both();request = self.patch(view,changes={'official.mode':'off'})
        with self.wake_lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.assertEqual(self.attempt(3)[0],503)
        self.assertEqual(self.visible(),before)
        view = self.adopt_both();request = self.patch(view,changes={'official.mode':'off'})
        self.script.write_bytes(self.script.read_bytes()+b'# changed\n');before = self.visible()
        self.assertNotEqual(self.attempt(2,request)[1]['rc'],0);self.assertEqual(self.visible(),before)
        self.record.write_bytes(b'{"opaque":"'+b'x'*(8192-13)+b'"}');self.record.chmod(0o600)
        view = self.adopt_both();before = self.visible()
        self.assertNotEqual(self.attempt(2,self.patch(view,changes={'official.mode':'off'}))[1]['rc'],0)
        self.assertEqual(self.visible(),before)

    def test_twenty_joint_save_restore_read_adopt_cycles_fds_stable(self):
        view = self.load_both();before = len(os.listdir('/proc/self/fd'))
        for i in range(20):
            self.binding.write_bytes(b'target.sh\n')
            view = self.adopt_both()
            request = self.patch(view,changes={'official.mode':'off'}) if i%2==0 else self.request(view,restore=['official'])
            self.assertEqual(self.attempt(2,request)[1]['rc'],0)
            self.assertEqual(self.lib.rtv_test_live(),0)
            view = self.adopt_both()
            self.assertEqual(self.lib.rtv_test_live(),1)
            self.assertEqual(len(os.listdir('/proc/self/fd')),before)

    def test_joint_read_capacity_allocation_and_dependency_pin_fail_closed(self):
        self.full();before=self.visible()
        self.service.form._editor_class=lambda session,gate:JointTargetSave(session,gate=gate,budget=8192)
        self.assertEqual(self.attempt(0)[0],503)
        self.assertEqual(self.visible(),before);self.assertEqual(self.lib.rtv_test_live(),0)
        self.service.form._editor_class=JointTargetSave
        self.lib.rtv_test_fault(1)
        try:self.assertEqual(self.attempt(0)[0],503)
        finally:self.lib.rtv_test_fault(0)
        self.assertEqual(self.visible(),before);self.assertEqual(self.lib.rtv_test_live(),0)
        self.assertEqual(self.attempt(0)[0],200)
        self.assertEqual(self.visible(),before)
        original=self.joint_preparer.PINS
        self.joint_preparer.PINS=dict(original,**{'recognition-unbind.inc':'0'*64})
        try:
            with self.assertRaisesRegex(ValueError,'dependency drift'):
                self.joint_preparer.prepare(self.wrapper,self.work,self.webd,self.webd.parent.parent/'xiaoai/official-bind.h')
        finally:self.joint_preparer.PINS=original

    def test_native_joint_plain_and_sanitizers(self):
        self.full()
        for runner in self.joint_runners:
            result = subprocess.run([str(runner),str(self.base),str(self.wake),str(self.locks)],
                text=True,capture_output=True,timeout=600,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            report=json.loads(result.stdout)
            self.assertEqual((report['loops'],report['joint_cases']),(20,20))
            self.assertEqual(result.stderr.count(' complete\n'),20)
            self.joint_outputs.append(dict(runner=runner.name,result=report))

    def test_original_controllers_joint_partial_and_lost_response_over_http(self):
        self.full()
        node = shutil.which('node') or shutil.which('node.exe');self.assertIsNotNone(node)
        driver = Path(__file__).with_name('target_settings_joint_integration.cjs')
        name = subprocess.check_output(['wslpath','-w',str(driver)],text=True).strip() if node.endswith('.exe') else str(driver)
        process = subprocess.Popen([node,name],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True,encoding='utf-8')
        self.addCleanup(lambda:process.kill() if process.poll() is None else None)
        selector = selectors.DefaultSelector();self.addCleanup(selector.close)
        selector.register(process.stdout,selectors.EVENT_READ)
        done = None;counts = {};deadline = time.monotonic()+120;drop_response=False
        while time.monotonic()<deadline:
            self.assertTrue(selector.select(max(0,deadline-time.monotonic())),'Node RPC timeout')
            line = process.stdout.readline()
            if not line:break
            request = json.loads(line)
            if request.get('done'):done=request;break
            kind = request['kind'];counts[kind]=counts.get(kind,0)+1
            if kind=='fault':
                self.lib.ru_io_config(os.fsencode(self.wake),int(request['payload']=='partial'))
                drop_response=request['payload']=='lost'
                self.h.jh_config(0,0,0)
                status,result=200,{}
            elif kind=='binding':
                self.binding.write_bytes(b'target.sh\n');status,result=200,{}
            else:
                op = dict(load=0,review=1,write=2,readback=3,adopt=4)[kind]
                self.h.jh_config(32 if drop_response and kind=='write' else 0,0,0)
                status,result,_ = self.attempt(op,request.get('payload'))
                self.h.jh_config(0,0,0)
            process.stdin.write(json.dumps(dict(ok=status==200,result=result),ensure_ascii=False)+'\n')
            process.stdin.flush()
        process.stdin.close();process.wait(timeout=10)
        error = process.stderr.read();process.stdout.close();process.stderr.close()
        self.assertEqual(process.returncode,0,error)
        self.assertEqual(done,dict(done=True,joint_settings='passed',runtime_authorized=False))
        self.assertEqual(counts['write'],4)
        self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(json.loads(json.loads(self.record.read_bytes())['fixture_rec'])['channels']['official']['mode'],'off')


for _name in dir(prior.TargetSettingsHttpTest):
    if _name.startswith('test_') and _name not in TargetSettingsJointTest.__dict__:
        setattr(TargetSettingsJointTest,_name,None)
