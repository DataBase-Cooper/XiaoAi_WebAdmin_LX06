"""Pinned original upload wire success/errors and actual C reports -> JS view."""
import ctypes as C
import errno
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import unittest

import test_upload_report_view_draft as previous
import test_web_upload_report_draft as native


class UploadResponse(unittest.TestCase):
    DIRECTORY_STAGE = MARKER_STAGE = ADMISSION_STAGE = BACKUP_STAGE = POSTRUN_STAGE = REPORT_STAGE = True
    BACKUP_NESTED = True
    setUp = previous.UploadReportView.setUp
    values = previous.UploadReportView.values
    multipart = previous.UploadReportView.multipart
    wire = previous.UploadReportView.wire
    attach = previous.UploadReportView.attach
    audit = previous.UploadReportView.audit
    attempt = previous.UploadReportView.attempt
    decode = previous.UploadReportView.decode
    receive_all = previous.UploadReportView.receive_all
    event = previous.UploadReportView.event
    pv = previous.UploadReportView.pv
    old_file = previous.UploadReportView.old_file
    step = previous.UploadReportView.step
    report = previous.UploadReportView.report
    sync_fault = previous.UploadReportView.sync_fault
    step_live_published = previous.UploadReportView.step_live_published

    @classmethod
    def setUpClass(cls):
        previous.UploadReportView.setUpClass.__func__(cls)
        draft = previous.native.http.writers.DRAFT
        spec = importlib.util.spec_from_file_location('upload_response_extract', draft / 'extract-web-upload-response.py')
        cls.extractor = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.extractor)
        cls.response_pins = cls.extractor.extract(cls.webd, cls.work / 'web-upload-response.generated.h')
        wrapper = cls.work / 'legacy-response-wrapper.c'
        wrapper.write_text((cls.work / 'upload-http-wrapper.c').read_text() +
            '\n#include "web-upload-response.generated.h"\n'
            'void legacy_success(int fd,long pid,unsigned flags) { upload_original_success(fd,"upload.sh",33,pid,16384,flags); }\n'
            'void legacy_error(int fd,int status) { errno=EIO;app_http_error(fd,status,"synthetic_private_error 请重试上传或重启清理"); }\n', encoding='utf-8')
        output = cls.work / 'legacy-response.so'
        command = [str(wrapper) if arg == str(cls.work / 'upload-http-wrapper.c') else arg for arg in cls.command]
        result = subprocess.run([*command, '-shared', '-fPIC', '-DWEB_UPLOAD_HTTP_NO_MAIN', '-o', str(output)],
                                capture_output=True, text=True)
        if result.returncode: raise AssertionError(result.stderr)
        cls.legacy_lib = C.CDLL(str(output))
        cls.legacy_lib.legacy_success.argtypes = [C.c_int, C.c_long, C.c_uint]
        cls.legacy_lib.legacy_error.argtypes = [C.c_int, C.c_int]

    def consume(self, samples):
        node = shutil.which('node') or shutil.which('node.exe'); self.assertIsNotNone(node)
        driver = Path(__file__).with_name('upload_response_native.cjs')
        if node.endswith('.exe'):
            driver = subprocess.check_output(['wslpath', '-w', str(driver)], text=True).strip()
        result = subprocess.run([node, str(driver)], input=json.dumps(samples, ensure_ascii=False),
                                encoding='utf-8', capture_output=True, timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)
        output = json.loads(result.stdout); self.assertEqual(len(output),len(samples))
        for view in output:
            self.assertEqual(view['current']['text'],'合成当前状态')
            self.assertNotIn('synthetic_private',json.dumps(view))
        return output

    def sample(self, wire, status, format='report'):
        self.decode(wire,status)  # original HTTP framing/content length checked before host passes body
        body = wire.split(b'\r\n\r\n',1)[1].decode()
        return dict(response=dict(status=status,body=body,format=format))

    def legacy_wire(self, *, pid=4321, flags=0, status=200):
        # Reuse original sender and exact legacy success block with a synthetic
        # executor observation. This is serialization evidence, not a second upload.
        sender, reader = socket.socketpair()
        with sender, reader:
            if status == 200: self.legacy_lib.legacy_success(sender.fileno(),pid,flags)
            else: self.legacy_lib.legacy_error(sender.fileno(),status)
            sender.shutdown(socket.SHUT_WR)
            reader.settimeout(1)
            chunks=[]
            while True:
                chunk=reader.recv(4096)
                if not chunk: return b''.join(chunks)
                chunks.append(chunk)

    def test_original_legacy_success_bytes_preserve_pid_but_do_not_fabricate_a_layered_report(self):
        samples=[]
        for pid in (0,4321):
            for flags in (0,1,2):
                samples.append(self.sample(self.legacy_wire(pid=pid,flags=flags),200,'legacy'))
        for v in self.consume(samples):
            self.assertEqual((v['phase'],v['observation'],v['http']['kind']),('unknown',None,'legacy'))
            self.assertIn('分层同步和清理',v['message'])

    def test_original_error_serializer_never_surfaces_retry_reboot_or_private_text(self):
        samples=[self.sample(self.legacy_wire(status=s),s,'legacy') for s in (400,409,500,503,507)]
        for v in self.consume(samples):
            self.assertEqual(v['phase'],'unknown'); self.assertIsNone(v['observation'])
            self.assertNotIn('重试',v['message']); self.assertNotIn('重启',v['message'])

    def test_real_original_auth_and_multipart_errors_stay_separate_from_save_reports(self):
        samples=[]
        for cookie, body, status in [(b'webd=wrong',None,401),(b'webd=offline-session-a',b'broken',400)]:
            self.setUp()
            samples.append(self.sample(self.attempt(cookie=cookie,body=body),status))
            self.assertEqual(self.step(-1,0),(0,)); self.assertEqual(self.pv(7,11),(0,0))
        views=self.consume(samples)
        self.assertEqual([v['http']['kind'] for v in views],['error','error'])
        self.assertTrue(all(v['observation'] is None for v in views))

    def test_real_original_busy_and_space_refusals_keep_unknown_file_and_run_outcomes(self):
        samples=[]
        for busy, free, status in [(1,65536,409),(0,0,507)]:
            self.setUp(); self.lib.uh_preflight_config(busy,0,0,0,free,65536)
            samples.append(self.sample(self.attempt(),status)); self.assertEqual(self.pv(7,11),(0,0))
        self.assertEqual([v['http']['rows'][0][1] for v in self.consume(samples)],['409','507'])

    def test_actual_report_save_and_partial_sync_outcomes_reach_the_same_response_adapter(self):
        samples=[]
        for phase in (None,native.TMP,native.PERSIST,native.META,native.REMOVE):
            self.setUp()
            if phase is not None: self.sync_fault(phase,True)
            samples.append(self.sample(self.attempt(fragments=[13,65],half_close=True),200 if phase is None else 503))
        views=self.consume(samples)
        self.assertEqual([v['phase'] for v in views],['reported']*5)
        self.assertTrue(views[0]['observation']['report']['fixture_saved'])
        for v in views[1:]:
            self.assertFalse(v['observation']['report']['fixture_saved'])
            self.assertTrue(v['observation']['report']['sync_uncertain'])
            self.assertTrue(v['observation']['report']['managed_changed'])

    def test_real_cleanup_warning_and_keeper_failure_are_independent_of_saved_success(self):
        samples=[]
        for kind in ('cleanup','keeper'):
            self.setUp()
            if kind == 'cleanup': self.lib.um_faults(0,1)
            else: self.lib.up_config(1,0,0,0,0)
            samples.append(self.sample(self.attempt(target=b'/api/apps?run=1'),200))
            if self.marker.exists(): self.marker.unlink()
        views=self.consume(samples)
        self.assertTrue(all(v['observation']['report']['fixture_saved'] for v in views))
        self.assertTrue(views[0]['observation']['report']['cleanup_needs_check'])
        self.assertEqual(views[1]['observation']['report']['run_state'],4)

    def test_real_committed_response_loss_and_truncation_cannot_be_promoted_by_readback(self):
        samples=[]
        for fault, at in ((errno.EPIPE,1),(errno.EPIPE,2),(errno.EAGAIN,1)):
            self.setUp(); self.lib.uh_send_config(fault,at,0,0)
            raw=self.attempt(target=b'/api/apps?run=1')
            self.assertEqual(self.step(native.PERSIST,4),(1,)); self.assertEqual(self.pv(7,11),(1,1))
            if not raw: samples.append(dict(lost=True))
            else:
                self.assertNotIn(b'\r\n\r\n{',raw)
                samples.append(dict(invalid=True,response=dict(status=200,body='',format='report')))
        for v in self.consume(samples):
            self.assertEqual(v['phase'],'unknown'); self.assertIsNone(v['http']); self.assertIsNone(v['observation'])

    def test_extraction_is_pinned_new_tmp_only_and_does_not_replace_an_existing_output(self):
        target=self.work/'response-repeat.generated.h'
        self.assertEqual(self.extractor.extract(self.webd,target),self.response_pins)
        with self.assertRaises(ValueError): self.extractor.extract(self.webd,target)
        with self.assertRaises(ValueError): self.extractor.extract(self.webd,self.webd)
        changed=self.work/'changed-webd.c'; changed.write_bytes(self.webd.read_bytes()+b'\n')
        with self.assertRaises(ValueError): self.extractor.extract(changed,self.work/'drift.generated.h')
        result=subprocess.run(['gcc','-x','c','-fsyntax-only','-'],
            input='#include "'+str(target)+'"\n',capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0); self.assertIn('fixture-only',result.stderr)

    def test_original_success_and_error_senders_under_sanitizers_with_stable_descriptors(self):
        wrapper=self.work/'legacy-response-runner.c'
        wrapper.write_text((self.work/'legacy-response-wrapper.c').read_text()+r'''
static int legacy_fds(void) {
    DIR *d=opendir("/proc/self/fd");if(!d) return -1;
    int n=0;while(readdir(d)) n++;closedir(d);return n;
}
int main(void) {
    int before=legacy_fds(),cases=0;const int statuses[]={400,409,500,503,507};
    for(int round=0;round<20;round++) for(int kind=0;kind<11;kind++) {
        int sv[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,sv)) return 1;
        int status=kind<6?200:statuses[kind-6];
        if(kind<6) legacy_success(sv[0],kind<3?0:4321,(unsigned)(kind%3));
        else legacy_error(sv[0],status);
        if(shutdown(sv[0],SHUT_WR)) return 2;
        char body[2048],head[64];size_t used=0;ssize_t n;
        while((n=read(sv[1],body+used,sizeof(body)-used-1))>0) used+=(size_t)n;
        if(n<0||used>=sizeof(body)-1) return 3;
        body[used]=0;snprintf(head,sizeof(head),"HTTP/1.1 %d ",status);
        if(strncmp(body,head,strlen(head))||!strstr(body,"\r\n\r\n")) return 4;
        if(!strstr(body,kind<6?"\"ok\":true":"\"ok\":false")) return 5;
        if(close(sv[0])||close(sv[1])||legacy_fds()!=before) return 6;
        cases++;
    }
    printf("legacy response cases=%d fd_stable=1\n",cases);return 0;
}
''',encoding='utf-8')
        command=[str(wrapper) if arg==str(self.work/'upload-http-wrapper.c') else arg for arg in self.command]
        for sanitized in (False,True):
            output=self.work/('legacy-wire-sanitized' if sanitized else 'legacy-wire-runner')
            extra=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'] if sanitized else []
            result=subprocess.run([*command,'-DWEB_UPLOAD_HTTP_NO_MAIN',*extra,'-o',str(output)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            result=subprocess.run([str(output)],capture_output=True,text=True,timeout=30,
                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=1:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'})
            self.assertEqual(result.returncode,0,result.stdout+result.stderr); self.assertFalse(result.stderr)
            self.assertIn('legacy response cases=220 fd_stable=1',result.stdout); print(result.stdout.strip())


if __name__ == '__main__':
    unittest.main()
