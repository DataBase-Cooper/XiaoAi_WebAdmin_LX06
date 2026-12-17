"""Full upload HTTP bytes consume original owner + native declaration review."""
import ctypes as C
import importlib.util
import json
import os
import subprocess
import unittest

import test_web_declaration_review_draft as declaration
import test_web_upload_http_draft as http
import test_web_writer_draft as writers
import test_declaration_reader_draft as reader


class Owner(C.Structure):
    _fields_ = [('original', writers.REVIEW), ('session', declaration.SESSION),
                ('review', declaration.AUDIT), ('context', C.c_void_p),
                ('summary', C.POINTER(declaration.Summary))]


class UploadDeclaration(unittest.TestCase):
    run_patch = classmethod(reader.DeclarationReader.run_patch.__func__)
    @classmethod
    def setUpClass(cls):
        declaration.WebDeclarationReview.setUpClass.__func__(cls)
        cls.webd = writers.helper_tests.ROOT / 'kws/lx06-installer/hooks/webd/webd.c'
        cls.sessions = cls.work / 'sessions'
        cls.extracted = {}
        for name, output, args, kwargs in (
            ('extract-web-connections', 'web-connections.generated.h', (), {}),
            ('extract-web-response', 'web-response.generated.h', (), {}),
            ('extract-web-uninstall-http', 'web-http.generated.h', (cls.sessions,), {'upload': True}),
            ('extract-web-upload', 'web-upload.generated.h', (), {'shared_header': True})):
            spec = importlib.util.spec_from_file_location(name, writers.DRAFT / (name+'.py'))
            module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            cls.extracted[name] = module.extract(cls.webd, cls.work/output, *args, **kwargs)
        full_header = getattr(cls, 'HEADER_STAGE', False)
        if full_header:
            spec = importlib.util.spec_from_file_location('header_checks', writers.DRAFT/'extract-upload-header-checks.py')
            cls.header_extract = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.header_extract)
            cls.extracted['header_checks'] = cls.header_extract.extract(cls.webd,cls.work/'upload-header.generated.h')
        cls.wrapper = cls.work / 'upload-declaration-wrapper.c'
        cls.wrapper.write_text('#define main ctl_original_fixture_main\n#include "script-settings.c"\n'
            '#undef main\n#include "ctl-owner.inc"\n#include "ctl-writer.inc"\n'
            '#include "ctl-bootstrap.inc"\n#include "web-writers.generated.h"\n'
            '#include "ctl-web-writer.inc"\n#include "ctl-web-declaration-review.inc"\n'
            '#include "ctl-web-upload-declaration.inc"\n'
            '#include "ctl-request.h"\n#include "ctl-web-request.inc"\n'
            '#include "web-connections.generated.h"\n#include "ctl-web-connection.inc"\n'
            '#include "web-http.generated.h"\n#include "ctl-web-upload.inc"\n' +
            ('#include "test-web-upload-header.c"\n' if full_header else '#include "test-web-upload-declaration.c"\n'))
        cls.command = [*cls.flags, '-DLX06_WEB_UPLOAD_DECLARATION_FIXTURE',
            *(['-DLX06_UPLOAD_HEADER_FIXTURE'] if full_header else []),
            '-DLX06_WEB_SESSION_FIXTURE', str(cls.wrapper), *cls.sources[1:],
            str(writers.DRAFT/'ctl-request.c'), '-Wl,--wrap=fsync',
            *(['-Wl,--wrap=cfg_parse_script'] if full_header else [])]
        cls.runners = []
        for target, flags in (('complete-http.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
            ('complete-http-runner', ['-DUPLOAD_HEADER_RUNNER' if full_header else '-DUPLOAD_DECLARATION_RUNNER']),
            ('complete-http-sanitized', ['-DUPLOAD_HEADER_RUNNER' if full_header else '-DUPLOAD_DECLARATION_RUNNER', '-O1', '-g',
                '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            p = subprocess.run([*cls.command, *flags, '-o', str(cls.work/target)], capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if target.endswith('.so'): cls.lib = C.CDLL(str(cls.work/target))
            else: cls.runners.append(cls.work/target)
        for name, args in (
            ('uh_first_init', []), ('uh_init', []), ('uh_attach', [C.c_int, C.c_int]),
            ('uh_receive', []), ('uh_value', [C.c_int]), ('uh_config', [C.c_int]*4),
            ('uh_send_config', [C.c_int]*4), ('uh_preflight_config', [C.c_int]*4+[C.c_long]*2),
            ('uh_set_review', [writers.REVIEW, C.c_void_p]), ('ud_budget', [C.c_size_t]),
            ('ud_busy', []), ('ud_boundary', [C.c_int]), ('ud_reenter', [])):
            getattr(cls.lib, name).argtypes = args
        cls.lib.uh_value.restype = C.c_long
        cls.lib.decl_match.argtypes = [C.c_void_p, C.c_int, C.c_char_p, C.c_char_p, C.POINTER(reader.Result)]
        cls.lib.web_upload_review_declaration.argtypes = [C.c_void_p, C.c_int, C.c_char_p,
            C.c_void_p, C.c_size_t, C.c_void_p]
        cls.lib.cfg_value.argtypes, cls.lib.cfg_value.restype = [C.c_void_p, C.c_char_p], C.c_char_p
        cls.lib.uh_first_init();cls.addClassCleanup(cls.lib.uh_init)

    multipart = http.WebUploadHttp.multipart
    wire = http.WebUploadHttp.wire
    attach = http.WebUploadHttp.attach
    receive_all = http.WebUploadHttp.receive_all
    values = http.WebUploadHttp.values
    decode = http.WebUploadHttp.decode

    def setUp(self):
        http.WebUploadHttp.setUp(self)
        self.lib.ud_budget(262144)  # private host receive budget, no product change
        self.content = self.raw
        self.summary = declaration.Summary()
        C.memset(C.byref(self.summary), 0x5a, C.sizeof(self.summary))
        self.prior = bytes(self.summary)
        self.stages = []
        self.record = self.hcls.store / (self.name+'.json')

    def attempt(self, *, original=None, session=None, review=None, fragments=(), omit=None, **kwargs):
        def admission(scope, op, name, data, n, ctx):
            try:
                self.stages.append('original')
                self.assertEqual(C.string_at(data, n), self.content.replace(b'\r', b''))
                return original(scope, op, name, data, n) if original else 0
            except BaseException as e: self.errors.append(e);return -1
        def kind(app, out, ctx):
            try:
                self.stages.append('session');out[0] = 2
                return session(app, out) if session else 0
            except BaseException as e: self.errors.append(e);return -1
        def audit(name, defaults, effective, metadata, app, table, ctx):
            try:
                self.stages.append('declaration')
                return review(name, defaults, effective, table) if review else 0
            except BaseException as e: self.errors.append(e);return -1
        self.callbacks = writers.REVIEW(admission), declaration.SESSION(kind), declaration.AUDIT(audit)
        self.owner = Owner(*self.callbacks, None, C.pointer(self.summary))
        if omit == 'original': self.owner.original = writers.REVIEW()
        if omit == 'session': self.owner.session = declaration.SESSION()
        if omit == 'review': self.owner.review = declaration.AUDIT()
        if omit == 'summary': self.owner.summary = C.POINTER(declaration.Summary)()
        self.bound = writers.REVIEW(('web_upload_review_declaration', self.lib))
        self.lib.uh_set_review(self.bound, C.byref(self.owner))
        client, fd = self.attach()
        wire = self.wire(**kwargs)
        start = 0
        for end in fragments:
            client.sendall(wire[start:end]);self.lib.uh_receive();start = end
            self.assertEqual(self.values(0, 1, 6), (0, 0, 0))
        client.sendall(wire[start:])
        # The original nonblocking receiver takes at most one receive step;
        # a full declaration is larger than its first MAXHDR-sized read.
        for _ in range(32):
            self.lib.uh_receive()
            if self.values(0)[0] or self.values(14)[0]<0: break
        self.assertEqual(self.values(0), (1,))
        raw = self.receive_all(client)
        self.assertEqual(self.lib.ud_busy(), 0)
        return raw

    def test_complete_multipart_auth_writer_and_response_preserve_record(self):
        raw = json.dumps({'opaque': 'synthetic_private', 'lx06_ctl_v1': '{}'}).encode()
        self.record.write_bytes(raw);self.record.chmod(0o600);inode = self.record.stat().st_ino
        def audit(name, defaults, effective, table):
            for scope in range(4):
                result = reader.Result()
                self.assertEqual(self.lib.decl_match(table, scope, name, '点播晴天'.encode(), C.byref(result)), 0)
                self.assertEqual((result.kind, result.index), (2, 223))
            return 0
        result = self.decode(self.attempt(review=audit, fragments=(10, 180, 1000, 30000)), 200)
        self.assertEqual(result, {'fixture_saved': True, 'run_executed': False})
        self.assertEqual(self.stages, ['original', 'session', 'declaration'])
        self.assertEqual(list(self.summary.counts), [280,280,224,292])
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw,inode))
        self.assertEqual((self.persistent/self.name).read_bytes(), self.raw)

    def test_normalized_exact_candidate_and_body_are_consumed(self):
        self.content = self.raw.replace(b'\n', b'\r\n')+b'# LX06-PHONE-APPS: bad\n'
        self.decode(self.attempt(), 200)
        self.assertEqual((self.persistent/self.name).read_bytes(), self.content.replace(b'\r', b''))
        self.assertEqual(list(self.summary.counts), [280,280,224,292])

    def test_original_review_is_mandatory_and_precedes_any_declaration_callback(self):
        self.decode(self.attempt(original=lambda *args: -1), 503)
        self.assertEqual(self.stages, ['original'])
        self.assertEqual(bytes(self.summary), self.prior)
        self.assertFalse((self.persistent/self.name).exists())

    def test_bad_cookie_and_original_preflight_refuse_before_review(self):
        self.decode(self.attempt(cookie=b'webd=invalid'), 401)
        self.assertEqual(self.stages, [])
        self.lib.uh_init();self.lib.ud_budget(262144)
        self.lib.uh_preflight_config(0,0,1,0,65536,65536)
        self.decode(self.attempt(), 409)
        self.assertEqual(self.stages, [])
        self.assertEqual(bytes(self.summary), self.prior)

    def test_owner_and_declaration_session_revocation_refuse_without_commit(self):
        for stage in ('original', 'session', 'declaration'):
            self.setUp()
            def revoke(*args): self.sessions.write_text('revoked\n');return 0
            self.decode(self.attempt(**{dict(original='original',session='session',declaration='review')[stage]: revoke}), 503)
            self.assertEqual(bytes(self.summary), self.prior)
            self.assertFalse((self.persistent/self.name).exists())
            self.assertEqual(self.stages[-1], stage)

    def test_last_app_refusal_does_not_publish_summary_or_replace_old_script(self):
        old = self.persistent/self.name;old.write_bytes(b'old candidate')
        self.content = (self.header.replace(b'APPS: qishui',b'APPS: qishui,navigation')+
            '# LX06-EXIT-NAVIGATION: 退出导航\n'.encode()+b'exit 2\n')
        self.decode(self.attempt(session=lambda app,out: -1 if app==b'navigation' else 0), 503)
        self.assertEqual(self.stages, ['original','session','declaration','session'])
        self.assertEqual(bytes(self.summary), self.prior)
        self.assertEqual(old.read_bytes(), b'old candidate')

    def test_current_overrides_are_used_under_original_lock(self):
        raw = json.dumps({'lx06_ctl_v1': json.dumps({'LX06-LOCAL-CHANNEL': '', 'LX06-QISHUI-CTL': ''})}).encode()
        self.record.write_bytes(raw);self.record.chmod(0o600)
        self.decode(self.attempt(), 200)
        self.assertEqual(list(self.summary.counts), [280,0,224,0])
        self.assertEqual(self.record.read_bytes(), raw)

    def test_malformed_complete_declaration_rejects_before_save(self):
        self.content = self.raw.replace(b'BRIDGE-PROTO: 2.0', b'BRIDGE-PROTO: 9.0')
        self.decode(self.attempt(), 503)
        self.assertEqual(self.stages, ['original'])
        self.assertEqual(bytes(self.summary), self.prior)

    def test_review_success_and_original_fsync_failure_are_distinct(self):
        def fail_after_review(*args):
            self.lib.uh_config(0,0,self.values(8)[0]+1,0)
            return 0
        self.decode(self.attempt(review=fail_after_review), 503)
        self.assertEqual(list(self.summary.counts), [280,280,224,292])
        self.assertEqual(self.values(3,4,5), (0,0,-1))
        self.assertFalse((self.persistent/self.name).exists())

    def test_mismatched_scope_span_and_recursive_review_refuse(self):
        def original(scope,op,name,data,n):
            self.assertEqual(self.lib.ud_reenter(), -1)
            for wrong in ((None,op,name,data,n), (scope,2,name,data,n), (scope,op,name,data,n-1)):
                self.assertEqual(self.lib.web_upload_review_declaration(*wrong,C.byref(self.owner)), -1)
            return 0
        self.decode(self.attempt(original=original), 200)
        self.assertEqual(self.stages.count('original'), 1)

    def test_each_required_owner_boundary_is_mandatory(self):
        for missing in ('original','session','review','summary'):
            self.setUp()
            self.decode(self.attempt(omit=missing), 503)
            self.assertEqual(self.stages, [])
            self.assertEqual(bytes(self.summary), self.prior)
            self.assertFalse((self.persistent/self.name).exists())

    def test_callback_selection_is_snapshotted_before_original_owner(self):
        def original(*args):
            self.owner.session = declaration.SESSION()
            self.owner.review = declaration.AUDIT()
            self.owner.summary = C.POINTER(declaration.Summary)()
            return 0
        self.decode(self.attempt(original=original), 200)
        self.assertEqual(self.stages, ['original','session','declaration'])
        self.assertEqual(list(self.summary.counts), [280,280,224,292])

    def test_cancel_deadline_dependency_and_close_after_full_review_refuse(self):
        for action in (1,2,3,4,5):
            self.setUp()
            def interrupt(*args): self.lib.ud_boundary(action);return 0
            self.decode(self.attempt(review=interrupt), 503)
            self.assertEqual(self.stages, ['original','session','declaration'])
            self.assertEqual(bytes(self.summary), self.prior)
            self.assertFalse((self.persistent/self.name).exists())

    def test_native_ordinary_and_sanitized_full_http_matrix(self):
        for binary in self.runners:
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            p = subprocess.run([str(binary),str(self.script_path)], capture_output=True,env=env)
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertEqual(p.stderr,b'')
            self.assertEqual(p.stdout,b'upload declaration rounds=10 cases=60 full_matches=200 fd_stable=1\n')

    def test_new_fixture_gate_required(self):
        command = [p for p in self.command if p!='-DLX06_WEB_UPLOAD_DECLARATION_FIXTURE']
        # Compile only wrapper: absence of the fixture gate must be the reason.
        p = subprocess.run([*command[:command.index(str(self.wrapper))], '-c',str(self.wrapper),
            '-o',str(self.work/'refused.o')],capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn(b'fixture-only',p.stderr)


if __name__ == '__main__': unittest.main()
