"""Original upload plans must agree with the SAME complete parsed header."""
import ctypes as C
import json
import os
import subprocess
import unittest

import test_web_upload_header_draft as header
import test_web_upload_declaration_draft as complete
import test_web_writer_draft as writers


class Observation(C.Structure):
    _fields_ = [(key,C.c_uint) for key in ('raw','normalized','header','markers','profile','query_added')] + [('run',C.c_int)]


class UploadPlan(unittest.TestCase):
    HEADER_STAGE = True
    run_patch = classmethod(complete.UploadDeclaration.run_patch.__func__)
    multipart = header.UploadHeader.multipart
    wire = header.UploadHeader.wire
    attach = header.UploadHeader.attach
    receive_all = header.UploadHeader.receive_all
    values = header.UploadHeader.values
    decode = header.UploadHeader.decode
    attempt = header.UploadHeader.attempt

    @classmethod
    def setUpClass(cls):
        header.UploadHeader.setUpClass.__func__(cls)
        cls.wrapper.write_text(cls.wrapper.read_text().replace(
            '#include "test-web-upload-header.c"','#include "test-web-upload-plan.c"'))
        cls.command += ['-DLX06_UPLOAD_PLAN_FIXTURE']
        cls.runners=[]
        for name,extra in (('upload-plan.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('upload-plan-runner',['-DUPLOAD_PLAN_RUNNER']),
            ('upload-plan-sanitized',['-DUPLOAD_PLAN_RUNNER','-O1','-g','-fsanitize=address,undefined',
                                     '-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            result=subprocess.run([*cls.command,*extra,'-o',str(cls.work/name)],capture_output=True)
            if result.returncode: raise AssertionError(result.stderr.decode())
            if name.endswith('.so'): cls.lib=C.CDLL(str(cls.work/name))
            else: cls.runners.append(cls.work/name)
        # Restore FFI signatures on this independently loaded private module.
        for name,args in (('uh_first_init',[]),('uh_init',[]),('uh_attach',[C.c_int,C.c_int]),
            ('uh_receive',[]),('uh_value',[C.c_int]),('uh_config',[C.c_int]*4),
            ('uh_send_config',[C.c_int]*4),('uh_preflight_config',[C.c_int]*4+[C.c_long]*2),
            ('uh_set_review',[writers.REVIEW,C.c_void_p]),('ud_budget',[C.c_size_t]),('ud_busy',[]),
            ('ud_boundary',[C.c_int]),('up_reset',[]),('up_active',[]),('up_reenter',[]),
            ('up_wrong_candidate',[]),('up_mutate_candidate',[]),('up_omit_observation',[]),
            ('up_require_observation',[C.c_int]),('up_outside',[]),('up_mutate_next_sync',[]),
            ('up_legacy_review',[C.c_int])):
            getattr(cls.lib,name).argtypes=args
        cls.lib.uh_value.restype=C.c_long
        cls.lib.up_result.restype=C.POINTER(Observation)
        cls.lib.uh_first_init();cls.addClassCleanup(cls.lib.uh_init)

    def setUp(self):
        header.UploadHeader.setUp(self)
        self.lib.up_reset()
        self.observation_prior=bytes(self.lib.up_result().contents)

    def unchanged(self):
        self.assertEqual(bytes(self.summary),self.prior)
        self.assertEqual(bytes(self.lib.up_result().contents),self.observation_prior)
        self.assertEqual(self.lib.up_active(),0)

    def test_full_default_declaration_preserves_original_query_plan(self):
        self.decode(self.attempt(target=b'/api/apps?run=1&isroot=1&profile=resident'),200)
        result=self.lib.up_result().contents
        base=self.lib.uh_legacy_markers(self.raw,len(self.raw))
        self.assertEqual((result.raw,result.normalized,result.header),(base,)*3)
        self.assertEqual((result.markers,result.query_added,result.profile,result.run),(base|393216,393216,65536,1))
        self.assertEqual(list(self.summary.counts),[280,280,224,292])
        self.assertEqual(self.lib.uh_header_parse_count(),1)
        self.assertEqual(self.lib.up_active(),0)

    def test_all_complete_header_bits_after_8k_refuse_without_replacement(self):
        for marker in (b'RUN: root',b'INSTALL: root',b'LOCALWAKEUP: on',b'OFFICIALWAKEUP: on',
                       b'RESIDENT: on',b'SESSION-MANAGED: on',b'COPY-CODES: on',b'isroot=1'):
            with self.subTest(marker=marker):
                self.setUp();old=self.persistent/self.name;old.write_bytes(b'old script');inode=old.stat().st_ino
                line=b'# '+(marker if marker==b'isroot=1' else b'LX06-'+marker)+b'\n'
                self.content=b''.join(p for p in self.header.splitlines(keepends=True) if p!=line)+line+b'exit 2\n'
                self.decode(self.attempt(),503)
                self.assertEqual(self.stages,['original'])
                self.assertEqual((old.read_bytes(),old.stat().st_ino),(b'old script',inode));self.unchanged()

    def test_matching_early_markers_retain_original_flags_without_execution(self):
        prefix=(b'# LX06-RUN: root\n# LX06-INSTALL: root\n# LX06-LOCALWAKEUP: on\n'
                b'# LX06-OFFICIALWAKEUP: on\n# LX06-RESIDENT: on\n# LX06-SESSION-MANAGED: on\n# LX06-COPY-CODES: on\n')
        self.content=prefix+self.raw
        body=self.decode(self.attempt(),200)
        result=self.lib.up_result().contents
        expected=self.lib.uh_full_markers(prefix,len(prefix))
        self.assertEqual((result.raw,result.normalized,result.header,result.markers),(expected,)*4)
        self.assertEqual((result.profile,result.run,result.query_added),(0,0,0))
        self.assertFalse(body['run_executed'])

    def test_query_root_does_not_mask_late_header_or_normalization_disagreement(self):
        for content in (self.header+b'# LX06-RUN: root\nexit 2\n',b'# LX06-RU\rN: root\n'+self.raw):
            self.setUp();self.content=content
            self.decode(self.attempt(target=b'/api/apps?isroot=1'),503);self.unchanged()

    def test_executable_body_markers_and_bare_assignment_refuse_legacy_extra_bits(self):
        short=b'# LX06-PHONE-APPS: demo\n# LX06-EXIT-DEMO: bye\n'
        for body in (b'isroot=1\nexit 2\n',b'exit 2\n# LX06-RUN: root\n'):
            self.setUp();self.content=short+body
            self.decode(self.attempt(),503);self.assertEqual(self.stages,['original']);self.unchanged()

    def test_late_body_markers_outside_both_scans_do_not_become_declarations(self):
        self.content=self.raw+b'# LX06-RUN: root\n'
        self.decode(self.attempt(),200)
        result=self.lib.up_result().contents
        base=self.lib.uh_legacy_markers(self.raw,len(self.raw))
        self.assertEqual((result.raw,result.normalized,result.header),(base,)*3)

    def test_crlf_consistency_and_embedded_cr_marker_disagreement(self):
        self.content=(b'# LX06-RUN: root\n'+self.raw).replace(b'\n',b'\r\n')
        self.decode(self.attempt(),200)
        self.assertEqual((self.persistent/self.name).read_bytes(),self.content.replace(b'\r',b''))
        self.setUp();self.content=b'# LX06-RU\rN: root\n'+self.raw
        self.decode(self.attempt(),503);self.unchanged()

    def test_exact_8192_partial_line_false_positive_refuses(self):
        marker=b'# LX06-RUN: root'
        padding=b'#'+b'p'*(8192-len(marker)-2)+b'\n'
        self.content=padding+marker+b'X\n'+self.raw
        self.assertEqual(self.lib.uh_legacy_markers(self.content,len(self.content)),131072)
        self.assertEqual(self.lib.uh_full_markers(self.content,len(self.content))&131072,0)
        self.decode(self.attempt(),503);self.unchanged()

    def test_prior_admission_and_original_preflight_refuse_before_comparison(self):
        self.decode(self.attempt(original=lambda *args:-1),503);self.unchanged()
        self.setUp();self.lib.uh_preflight_config(0,1,0,0,65536,65536)
        self.decode(self.attempt(),400);self.assertEqual(self.stages,[]);self.unchanged()

    def test_all_original_owners_remain_required(self):
        for missing in ('original','session','review','summary','official','policy'):
            self.setUp();self.decode(self.attempt(omit=missing),503);self.unchanged()

    def test_reentrant_or_wrong_candidate_cannot_borrow_active_plan(self):
        def policy(*args):
            self.assertEqual(self.lib.up_reenter(),-1)
            self.assertEqual(self.lib.up_wrong_candidate(),-1)
            return 0
        self.decode(self.attempt(policy=policy),200)
        self.assertEqual(self.lib.up_reenter(),-2)
        self.assertEqual(self.lib.up_active(),0)

    def test_candidate_mutation_in_owner_refuses_without_publishing_audit(self):
        def policy(*args):self.lib.up_mutate_candidate();return 0
        self.decode(self.attempt(policy=policy),503);self.unchanged()

    def test_original_writer_cannot_bypass_comparison_with_legacy_review(self):
        self.lib.up_legacy_review(1)
        self.decode(self.attempt(),503)
        self.assertFalse((self.persistent/self.name).exists())
        self.assertEqual(bytes(self.lib.up_result().contents),self.observation_prior)
        self.assertEqual(self.lib.up_active(),0)

    def test_candidate_change_at_sync_refuses_before_original_rename(self):
        def policy(*args):self.lib.up_mutate_next_sync();return 0
        old=self.persistent/self.name;old.write_bytes(b'old script');inode=old.stat().st_ino
        self.decode(self.attempt(policy=policy),503)
        self.assertEqual((old.read_bytes(),old.stat().st_ino),(b'old script',inode))
        self.assertNotEqual(bytes(self.summary),self.prior)  # audit succeeded, save did not
        self.assertNotEqual(bytes(self.lib.up_result().contents),self.observation_prior)
        self.assertEqual(self.lib.up_active(),0)

    def test_owner_selections_are_snapshotted_and_output_dependency_required(self):
        def mutate(*args):self.lib.up_omit_observation();return 0
        self.decode(self.attempt(original=mutate),200)
        self.assertNotEqual(bytes(self.lib.up_result().contents),self.observation_prior)
        self.assertEqual(self.lib.up_outside(),-1)
        self.setUp();self.lib.up_require_observation(0)
        self.decode(self.attempt(),503);self.assertEqual(self.stages,[]);self.unchanged()

    def test_cancellation_session_revocation_and_actual_save_failure_are_separate(self):
        for stage in ('official','policy','review'):
            for action in range(1,6):
                self.setUp()
                def cancel(*args):self.lib.ud_boundary(action);return 0
                self.decode(self.attempt(**{stage:cancel}),503);self.unchanged()
        self.setUp()
        def revoke(*args):self.sessions.write_text('revoked\n');return 0
        self.decode(self.attempt(policy=revoke),503);self.unchanged()
        self.setUp()
        def fail(*args):self.lib.uh_config(0,0,self.values(8)[0]+1,0);return 0
        self.decode(self.attempt(review=fail),503)
        self.assertNotEqual(bytes(self.summary),self.prior)
        self.assertNotEqual(bytes(self.lib.up_result().contents),self.observation_prior)
        self.assertEqual(self.lib.up_active(),0)

    def test_current_user_record_bytes_and_inode_survive_success_or_plan_refusal(self):
        for suffix,status in ((b'',200),(b'# LX06-RUN: root\n',503)):
            self.setUp();raw=json.dumps({'opaque':'synthetic_private','lx06_ctl_v1':'{}'}).encode()
            self.record.write_bytes(raw);self.record.chmod(0o600);inode=self.record.stat().st_ino
            self.content=self.header+suffix+b'exit 2\n';self.decode(self.attempt(),status)
            self.assertEqual((self.record.read_bytes(),self.record.stat().st_ino),(raw,inode))

    def test_normal_and_sanitized_real_http_runner(self):
        source=self.work/'plan-header.txt';source.write_bytes(self.header)
        for runner in self.runners:
            env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            result=subprocess.run([str(runner),str(source)],capture_output=True,env=env)
            self.assertEqual(result.returncode,0,result.stderr.decode())
            self.assertIn(b'rounds=20 cases=200 full_matches=480 fd_stable=1',result.stdout)

    def test_new_plan_include_requires_explicit_fixture(self):
        result=subprocess.run(['cc','-x','c','-c','-o','/dev/null','-'],input=b'#include "ctl-web-upload-plan.inc"\n',
                              cwd=self.work,capture_output=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'upload plan comparison is fixture-only',result.stderr)


if __name__=='__main__':unittest.main()
