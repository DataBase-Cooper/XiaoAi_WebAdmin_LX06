"""Complete parsed header -> original marker/EXIT checks -> locked owner policy."""
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_web_upload_declaration_draft as complete
import test_web_declaration_review_draft as declaration
import test_web_upload_http_draft as http
import test_web_writer_draft as writers

OFFICIAL = C.CFUNCTYPE(C.c_int, C.c_void_p, C.POINTER(C.c_int), C.c_void_p)
POLICY = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_char_p, C.c_void_p, C.c_size_t,
                    C.c_size_t, C.c_uint, C.c_void_p)


class Owner(C.Structure):
    _fields_ = [('base', complete.Owner), ('official', OFFICIAL), ('policy', POLICY)]


class UploadHeader(unittest.TestCase):
    HEADER_STAGE = True
    run_patch = classmethod(complete.UploadDeclaration.run_patch.__func__)
    setUpClass = classmethod(complete.UploadDeclaration.setUpClass.__func__)
    multipart = http.WebUploadHttp.multipart
    wire = http.WebUploadHttp.wire
    attach = http.WebUploadHttp.attach
    receive_all = http.WebUploadHttp.receive_all
    values = http.WebUploadHttp.values
    decode = http.WebUploadHttp.decode

    def setUp(self):
        complete.UploadDeclaration.setUp(self)
        self.flags = []
        self.extents = []
        self.lib.uh_header_reset()
        self.lib.web_upload_review_header.argtypes = self.lib.web_upload_review_declaration.argtypes
        for name in ('uh_legacy_markers','uh_full_markers'):
            getattr(self.lib,name).argtypes = [C.c_void_p,C.c_size_t]
            getattr(self.lib,name).restype = C.c_uint
        self.lib.uh_full_exit.argtypes = [C.c_char_p,C.c_size_t,C.c_int]
        self.lib.uh_legacy_exit.argtypes = self.lib.uh_full_exit.argtypes

    def attempt(self, *, enabled=0, original=None, official=None, policy=None, review=None,
                session=None, omit=None, **kwargs):
        marker = C.c_int(73)
        self.ctx = C.cast(C.pointer(marker), C.c_void_p)
        def check_ctx(ctx): self.assertEqual(ctx,self.ctx.value)
        def admission(scope, op, name, data, n, ctx):
            try:
                check_ctx(ctx);self.stages.append('original')
                self.assertEqual(C.string_at(data,n),self.content.replace(b'\r',b''))
                return original(scope,op,name,data,n) if original else 0
            except BaseException as e: self.errors.append(e);return -1
        def state(scope, out, ctx):
            try:
                check_ctx(ctx);self.stages.append('official');out[0]=enabled
                return official(scope,out) if official else 0
            except BaseException as e: self.errors.append(e);return -1
        def header(scope,name,data,n,extent,flags,ctx):
            try:
                check_ctx(ctx);self.stages.append('policy');self.flags.append(flags);self.extents.append(extent)
                self.assertEqual(C.string_at(data,n),self.content.replace(b'\r',b''))
                return policy(scope,name,data,n,extent,flags) if policy else 0
            except BaseException as e: self.errors.append(e);return -1
        def kind(app,out,ctx):
            try:
                check_ctx(ctx);self.stages.append('session');out[0]=2
                return session(app,out) if session else 0
            except BaseException as e: self.errors.append(e);return -1
        def audit(name,defaults,effective,metadata,app,table,ctx):
            try:
                check_ctx(ctx);self.stages.append('declaration')
                return review(name,defaults,effective,table) if review else 0
            except BaseException as e: self.errors.append(e);return -1
        self.callbacks = writers.REVIEW(admission),declaration.SESSION(kind),declaration.AUDIT(audit),OFFICIAL(state),POLICY(header)
        self.owner = Owner(complete.Owner(*self.callbacks[:3],self.ctx,C.pointer(self.summary)),*self.callbacks[3:])
        if omit in ('original','session','review','summary'):
            field = dict(original='original',session='session',review='review',summary='summary')[omit]
            setattr(self.owner.base,field,type(getattr(self.owner.base,field))())
        elif omit in ('official','policy'): setattr(self.owner,omit,type(getattr(self.owner,omit))())
        self.bound = writers.REVIEW(('web_upload_review_header',self.lib))
        self.lib.uh_set_review(self.bound,C.byref(self.owner))
        client,_ = self.attach();client.sendall(self.wire(**kwargs))
        for _ in range(32):
            self.lib.uh_receive()
            if self.values(0)[0] or self.values(14)[0]<0: break
        self.assertEqual(self.values(0),(1,))
        result = self.receive_all(client)
        self.assertEqual(self.lib.ud_busy(),0)
        return result

    def tail(self,header=b''):
        self.content = self.header+header+b'exit 2\n'

    def test_full_original_marker_bits_are_forwarded_after_eight_kib(self):
        tail = (b'# LX06-RUN: root\n# LX06-INSTALL: root\n# LX06-RESIDENT: on\n'
                b'# LX06-COPY-CODES: on\n# LX06-SESSION-MANAGED: on\n')
        self.tail(tail)
        old = self.lib.uh_legacy_markers(self.content,len(self.content))
        full = self.lib.uh_full_markers(self.content,len(self.content))
        self.assertNotEqual(old,full)
        self.decode(self.attempt(),200)
        self.assertEqual(self.flags,[full])
        self.assertEqual(self.extents,[len(self.content)-7])
        self.assertEqual(self.stages,['original','official','policy','session','declaration'])
        self.assertEqual(self.lib.uh_header_parse_count(),1)
        self.assertEqual(list(self.summary.counts),[280,280,224,292])

    def test_official_off_and_exit_at_end_of_complete_header(self):
        exit_line = '# LX06-EXIT-QISHUI: 退出音乐\n'.encode()
        lines = self.header.splitlines(keepends=True)
        exits = [line for line in lines if line.startswith(b'# LX06-EXIT-QISHUI:')]
        self.assertTrue(exits)
        self.content = b''.join(line for line in lines if line not in exits)+exit_line+b'exit 2\n'
        self.assertGreater(self.content.index(exit_line),8192)
        self.assertEqual(self.lib.uh_legacy_exit(self.content,len(self.content),0),1)
        self.assertEqual(self.lib.uh_full_exit(self.content,len(self.content),0),0)
        self.decode(self.attempt(enabled=0),200)
        self.assertEqual(self.extents,[len(self.content)-7])

    def test_original_exit_refusal_blocks_policy_and_preserves_old_script(self):
        self.content = b''.join(line for line in self.header.splitlines(keepends=True)
                                if not line.startswith(b'# LX06-EXIT-QISHUI:'))+b'exit 2\n'
        old=self.persistent/self.name;old.write_bytes(b'old candidate')
        self.decode(self.attempt(),503)
        self.assertEqual(self.stages,['original','official'])
        self.assertEqual(bytes(self.summary),self.prior)
        self.assertEqual(old.read_bytes(),b'old candidate')

    def test_executable_body_fake_markers_and_exits_are_outside_extent(self):
        self.content=self.raw+b'# LX06-RUN: root\n# LX06-INSTALL: root\n'
        expected=self.lib.uh_full_markers(self.header,len(self.header))
        self.decode(self.attempt(),200)
        self.assertEqual(self.flags,[expected])
        self.assertEqual(self.extents,[len(self.header)])
        self.assertNotEqual(expected,self.lib.uh_full_markers(self.content,len(self.content)))

    def test_missing_header_owner_or_any_legacy_boundary_refuses(self):
        for missing in ('official','policy','original','session','review','summary'):
            self.setUp();self.decode(self.attempt(omit=missing),503)
            self.assertEqual(self.stages,[])
            self.assertEqual(bytes(self.summary),self.prior)

    def test_header_owner_refusal_or_invalid_official_state_is_atomic(self):
        for enabled in (-1,2,73):
            self.setUp();self.decode(self.attempt(enabled=enabled),503)
            self.assertEqual(self.stages,['original','official'])
            self.assertEqual(bytes(self.summary),self.prior)
        self.setUp();self.decode(self.attempt(policy=lambda *args:-1),503)
        self.assertEqual(self.stages,['original','official','policy'])
        self.assertEqual(bytes(self.summary),self.prior)

    def test_session_revocation_and_gate_checks_after_both_new_callbacks(self):
        for stage in ('official','policy'):
            for action in range(1,6):
                self.setUp()
                def interrupt(*args): self.lib.ud_boundary(action);return 0
                self.decode(self.attempt(**{stage:interrupt}),503)
                self.assertEqual(self.stages[-1],stage)
                self.assertEqual(bytes(self.summary),self.prior)
                self.assertFalse((self.persistent/self.name).exists())
        self.setUp()
        def revoke(*args): self.sessions.write_text('revoked\n');return 0
        self.decode(self.attempt(policy=revoke),503)
        self.assertEqual(bytes(self.summary),self.prior)

    def test_selections_are_fixed_before_original_owner_and_reentry_refuses(self):
        def original(scope,op,name,data,n):
            self.assertEqual(self.lib.web_upload_review_header(scope,op,name,data,n,C.byref(self.owner)),-1)
            self.owner.official=OFFICIAL();self.owner.policy=POLICY()
            self.owner.base.session=declaration.SESSION();self.owner.base.review=declaration.AUDIT()
            return 0
        self.decode(self.attempt(original=original),200)
        self.assertEqual(self.stages,['original','official','policy','session','declaration'])

    def test_original_owner_or_preflight_rejects_before_new_callbacks(self):
        self.decode(self.attempt(original=lambda *args:-1),503)
        self.assertEqual(self.stages,['original'])
        self.setUp();self.lib.uh_preflight_config(0,1,0,0,65536,65536)
        self.decode(self.attempt(),400)
        self.assertEqual(self.stages,[])

    def test_original_exit_semantics_preserved_on_bounded_inputs(self):
        examples = [b'# LX06-PHONE-APPS: demo\n',
                    b'# LX06-PHONE-APPS: demo\n# LX06-EXIT-DEMO: bye\n',
                    b'# LX06-PHONE-APPS: demo\n# LX06-DEMO-AUDIO: mic=open\n# LX06-HANGUP-DEMO: bye\n']
        for header,off in zip(examples,(1,0,0)):
            self.assertEqual(self.lib.uh_full_exit(header,len(header),0),off)
            self.assertEqual(self.lib.uh_full_exit(header,len(header),1),0)
            for enabled in (0,1):
                self.assertEqual(self.lib.uh_full_exit(header,len(header),enabled),
                                 self.lib.uh_legacy_exit(header,len(header),enabled))

    def test_bad_utf8_nul_or_incomplete_comment_rejects_before_new_callbacks(self):
        for suffix in (b'# bad\xff\n',b'# bad\0\n',b'# incomplete'):
            self.setUp();self.content=self.header+suffix
            self.decode(self.attempt(),503)
            self.assertEqual(self.stages,['original'])
            self.assertEqual(bytes(self.summary),self.prior)
            self.assertEqual(self.lib.uh_header_parse_count(),1)

    def test_effective_empty_exit_override_still_refuses_after_header_accepts(self):
        raw=json.dumps({'opaque':'synthetic_private','lx06_ctl_v1':json.dumps({'LX06-EXIT-QISHUI':''})}).encode()
        self.record.write_bytes(raw);self.record.chmod(0o600);inode=self.record.stat().st_ino
        self.decode(self.attempt(),503)
        self.assertEqual(self.stages,['original','official','policy'])
        self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))
        self.assertEqual(bytes(self.summary),self.prior)
        self.assertEqual(self.lib.uh_header_parse_count(),1)

    def test_phone_apps_and_exit_beyond_old_limit_are_actually_checked(self):
        lines=self.header.splitlines(keepends=True)
        apps=[line for line in lines if line.startswith(b'# LX06-PHONE-APPS:')]
        exits=[line for line in lines if line.startswith(b'# LX06-EXIT-QISHUI:')]
        rest=b''.join(line for line in lines if line not in apps+exits)
        self.content=rest+b''.join(apps+exits)+b'exit 2\n'
        self.decode(self.attempt(),200)
        self.assertEqual(self.lib.uh_header_parse_count(),1)
        self.setUp();self.content=rest+b''.join(apps)+b'exit 2\n'
        self.decode(self.attempt(),503)
        self.assertEqual(self.stages,['original','official'])
        self.assertEqual(bytes(self.summary),self.prior)

    def test_cr_normalization_and_exact_header_limit(self):
        padding=65536-len(self.header)
        self.content=(self.header+b'#'+b'p'*(padding-2)+b'\n'+b'exit 2\n').replace(b'\n',b'\r\n')
        self.decode(self.attempt(),200)
        self.assertEqual(self.extents,[65536])
        self.setUp();self.content=self.header+b'#'+b'p'*(65536-len(self.header)-1)+b'\nexit 2\n'
        self.decode(self.attempt(),503)
        self.assertEqual(self.stages,['original'])
        self.assertEqual(bytes(self.summary),self.prior)

    def test_successful_header_review_does_not_mask_later_save_failure(self):
        def fault(*args): self.lib.uh_config(0,0,self.values(8)[0]+1,0);return 0
        self.tail(b'# LX06-RUN: root\n');self.decode(self.attempt(review=fault),503)
        self.assertTrue(self.flags)
        self.assertEqual(list(self.summary.counts),[280,280,224,292])
        self.assertEqual(self.values(3,4,5),(0,0,-1))

    def test_extractor_rejects_source_drift_and_non_tmp_or_existing_output(self):
        bad=self.work/'drift';(bad/'webd').mkdir(parents=True);(bad/'xiaoai').mkdir()
        original=writers.helper_tests.ROOT/'kws/lx06-installer/hooks'
        (bad/'webd/webd.c').write_bytes((original/'webd/webd.c').read_bytes())
        (bad/'xiaoai/script-phrase-check.c').write_bytes((original/'xiaoai/script-phrase-check.c').read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'EXIT checker drift'):
            self.header_extract.extract(bad/'webd/webd.c',self.work/'refuse-header.h')
        with self.assertRaisesRegex(ValueError,'private TMP'):
            self.header_extract.extract(self.webd,Path('/var/tmp/refuse-header.h'))
        with self.assertRaisesRegex(ValueError,'private TMP'):
            self.header_extract.extract(self.webd,self.work/'upload-header.generated.h')

    def test_native_ordinary_and_sanitized_http_header_matrix(self):
        path=self.work/'root-header.sh';path.write_bytes(self.header+b'# LX06-RUN: root\nexit 2\n')
        for binary in self.runners:
            result=subprocess.run([str(binary),str(path)],capture_output=True,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(result.returncode,0,result.stderr.decode())
            self.assertEqual(result.stderr,b'')
            self.assertEqual(result.stdout,b'upload header rounds=10 cases=60 full_matches=120 fd_stable=1\n')

    def test_new_fixture_gate_is_required(self):
        command=[p for p in self.command if p!='-DLX06_UPLOAD_HEADER_FIXTURE']
        p=subprocess.run([*command[:command.index(str(self.wrapper))],'-c',str(self.wrapper),
            '-o',str(self.work/'refused-header.o')],capture_output=True)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'fixture-only',p.stderr)


if __name__=='__main__': unittest.main()
