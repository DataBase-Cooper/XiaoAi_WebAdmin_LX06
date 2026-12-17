"""Joint uninstall/binding through original HTTP/session/connection owners."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest

import test_recognition_uninstall_binding_draft as binding
import test_recognition_uninstall_draft as recognition
import test_web_connection_draft as connections
import test_web_uninstall_draft as uninstall
import test_web_uninstall_http_draft as http

DRAFT = binding.DRAFT


class RecognitionUninstallBindingHttp(unittest.TestCase):
    build = binding.RecognitionUninstallBinding.__dict__['build']
    run_patch = binding.RecognitionUninstallBinding.__dict__['run_patch']
    for _method in ('seed', 'state', 'attach', 'value', 'wire', 'attempt'):
        locals()[_method] = getattr(http.WebUninstallHttp, _method)
    peer = recognition.RecognitionUninstall.peer
    policy = recognition.RecognitionUninstall.policy

    @classmethod
    def setUpClass(cls):
        binding.RecognitionUninstallBinding.setUpClass.__func__(cls)
        cls.connection_pins = connections.extractor.extract(cls.webd, cls.work/'web-connections.generated.h')
        spec = importlib.util.spec_from_file_location('ubh_extract', DRAFT/'extract-web-uninstall-http.py')
        cls.http_extractor = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.http_extractor)
        cls.sessions = cls.work/'sessions'
        cls.http_pins = cls.http_extractor.extract(cls.webd, cls.work/'web-uninstall-http.generated.h', cls.sessions)
        source = cls.wrapper.read_text().replace('#include "test-web-uninstall-hooks.c"',
            '#include "web-uninstall-http.generated.h"\n#define app_json_str uninstall_name_shim\n'
            '#include "test-web-uninstall-hooks.c"\n#undef app_json_str').replace(
            '#include "ctl-web-uninstall.inc"',
            '#include "ctl-web-request.inc"\n#include "web-connections.generated.h"\n'
            '#include "ctl-web-connection.inc"\n#include "ctl-web-uninstall.inc"\n'
            '#include "ctl-web-uninstall-connection.inc"\n#include "ctl-web-uninstall-http.inc"')
        cls.wrapper = cls.work/'uninstall-binding-http.c'
        cls.wrapper.write_text(source+'\n#include "ctl-web-session.inc"\n'
            '#include "recognition-uninstall-http.inc"\n#include "recognition-uninstall-binding-http.inc"\n'
            '#define route uc_synthetic_route\n#define WEB_UNINSTALL_CONNECTION_NO_MAIN\n'
            '#include "test-web-uninstall-connection.c"\n#undef route\n'
            '#include "test-recognition-uninstall-binding-http.c"\n')
        cls.sources[1] = str(cls.wrapper)
        cls.flags += ['-DLX06_RECOGNITION_UNINSTALL_HTTP_FIXTURE', '-DLX06_RECOGNITION_UNINSTALL_BINDING_HTTP_FIXTURE']
        inputs=[Path(__file__),*[DRAFT/name for name in (
            'recognition-uninstall-binding-http.inc','test-recognition-uninstall-binding-http.c',
            'recognition-uninstall-http.inc','recognition-uninstall-binding.inc','recognition-uninstall.inc',
            'ctl-web-session.inc','ctl-web-uninstall-http.inc','ctl-web-connection.inc')]]
        input_hashes={str(path.relative_to(cls.webd.parents[4])):hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
        cls.build('uninstall-binding-http.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.http_library = cls.work/'uninstall-binding-http.so'
        cls.http_lib = C.CDLL(str(cls.http_library))
        signatures = {'uc_attach': [C.c_int]*3, 'uc_receive': [C.c_int], 'uc_config': [C.c_int]*3,
            'uc_value': [C.c_int], 'ubh_value': [C.c_int], 'ubh_init': [C.c_char_p,C.c_char_p,C.c_int],
            'ubh_revoke': [C.c_int], 'ubh_events': [uninstall.EVENT], 'uninst_config': [C.c_int]*6,
            'ub_config': [C.c_char_p,C.c_int], 'ro_fault': [C.c_int], 'rr_config': [C.c_int]*3,
            'ru_unlink_fault': [C.c_int]}
        for name,args in signatures.items():getattr(cls.http_lib,name).argtypes = args
        cls.http_lib.uninst_response.restype = C.c_char_p
        cls.http_lib.uc_first_init();cls.addClassCleanup(cls.http_lib.http_init)
        cls.http_runners=[];cls.http_outputs=[]
        for name, flags in [('uninstall-binding-http-runner', []), ('uninstall-binding-http-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            cls.build(name, ['-DUNINSTALL_BINDING_HTTP_RUNNER', *flags]);cls.http_runners.append(cls.work/name)
        if os.environ.get('LX06_UNINSTALL_BINDING_HTTP_REPORT'):
            def report():
                names=('uninstall-binding-http.c','web-connections.generated.h','web-uninstall-http.generated.h',
                    'ub-original.generated.h','ub-readers.generated.h','web-uninstall.generated.h',
                    'uninstall-binding-http.so',*[p.name for p in cls.http_runners])
                Path(os.environ['LX06_UNINSTALL_BINDING_HTTP_REPORT']).write_text(json.dumps(dict(
                    fixture_inputs_raw_sha256=input_hashes,
                    fixture_inputs_unchanged=all(hashlib.sha256(path.read_bytes()).hexdigest()==input_hashes[
                        str(path.relative_to(cls.webd.parents[4]))] for path in inputs),
                    original_binding_sha256=cls.binding_pins, original_reader_sha256=cls.reader_pins,
                    original_uninstall_sha256=cls.uninstall_pins, original_http_sha256=cls.http_pins,
                    original_connection_sha256=cls.connection_pins,
                    private_build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    executed_runners=cls.http_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    def setUp(self):
        self.lib = self.http_lib
        http.WebUninstallHttp.setUp(self)
        for record in self.store.glob('*.json'):
            if record!=self.record:record.unlink()
        tmp=tempfile.TemporaryDirectory(prefix='binding-http-',dir=self.work);self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name);self.wake=self.base/'wake';self.locks=self.base/'locks'
        self.wake.mkdir(mode=0o700);self.locks.mkdir(mode=0o700)
        self.lock=self.locks/'lx06-ww-mutate.lock';self.lock.write_bytes(b'');self.lock.chmod(0o600)
        self.binding=self.wake/'official_bind';self.binding.write_bytes(b'uninstall.sh\n');self.binding.chmod(0o600)
        self.init();self.errors=[]
        self.addCleanup(self.lib.ubh_events,uninstall.EVENT())

    def init(self, mode=0):self.lib.ubh_init(os.fsencode(self.wake),os.fsencode(self.locks),mode)

    def fresh(self, mode=0):
        self.seed();self.sessions.write_text('offline-session-a\noffline-session-b\n')
        self.binding.write_bytes(b'uninstall.sh\n');self.init(mode)

    def receipt(self):return [self.lib.ubh_value(i) for i in range(7)]

    def events(self, callback):
        def safe(stage):
            try:callback(stage)
            except BaseException as error:self.errors.append(error)
        self.event_callback=uninstall.EVENT(safe);self.lib.ubh_events(self.event_callback)

    def assert_released(self):
        http.WebUninstallHttp.assert_released(self)
        self.assertEqual([self.lib.ubh_value(i) for i in (8,14,15)], [0,0,0])
        self.assertEqual((self.lib.ru_live(),self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0,0))
        with self.lock.open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if self.errors:raise self.errors[0]

    def test_success_publishes_receipt_before_internal_sink_and_preserves_peer(self):
        p=self.peer();r=self.policy();before=[(x.read_bytes(),x.stat().st_ino) for x in (p,r)]
        observed=[]
        def event(stage):
            if stage==5000:
                observed.append(self.receipt());self.assertEqual(self.lib.ubh_value(15),1)
                self.assertEqual([self.value(i) for i in (7,8,10,12)][1:],[1,1,1])
                for path in (self.lock,self.store/'.lock'):
                    with path.open('rb') as fd:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.events(event)
        self.assertEqual(self.attempt(),200);self.assertEqual(self.state(),(False,False,False,False))
        self.assertEqual(self.receipt(),[6,1,1,1,0,0,0]);self.assertEqual(observed,[self.receipt()])
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.lib.ubh_value(7),1)
        self.assertEqual([(x.read_bytes(),x.stat().st_ino) for x in (p,r)],before)
        self.assertEqual([self.lib.ubh_value(i) for i in (9,10,11,12,13)],[1,1,1,0,0])
        self.assertEqual(self.lib.rec_test_calls(),0)

    def test_unauthorized_or_malformed_never_enters_joint_scope_or_publishes_receipt(self):
        for args,status in (({'cookie':None},401),({'cookie':b'webd=wrong'},401),
                ({'body':b'{"name":"../bad"}'},400),({'body':b'{"name":"x","name":"y"}'},400)):
            self.fresh();self.assertEqual(self.attempt(**args),status)
            self.assertEqual(self.receipt(),[77]*7);self.assertEqual(self.lib.ubh_value(7),0)
            self.assertEqual(self.state(),(True,True,True,True));self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_non_target_empty_absent_binding_are_zero_writes(self):
        for raw in (b'peer.sh\n',b'',None):
            self.fresh()
            if raw is None:self.binding.unlink()
            else:self.binding.write_bytes(raw)
            before=None if raw is None else (self.binding.read_bytes(),self.binding.stat().st_ino)
            self.assertEqual(self.attempt(),200);self.assertEqual(self.receipt(),[6,0,0,0,-1,-1,0])
            self.assertEqual(None if not self.binding.exists() else (self.binding.read_bytes(),self.binding.stat().st_ino),before)

    def test_binding_failures_are_handler_failures_even_when_request_returns_zero(self):
        for mode in (1,2,3):
            self.fresh(mode);self.assertEqual(self.attempt(),503)
            self.assertEqual(self.value(1),0);self.assertEqual(self.state(),(False,False,False,True))
            self.assertEqual(self.receipt()[1:4],[1,1,int(mode==2)])
            self.assertEqual([self.lib.ubh_value(i) for i in (10,11,12)],[1,1,0])
            self.assertEqual(self.binding.read_bytes(),b'' if mode==2 else b'uninstall.sh\n')

    def test_settings_sync_uncertainty_stops_binding_commit(self):
        seen=[]
        self.events(lambda stage:seen.append(stage-1000) if 1000<=stage<2000 and not self.record.exists() and not seen else None)
        self.assertEqual(self.attempt(),200);self.assertTrue(seen)
        self.fresh();self.lib.uninst_config(0,0,1,0,0,seen[0])
        self.assertEqual(self.attempt(),503);self.assertEqual(self.receipt()[1:4],[1,0,0])
        self.assertEqual([self.lib.ubh_value(i) for i in (10,11,12)],[1,1,1])
        self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n');self.assertTrue(self.state()[3])

    def test_session_revocation_at_each_review_stops_next_syscall(self):
        for at in range(1,7):
            self.fresh();self.lib.ubh_revoke(at)
            self.assertEqual(self.attempt(),503);self.assertEqual(self.value(13),at)
            self.assertEqual(self.receipt()[2:4],[0,0]);self.assertTrue(self.record.exists())
            self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')
            self.assertNotEqual(self.value(4),0)

    def test_close_reset_cancel_deadline_at_each_review_retains_partial_progress(self):
        for action in (1,2,4,5,6,9,10):
            for at in range(1,7):
                self.fresh();self.lib.uc_config(2000+at,action,0)
                self.assertEqual(self.attempt(),503);self.assertEqual(self.value(13),at)
                self.assertTrue(self.record.exists());self.assertEqual(self.receipt()[2:4],[0,0])
                self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_cancel_after_binding_rename_keeps_commit_and_sync_but_blocks_meta(self):
        self.lib.uc_config(4001,10,0)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.receipt(),[6,1,1,1,0,0,0])
        self.assertEqual(self.binding.read_bytes(),b'');self.assertEqual(self.state(),(False,False,False,True))
        self.assertEqual(self.value(1),0)

    def test_sink_close_reset_and_deadline_do_not_rewrite_completed_result(self):
        for action in (1,2,4,5,9,10):
            self.fresh();self.lib.uc_config(5000,action,0)
            self.assertEqual(self.attempt(),200);self.assertEqual(self.receipt(),[6,1,1,1,0,0,0])
            self.assertEqual(self.state(),(False,False,False,False));self.assertEqual(self.lib.ubh_value(7),1)

    def test_busy_wake_lock_refuses_before_delete_and_releases_settings_lock(self):
        with self.lock.open('rb') as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            client,_=self.attach();client.sendall(self.wire());self.lib.uc_receive(0)
            self.assertEqual(self.lib.uninst_status(),503)
        self.assert_released()
        self.assertEqual(self.state(),(True,True,True,True));self.assertEqual(self.receipt()[2:4],[0,0])

    def test_explicit_new_request_reads_partial_state_and_does_not_replay_old_commit(self):
        self.init(3);self.assertEqual(self.attempt(),503);self.assertEqual(self.receipt()[2:4],[1,0])
        self.init();self.assertEqual(self.attempt(),200);self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(self.receipt()[1:4],[1,1,1]);self.assertEqual(self.state(),(False,False,False,False))

    def test_full_record_boundary_and_invalid_peer_refuse_before_binding_write(self):
        for size in (8192,8193):
            self.fresh();self.record.write_bytes(b'{"opaque":"'+b'x'*(size-13)+b'"}')
            self.assertEqual(self.attempt(),200 if size==8192 else 503)
            self.assertEqual(self.receipt()[2:4],[1,1] if size==8192 else [0,0])
        self.fresh();self.peer();self.policy(policy={'recognition':{'fixed_enabled':False,'regex_enabled':False}})
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.receipt()[2:4],[0,0])

    def test_body_remains_borrowed_and_cannot_redirect_target(self):
        self.lib.http_mutate_body();self.assertEqual(self.attempt(),0)
        self.assertEqual(self.value(1),-1);self.assertEqual(self.receipt()[2:4],[0,0])
        self.assertEqual(self.state(),(True,True,True,True))

    def test_foreign_binding_temporary_is_preserved_through_http_failure(self):
        temporary=self.wake/'official_bind.tmp';temporary.write_bytes(b'foreign fixture')
        before=temporary.read_bytes(),temporary.stat().st_ino
        self.assertEqual(self.attempt(),503);self.assertEqual(self.receipt()[1:4],[1,1,0])
        self.assertEqual((temporary.read_bytes(),temporary.stat().st_ino),before)
        self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n');self.assertTrue(self.state()[3])

    def test_unsafe_binding_nodes_reject_before_delete_without_following_or_blocking(self):
        for kind in ('symlink','fifo','oversized'):
            self.fresh();self.binding.unlink()
            if kind=='symlink':self.binding.symlink_to(self.record)
            elif kind=='fifo':os.mkfifo(self.binding)
            else:self.binding.write_bytes(b'x'*80)
            before=self.record.read_bytes()
            self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
            self.assertEqual(self.record.read_bytes(),before);self.assertEqual(self.receipt()[2:4],[0,0])
            self.binding.unlink()

    def test_revoke_original_login_inside_external_callback_does_not_adopt_other_valid_login(self):
        self.events(lambda stage:self.sessions.write_text('offline-session-b\n') if stage==1 else None)
        self.assertEqual(self.attempt(),503);self.assertEqual(self.state(),(True,True,True,True))
        self.assertEqual(self.receipt()[2:4],[0,0]);self.assertEqual(self.value(13),0)
        self.assertNotEqual(self.value(4),0);self.assertEqual(self.binding.read_bytes(),b'uninstall.sh\n')

    def test_fragmented_request_and_response_half_close(self):
        client,_=self.attach();wire=self.wire()
        client.sendall(wire[:-1]);self.lib.uc_receive(0);self.assertEqual(self.value(0),0)
        client.sendall(wire[-1:]);client.shutdown(socket.SHUT_WR);self.lib.uc_receive(0)
        self.assertEqual(self.lib.uninst_status(),200);self.assertEqual(self.receipt(),[6,1,1,1,0,0,0]);self.assert_released()

    def test_invalid_adapter_arguments_preserve_existing_slot_and_output_sentinels(self):
        self.assertEqual(self.lib.ubh_invalid(),0)

    def test_new_opt_in_is_required(self):
        flags=[f for f in self.flags if f!='-DLX06_RECOGNITION_UNINSTALL_BINDING_HTTP_FIXTURE']
        result=subprocess.run([*flags,*self.sources,'-shared','-fPIC','-o',str(self.work/'must-not-build-http.so')],
            capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('recognition uninstall binding HTTP is fixture-only',result.stderr)

    def test_native_ordinary_and_sanitized_http_joint_lifecycle(self):
        for runner in self.http_runners:
            # Each runner has a distinct private fixture directory under BKDIR.
            for name in ('http-wake','http-locks'):
                path=self.backup/name
                if path.exists():
                    for child in path.iterdir():child.unlink()
                    path.rmdir()
            result=subprocess.run([str(runner)],capture_output=True,text=True,timeout=120,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertEqual(result.stderr,'')
            self.assertIn('20 binding HTTP cycles; 180 commit/failure/retirement cases',result.stdout)
            self.http_outputs.append(dict(name=runner.name,stdout=result.stdout.strip(),stderr_empty=True))
            print(runner.name+': '+result.stdout.strip(),flush=True)


if __name__=='__main__':unittest.main()
