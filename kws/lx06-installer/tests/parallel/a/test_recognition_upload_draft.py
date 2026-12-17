"""Saved recognition + exact normalized upload through the original HTTP owner."""
import ctypes as C
import importlib.util
import json
import os
import subprocess
import unittest

import test_web_review_bundle_draft as prior
import test_web_writer_draft as writers


class RecognitionUpload(unittest.TestCase):
    HEADER_STAGE = True
    run_patch = prior.ReviewBundle.__dict__['run_patch']
    for _name in ('multipart', 'wire', 'receive_all', 'values', 'attempt', 'attach', 'decode',
                  'peer', 'record_for', 'hook', 'bind', 'send', 'done', 'unchanged'):
        locals()[_name] = getattr(prior.ReviewBundle, _name)

    @classmethod
    def setUpClass(cls):
        prior.ReviewBundle.setUpClass.__func__(cls)
        for patch in ('rev12-expression.patch', 'rev12-runtime.patch'):
            cls.run_patch(writers.DRAFT / patch)
        # The same original parser loop was already extended to full uploads.
        # Adapt only this context, retaining the rev12 algorithm verbatim.
        raw = (writers.DRAFT/'rev12-declaration.patch').read_bytes().replace(b'\r\n', b'\n')
        old = b' int cfg_parse(const char *header,size_t length,struct cfg *out) {\n'
        if raw.count(old) != 1: raise AssertionError('rev12 declaration context drift')
        raw = raw.replace(old, b' static int cfg_parse_common(const char *header,size_t length,int script,\n')
        # Keep the 7-line hunk extent; the second signature line is the context.
        raw = raw.replace(b' static int cfg_parse_common(const char *header,size_t length,int script,\n'
            b'     if(!header||!out) return CFG_INVALID;\n',
            b' static int cfg_parse_common(const char *header,size_t length,int script,\n'
            b'                             struct cfg *out,size_t *extent) {\n')
        adapted=cls.work/'upload-rev12-declaration.patch';adapted.write_bytes(raw);cls.run_patch(adapted)
        spec = importlib.util.spec_from_file_location('upload_schema',
            writers.DRAFT / 'extract-recognition-upload-schema.py')
        cls.extractor = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.extractor)
        cls.schema_source = writers.helper_tests.ROOT/'kws/lx06-installer/hooks/webd/app-extension.h'
        cls.schema_pins = cls.extractor.extract(cls.schema_source,
            cls.work/'recognition-upload-schema.generated.h')
        native = (writers.DRAFT/'test-web-review-bundle.c').read_text().replace(
            'void wb_config(', 'void ru_original_config(').replace(
            'void uh_set_review(', 'void ru_original_set_review(')
        (cls.work/'recognition-upload-bundle.generated.h').write_text(
            'void wb_config(const struct web_review_bundle_owner *);\n'
            'void uh_set_review(web_writer_review,void *);\n'+native)
        text = cls.wrapper.read_text().replace('#include "test-web-review-bundle.c"',
            '#include "recognition-upload-bundle.generated.h"\n'
            '#include "recognition-policy.inc"\n#include "recognition-record.inc"\n'
            '#include "recognition-owner.inc"\n#include "recognition-owner-hooks.inc"\n'
            '#define calloc ro_calloc\n#define free ro_free\n#include "recognition-upload.inc"\n'
            '#undef calloc\n#undef free\n'
            '#include "test-recognition-upload.c"')
        cls.wrapper.write_text(text)
        cls.command += ['-DLX06_REV12_EXPRESSION_FIXTURE', '-DLX06_REV12_RUNTIME_FIXTURE',
            '-DLX06_REV12_DECLARATION_FIXTURE', '-DLX06_REV12_RECOGNITION_FIXTURE',
            '-DLX06_RECOGNITION_RECORD_FIXTURE', '-DLX06_RECOGNITION_OWNER_FIXTURE',
            '-DLX06_RECOGNITION_UPLOAD_FIXTURE']
        cls.rec_runners=[]
        for name,flags in (('recognition-upload.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('recognition-upload-runner',['-DWEB_REVIEW_BUNDLE_RUNNER']),
            ('recognition-upload-sanitized',['-DWEB_REVIEW_BUNDLE_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if not name.endswith('.so'):cls.rec_runners.append(cls.work/name)
        old = cls.lib
        cls.lib = C.CDLL(str(cls.work/'recognition-upload.so'))
        for name in ('uh_first_init', 'uh_init', 'uh_attach', 'uh_receive', 'uh_value', 'uh_config',
                     'uh_send_config', 'uh_preflight_config', 'uh_set_review', 'ud_budget', 'ud_busy',
                     'ud_boundary', 'web_catalog_begin', 'web_catalog_visit', 'wb_config', 'uh_set_event'):
            getattr(cls.lib,name).argtypes = getattr(old,name).argtypes
            getattr(cls.lib,name).restype = getattr(old,name).restype
        cls.lib.ru_config.argtypes = [C.c_int, C.c_int]
        cls.lib.ro_fault.argtypes = [C.c_int]
        cls.lib.uh_first_init();cls.addClassCleanup(cls.lib.uh_init)

    def setUp(self):
        prior.ReviewBundle.setUp(self)
        self.lib.ru_config(1, 0)
        self.lib.ro_fault(0)

    def policy(self, name=None, policy=None, **extra):
        path = self.store / ((name or self.name) + '.json')
        extra['fixture_rec'] = json.dumps(policy if policy is not None else {},ensure_ascii=False)
        path.write_text(json.dumps(extra,ensure_ascii=False));path.chmod(0o600)
        return path

    @staticmethod
    def model_policy():
        return dict(model_understanding=dict(enabled=True),
            channels=dict(local=dict(mode='model',connection_id='example')))

    def test_reupload_preserves_whole_records_and_uses_existing_complete_object(self):
        self.peer('peer.sh')
        record=self.policy(policy=dict(channels=dict(local=dict(mode='off'))),opaque='synthetic_private')
        peer=self.policy('peer.sh',dict(channels=dict(local=dict(mode='off'))))
        before=[(p.read_bytes(),p.stat().st_ino) for p in (record,peer)]
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.assertEqual([(p.read_bytes(),p.stat().st_ino) for p in (record,peer)],before)
        self.assertEqual(self.lib.uh_header_parse_count(),2) # no second cfg parser
        self.assertEqual(self.target.read_bytes(),self.raw)

    def test_new_candidate_and_saved_policy_conflict_refuse_before_mutation(self):
        self.content=b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n'
        self.policy(policy=dict(recognition=dict(regex_enabled=False)))
        self.decode(self.send(),503);self.done();self.unchanged()

    def test_fixed_alternatives_still_legal_when_only_regex_disabled(self):
        self.policy(policy=dict(recognition=dict(regex_enabled=False)))
        self.decode(self.send(),200);self.done(accepted=1,managed=0)

    def test_explicit_user_empty_channels_preserved_without_reenabling_defaults(self):
        record=self.policy(policy=dict(channels=dict(local=dict(mode='off'),official=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':'','小爱通道唤醒词':''},ensure_ascii=False))
        before=record.read_bytes(),record.stat().st_ino
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.assertEqual((record.read_bytes(),record.stat().st_ino),before)

    def test_last_app_invalid_rejects_all_target_and_peer_views(self):
        for target in (False,True):
            self.setUp()
            raw=b'# padding\n'*1000+b'# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: pause => pause\n' \
                b'# LX06-LAST-CTL: play{query} => play value={query}\n' \
                b'# LX06-EXIT-FIRST: bye\n# LX06-EXIT-LAST: goodbye\nexit 2\n'
            if target:self.content=raw
            else:self.peer('peer.sh',raw)
            self.policy(None if target else 'peer.sh',dict(recognition=dict(regex_enabled=False)))
            self.decode(self.send(),503);self.done();self.unchanged()
            self.assertEqual(self.finished,0)

    def test_zero_app_target_and_peer_check_entry_without_invented_app(self):
        self.content=b'# LX06-LOCAL-CHANNEL: local phrase\nexit 2\n'
        self.peer('peer.sh',b'# LX06-LOCAL-CHANNEL: peer phrase\nexit 2\n')
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.assertEqual([p.app for p in self.projections],['',''])
        self.assertEqual((self.summary.apps,self.cat_summary.apps,self.cat_summary.channels),(0,0,1))

    def test_zero_app_entry_policy_is_not_skipped(self):
        self.content=b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n'
        self.policy(policy=dict(recognition=dict(regex_enabled=False)))
        self.decode(self.send(),503);self.done();self.unchanged()

    def test_model_ready_and_prompt_resolution_still_require_existing_owner(self):
        for available,prompt,status in ((1,0,200),(0,0,503),(1,1,503)):
            self.setUp();self.policy(policy=self.model_policy());self.lib.ru_config(available,prompt)
            self.decode(self.send(),status)
            self.done(accepted=int(status==200),managed=0 if status==200 else -1)
            if status!=200:self.unchanged()
            self.assertGreater(self.lib.ru_stat(),0)

    def test_consumer_changes_model_or_prompt_refuse_and_restore_singleton(self):
        for available,prompt in ((0,0),(1,2)):
            self.setUp();self.policy(policy=self.model_policy())
            def change(*args):
                self.lib.ru_config(available,prompt)
                # Resolved prompt contents belong to the mandatory original
                # dependency lease, not to the public recognition projection.
                if prompt:self.valid=False
                return 0
            self.actions['consume']=change
            self.decode(self.send(),503);self.done();self.unchanged()
            self.assertEqual(self.lib.ru_guard(),0)
            self.assertEqual(self.lib.ru_schema_field(),-1)

    def test_lease_revoked_after_actual_fsync_refuses_first_rename(self):
        self.policy(policy=self.model_policy())
        def finish(*args):
            expected=100+self.values(8)[0]+1
            def event(code):
                if code==expected:self.valid=False
            self.event=prior.EVENT(event);self.lib.uh_set_event(self.event);return 0
        self.actions['finish']=finish
        try:
            self.decode(self.send(),503);self.done(accepted=1);self.unchanged_after_audit()
        finally:self.lib.uh_set_event(prior.EVENT())

    def unchanged_after_audit(self):
        self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)
        self.assertEqual(self.lib.ru_guard(),0)

    def test_record_disappearance_or_missing_to_empty_during_review_refuses(self):
        for present in (False,True):
            self.setUp()
            record=self.store/(self.name+'.json')
            if present:self.policy()
            def mutate(*args):
                if present:record.unlink()
                else:record.write_text('{}');record.chmod(0o600)
                return 0
            self.actions['consume']=mutate
            self.decode(self.send(),503);self.done();self.unchanged()

    def test_complete_encoded_record_8192_preserved_and_8193_refused(self):
        for size in (8192,8193):
            self.setUp()
            record=self.store/(self.name+'.json')
            value=dict(fixture_rec=json.dumps(dict(channels=dict(local=dict(mode='off')))),opaque='')
            raw=json.dumps(value,separators=(',',':')).encode()
            value['opaque']='x'*(size-len(raw))
            raw=json.dumps(value,separators=(',',':')).encode();self.assertEqual(len(raw),size)
            record.write_bytes(raw);record.chmod(0o600);before=record.read_bytes(),record.stat().st_ino
            self.decode(self.send(),200 if size==8192 else 503)
            self.done(accepted=int(size==8192),managed=0 if size==8192 else -1)
            self.assertEqual((record.read_bytes(),record.stat().st_ino),before)
            if size==8193:self.unchanged()

    def test_original_lease_finish_and_release_semantics_survive(self):
        self.actions['release']=lambda *args:-1
        self.decode(self.send(),200);self.done(accepted=1,managed=0,cleanup=1)
        self.assertEqual(self.target.read_bytes(),self.raw)
        self.setUp();self.actions['finish']=lambda *args:-1
        self.decode(self.send(),503);self.done();self.unchanged()

    def test_repeated_requests_keep_fds_and_runtime_state_clear(self):
        before=len(os.listdir('/proc/self/fd'))
        for i in range(12):
            self.setUp();self.content=b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n'
            self.policy(policy=dict(recognition=dict(regex_enabled=not(i%2))))
            self.decode(self.send(),503 if i%2 else 200)
            self.done(accepted=int(not(i%2)),managed=-1 if i%2 else 0)
            self.assertEqual(self.lib.ru_guard(),0)
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)

    def test_each_new_allocation_failure_preserves_target_and_clears_work(self):
        self.peer('peer.sh');self.decode(self.send(),200)
        count=self.lib.ro_memory(0)
        self.assertGreaterEqual(count,3)
        for at in range(1,count+1):
            self.setUp();self.peer('peer.sh');self.lib.ro_fault(at)
            self.decode(self.send(),503);self.unchanged()
            self.assertEqual((self.lib.ro_memory(1),self.lib.ro_memory(2)),(0,0))
            self.assertEqual((self.lib.wb_active(),self.lib.wc_active(),self.lib.ru_guard()),(0,0,0))

    def test_original_schema_collision_and_corrupt_schema_refuse_before_save(self):
        for peer,broken in ((False,False),(True,False),(False,True),(True,True)):
            self.setUp()
            schema=dict(version=1,title='Synthetic',fields=[dict(name='fixture_rec',label='Collision',type='text')],
                actions=[dict(id='save',label='Save',fields=['fixture_rec'])])
            block=b'# LX06-EXTENSION-BEGIN\n# '+(b'{' if broken else json.dumps(schema).encode())+b'\n# LX06-EXTENSION-END\n'
            if peer:self.peer('peer.sh',block+self.raw)
            else:self.content=block+self.raw
            self.decode(self.send(),503);self.done();self.unchanged()
            self.assertEqual(self.lib.ru_guard(),0)

    def test_shadow_schema_is_not_parsed_instead_of_selected_persistent(self):
        self.peer('peer.sh')
        self.peer('peer.sh',b'# LX06-EXTENSION-BEGIN\n# {\n# LX06-EXTENSION-END\nexit 2\n',temporary=True)
        self.decode(self.send(),200);self.done(accepted=1,managed=0)

    def test_exact_normalized_candidate_and_late_header_not_disk_prefix(self):
        self.content=(b'# padding\n'*1000+b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n').replace(b'\n',b'\r\n')
        self.policy(policy=dict(recognition=dict(regex_enabled=False)))
        self.decode(self.send(),503);self.done();self.unchanged()
        self.setUp();self.content=self.raw.replace(b'\n',b'\r\n')
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.assertEqual(self.target.read_bytes(),self.raw)
        self.assertEqual(self.lib.uh_header_parse_count(),1)

    def test_nested_recognition_review_cannot_replace_active_bundle(self):
        self.actions['consume']=lambda *args:self.assertEqual(self.lib.ru_reenter(),-1) or 0
        self.decode(self.send(),200);self.done(accepted=1,managed=0)

    def test_target_counted_before_capturing_peers_at_two_mib_boundary(self):
        # Large executable bodies are opaque, not expanded declarations.
        one=1024*1024
        self.peer('peer.sh',b'exit 2\n'+b'x'*(one-7))
        self.peer('extra.sh',b'exit 2\n'+b'x'*(one-len(self.raw)-7))
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.setUp()
        self.peer('peer.sh',b'exit 2\n'+b'x'*(one-7))
        self.peer('extra.sh',b'exit 2\n'+b'x'*(one-len(self.raw)-6))
        self.decode(self.send(),503);self.done();self.unchanged()

    def test_schema_extractor_refuses_drift_and_nonprivate_destination(self):
        changed=self.work/'changed-schema.h';changed.write_bytes(self.schema_source.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.extractor.extract(changed,self.work/'drift.generated.h')
        with self.assertRaises(ValueError):self.extractor.extract(self.schema_source,self.schema_source)

    def test_new_consumer_requires_fixture_guard(self):
        p=subprocess.run(['cc','-x','c','-c','-o','/dev/null','-'],cwd=self.work,
            input=b'#include "recognition-upload.inc"\n',capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn(b'recognition upload is fixture-only',p.stderr)

    def test_normal_and_sanitized_original_http_recognition_runner(self):
        source=self.work/'recognition-upload-header.txt';source.write_bytes(self.header)
        for runner in self.rec_runners:
            p=subprocess.run([str(runner),str(source)],capture_output=True,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertIn(b'review bundle rounds=10 cases=100',p.stdout)
            self.assertIn(b'fd_stable=1',p.stdout)


if __name__=='__main__':unittest.main()
