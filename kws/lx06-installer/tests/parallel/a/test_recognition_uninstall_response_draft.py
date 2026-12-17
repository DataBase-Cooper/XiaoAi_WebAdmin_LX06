"""Joint native uninstall -> original socket sender -> read-only JS consumer."""
import ctypes as C
import errno
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import unittest

import test_recognition_uninstall_binding_http_draft as prior
import test_web_uninstall_draft as uninstall

DRAFT = prior.DRAFT


class RecognitionUninstallResponse(unittest.TestCase):
    build = prior.RecognitionUninstallBindingHttp.__dict__['build']
    run_patch = prior.RecognitionUninstallBindingHttp.__dict__['run_patch']
    for _name in ('seed', 'state', 'attach', 'value', 'wire', 'peer', 'policy', 'receipt',
                  'events', 'assert_released'):
        locals()[_name] = getattr(prior.RecognitionUninstallBindingHttp, _name)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionUninstallBindingHttp.setUpClass.__func__(cls)
        spec = importlib.util.spec_from_file_location('ubs_extract', DRAFT/'extract-web-response.py')
        extract = importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
        cls.response_pins = extract.extract(cls.webd, cls.work/'web-response.generated.h')
        cls.substitutions = {}
        for src, dest, old, new in (
            ('test-web-uninstall-http.c', 'ubs-http.generated.c',
             'static void route(conn_t *c)', 'static void ubs_captured_route(conn_t *c)'),
            ('test-recognition-uninstall-binding-http.c', 'ubs-binding-http.generated.c',
             'return rec_conn_uninstall_binding_body_run_observed(', 'return ubs_body_run(')):
            text = (DRAFT/src).read_text()
            if text.count(old) != 1:raise AssertionError('review composition drift')
            text = text.replace(old,new)
            if src.startswith('test-recognition'):
                text = text.replace('#include "test-web-uninstall-http.c"', '#include "ubs-http.generated.c"')
            (cls.work/dest).write_text(text)
            cls.substitutions[src] = hashlib.sha256(text.encode()).hexdigest()
        text = cls.wrapper.read_text().replace('#include "test-recognition-uninstall-binding-http.c"',
                                               '#include "test-recognition-uninstall-response.c"')
        cls.wrapper = cls.work/'uninstall-response.c';cls.wrapper.write_text(text)
        cls.sources[1] = str(cls.wrapper)
        cls.flags += ['-DLX06_RECOGNITION_UNINSTALL_RESPONSE_FIXTURE']
        cls.build('uninstall-response.so', ['-shared','-fPIC','-Wl,-z,defs'])
        oldlib = cls.http_lib
        cls.http_lib = C.CDLL(str(cls.work/'uninstall-response.so'))
        for name, fn in oldlib.__dict__.items():
            if isinstance(fn,C._CFuncPtr):
                getattr(cls.http_lib,name).argtypes, getattr(cls.http_lib,name).restype = fn.argtypes, fn.restype
        cls.http_lib.ubs_init.argtypes = [C.c_char_p,C.c_char_p,C.c_int]
        cls.http_lib.ubs_config.argtypes = [C.c_int]*4
        cls.http_lib.ubs_value.argtypes = [C.c_int]
        cls.http_lib.uc_first_init()
        cls.response_runners=[];cls.response_outputs=[]
        for name,flags in (('uninstall-response-runner',[]),('uninstall-response-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            cls.build(name,['-DUNINSTALL_RESPONSE_RUNNER',*flags]);cls.response_runners.append(cls.work/name)
        if os.environ.get('LX06_UNINSTALL_RESPONSE_REPORT'):
            def report():
                names=('uninstall-response.c','ubs-http.generated.c','ubs-binding-http.generated.c',
                    'web-uninstall.generated.h','web-uninstall-http.generated.h','web-connections.generated.h',
                    'web-response.generated.h','ub-original.generated.h','ub-readers.generated.h',
                    'uninstall-response.so',*[p.name for p in cls.response_runners])
                Path(os.environ['LX06_UNINSTALL_RESPONSE_REPORT']).write_text(json.dumps(dict(
                    original_response_sha256=cls.response_pins,original_http_sha256=cls.http_pins,
                    original_connection_sha256=cls.connection_pins,original_uninstall_sha256=cls.uninstall_pins,
                    original_binding_sha256=cls.binding_pins,composition_sha256=cls.substitutions,
                    private_build_sha256={n:hashlib.sha256((cls.work/n).read_bytes()).hexdigest() for n in names},
                    executed_runners=cls.response_outputs),indent=2)+'\n')
            cls.addClassCleanup(report)

    setUp = prior.RecognitionUninstallBindingHttp.setUp

    def init(self, mode=0):self.lib.ubs_init(os.fsencode(self.wake),os.fsencode(self.locks),mode)

    def fresh(self, mode=0):
        self.seed();self.sessions.write_text('offline-session-a\noffline-session-b\n')
        self.binding.write_bytes(b'uninstall.sh\n');self.init(mode)

    def attempt(self, half_close=False, **kwargs):
        client,_ = self.attach();client.sendall(self.wire(**kwargs))
        if half_close:client.shutdown(socket.SHUT_WR)
        self.lib.uc_receive(0);self.assert_released()
        self.assertEqual(self.lib.ubs_value(4),0)
        client.settimeout(.1);raw=b''
        while True:
            try:part=client.recv(4096)
            except (TimeoutError,ConnectionResetError):break
            if not part:break
            raw+=part
        return raw

    def decode(self, raw, status):
        header,body=raw.split(b'\r\n\r\n',1)
        self.assertEqual(int(header.split(b' ')[1]),status)
        self.assertEqual(raw.count(b'HTTP/1.1 '),1)
        lengths=[int(line.split(b':',1)[1]) for line in header.split(b'\r\n') if line.lower().startswith(b'content-length:')]
        self.assertEqual(lengths,[len(body)])
        return json.loads(body)

    def consume(self, raw):
        node=shutil.which('node') or shutil.which('node.exe');self.assertIsNotNone(node)
        driver=Path(__file__).with_name('recognition_uninstall_native.cjs')
        if node.endswith('.exe'):driver=subprocess.check_output(['wslpath','-w',str(driver)],text=True).strip()
        result=subprocess.run([node,str(driver)],input=json.dumps(list(raw)),text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def test_success_actual_socket_and_js_keep_setting_binding_and_cleanup_separate(self):
        peer=self.peer();before=peer.read_bytes(),peer.stat().st_ino
        raw=self.attempt(half_close=True);body=self.decode(raw,200)
        self.assertTrue(body['complete']);self.assertTrue(body['settings_removed'])
        self.assertTrue(body['binding_renamed']);self.assertEqual(body['binding_sync_result'],0)
        self.assertTrue(body['sync_uncertain'])  # original recursive-tree evidence limit
        self.assertEqual((peer.read_bytes(),peer.stat().st_ino),before)
        view=self.consume(raw);self.assertEqual(view['phase'],'reported')
        self.assertTrue(view['observation']['report']['complete'])
        self.assertEqual(self.state(),(False,)*4);self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(self.lib.rec_test_calls(),0)

    def test_partial_binding_failures_reach_js_without_claiming_success(self):
        for mode in (1,2,3):
            self.fresh(mode);raw=self.attempt();body=self.decode(raw,503);view=self.consume(raw)
            self.assertFalse(body['complete']);self.assertTrue(body['handler_returned'])
            self.assertEqual(body['request_result'],0);self.assertTrue(body['settings_removed'])
            self.assertEqual(body['binding_renamed'],mode==2)
            self.assertFalse(view['observation']['report']['complete'])
            self.assertEqual(self.state(),(False,False,False,True))

    def test_non_target_empty_absent_binding_report_zero_writes(self):
        for content in (b'peer.sh\n',b'',None):
            self.fresh()
            if content is None:self.binding.unlink()
            else:self.binding.write_bytes(content)
            before=None if content is None else (self.binding.read_bytes(),self.binding.stat().st_ino)
            raw=self.attempt();body=self.decode(raw,200)
            self.assertFalse(body['binding_required']);self.assertFalse(body['binding_attempted'])
            self.assertFalse(body['binding_renamed']);self.assertEqual(body['binding_snapshots'],6)
            self.assertEqual(None if not self.binding.exists() else (self.binding.read_bytes(),self.binding.stat().st_ino),before)
            self.assertEqual(self.consume(raw)['phase'],'reported')

    def test_auth_json_and_route_refusal_never_publish_previous_receipt(self):
        self.attempt()
        for args,status in (({'cookie':None},401),({'cookie':b'webd=wrong'},401),
                            ({'body':b'{}'},400),({'target':b'/api/apps/uninstall/extra'},404)):
            self.fresh();raw=self.attempt(**args);body=self.decode(raw,status)
            self.assertEqual(body,{'fixture_result_unavailable':True})
            self.assertEqual(self.consume(raw)['phase'],'unknown')
            self.assertEqual(self.state(),(True,)*4)
            self.assertEqual(self.lib.ubs_value(5),0)

    def test_post_rename_cancel_withholds_receipt_preserves_partial_commit(self):
        self.lib.uc_config(4001,10,0);raw=self.attempt()
        self.assertEqual(self.decode(raw,503),{'fixture_result_unavailable':True})
        self.assertEqual(self.lib.ubs_value(6),1);self.assertEqual(self.receipt()[2:4],[1,1])
        self.assertEqual(self.state(),(False,False,False,True));self.assertEqual(self.binding.read_bytes(),b'')
        self.assertEqual(self.consume(raw)['phase'],'unknown')

    def test_sink_session_revoke_does_not_disclose_or_undo_complete_owner(self):
        self.events(lambda stage:self.sessions.write_text('offline-session-b\n') if stage==5000 else None)
        raw=self.attempt();self.assertEqual(self.decode(raw,503),{'fixture_result_unavailable':True})
        self.assertEqual(self.state(),(False,)*4);self.assertEqual(self.receipt()[2:4],[1,1])
        self.assertEqual(self.consume(raw)['phase'],'unknown')

    def test_sink_retirement_and_deadline_withhold_without_changing_result(self):
        for action in (1,2,4,5,6):
            self.fresh();self.lib.uc_config(5000,action,0);raw=self.attempt()
            self.assertEqual(self.decode(raw,503),{'fixture_result_unavailable':True})
            self.assertEqual(self.state(),(False,)*4);self.assertEqual(self.lib.ubs_value(6),1)

    def test_after_finish_slot_cancel_cannot_reclassify_result_and_peer_close_is_unknown(self):
        self.lib.uc_config(5000,10,0);raw=self.attempt()
        self.assertTrue(self.decode(raw,200)['complete'])
        self.assertEqual(self.lib.ubs_value(6),0)
        self.fresh();self.lib.uc_config(5000,9,0);raw=self.attempt()
        self.assertEqual(raw,b'');self.assertEqual(self.consume(raw)['phase'],'unknown')
        self.assertEqual(self.state(),(False,)*4)

    def test_settings_sync_failure_reports_deletion_and_does_not_start_unbind(self):
        stages=[]
        self.events(lambda stage:stages.append(stage-1000) if 1000<=stage<2000 and not self.record.exists() and not stages else None)
        self.attempt();self.assertTrue(stages)
        self.fresh();self.lib.uninst_config(0,0,1,0,0,stages[0])
        raw=self.attempt();body=self.decode(raw,503)
        self.assertTrue(body['settings_removed']);self.assertTrue(body['settings_sync_failed'])
        self.assertFalse(body['binding_attempted']);self.assertTrue(body['sync_uncertain'])
        self.assertEqual(self.consume(raw)['phase'],'reported')

    def test_original_pending_has_no_invented_final_binding_review(self):
        for ext,keeper in ((errno.EBUSY,0),(0,errno.EBUSY),(0,errno.EIO)):
            self.fresh();self.lib.uninst_config(ext,keeper,1,0,0,0)
            raw=self.attempt();body=self.decode(raw,503)
            self.assertFalse(body['complete']);self.assertEqual(body['binding_snapshots'],0)
            self.assertFalse(body['binding_attempted']);self.assertEqual(self.consume(raw)['phase'],'reported')

    def test_short_writes_eintr_and_retirement_use_only_one_original_response(self):
        for fault,retire in ((0,1),(0,2),(errno.EINTR,1)):
            self.fresh();self.lib.ubs_config(fault,1,7,retire)
            raw=self.attempt();self.assertTrue(self.decode(raw,200)['complete'])
            self.assertEqual(self.lib.ubs_value(2),1);self.assertGreater(self.lib.ubs_value(0),2)
            self.assertEqual(self.state(),(False,)*4)

    def test_send_errors_never_expose_internal_receipt_to_js_or_retry(self):
        for fault,at in ((errno.EPIPE,1),(errno.EAGAIN,2)):
            self.fresh();self.lib.ubs_config(fault,at,0,0);raw=self.attempt()
            self.assertNotIn(b'"operation"',raw)
            self.assertEqual(self.state(),(False,)*4);self.assertEqual(self.lib.ubs_value(2),0)
            self.assertEqual(self.lib.ubs_value(5),1)
            self.assertEqual(self.consume(raw)['phase'],'unknown')

    def test_no_private_script_name_cookie_paths_or_binding_text_in_projection(self):
        raw=self.attempt();self.decode(raw,200)
        for value in (b'uninstall.sh',b'offline-session',os.fsencode(self.wake),os.fsencode(self.store)):
            self.assertNotIn(value,raw)
        self.assertNotIn('fixture_rec',json.dumps(self.consume(raw)))

    def test_native_complete_socket_chain_sanitizer_fd_and_no_matcher(self):
        for runner in self.response_runners:
            self.seed()
            result=subprocess.run([str(runner)],text=True,capture_output=True,timeout=90,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('rounds=20 cases=200 fd_stable=1 no_matcher=1',result.stdout)
            self.assertEqual(result.stderr,'');self.response_outputs.append(dict(name=runner.name,stdout=result.stdout,stderr=result.stderr))

    def test_response_requires_fixture_macro(self):
        result=subprocess.run(['cc','-x','c','-fsyntax-only','-'],
            input='#include "'+str(DRAFT/'recognition-uninstall-response.inc')+'"\n',capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('fixture-only',result.stderr)


if __name__=='__main__':unittest.main()
