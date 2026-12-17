"""One original HTTP upload: catalog + external lease + plan + full report."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest

import test_web_declaration_catalog_draft as catalog
import test_web_declaration_review_draft as declaration
import test_web_upload_header_draft as header
import test_web_upload_plan_draft as plan
import test_web_writer_draft as writers
import declaration_preflight_draft as analysis
from settings_draft import Invalid

ACQUIRE = C.CFUNCTYPE(C.c_void_p, C.c_void_p, C.c_void_p)
LEASE = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)
FINISH = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p, C.c_void_p)
EVENT = C.CFUNCTYPE(None, C.c_int)


class PlanOwner(C.Structure):
    _fields_ = [('header', header.Owner), ('observation', C.POINTER(plan.Observation))]


class Receipt(C.Structure):
    _fields_ = [('accepted', C.c_int), ('managed', C.c_int), ('release_failed', C.c_int)]


class Owner(C.Structure):
    _fields_ = [('plan', PlanOwner), ('session', catalog.CAT_SESSION),
                ('consume', declaration.AUDIT), ('acquire', ACQUIRE),
                ('current', LEASE), ('release', LEASE), ('finish', FINISH),
                ('context', C.c_void_p), ('catalog', C.POINTER(catalog.Summary)),
                ('receipt', C.POINTER(Receipt))]


class ReviewBundle(unittest.TestCase):
    HEADER_STAGE = True
    run_patch = classmethod(catalog.WebDeclarationCatalog.run_patch.__func__)
    multipart = header.UploadHeader.multipart
    wire = header.UploadHeader.wire
    receive_all = header.UploadHeader.receive_all
    values = header.UploadHeader.values
    attempt = header.UploadHeader.attempt
    attach = catalog.WebDeclarationCatalog.attach
    decode = catalog.WebDeclarationCatalog.decode
    peer = catalog.WebDeclarationCatalog.peer
    record_for = catalog.WebDeclarationCatalog.record_for

    @classmethod
    def setUpClass(cls):
        catalog.WebDeclarationCatalog.setUpClass.__func__(cls)
        text = cls.wrapper.read_text().replace('#include "test-web-upload-header.c"',
            '#define uh_set_review wb_original_set_review\n#include "test-web-upload-header.c"\n'
            '#undef uh_set_review\n#include "ctl-web-upload-plan.inc"\n'
            '#include "ctl-web-review-bundle.inc"')
        cls.wrapper.write_text(text+'\n#include "test-web-review-bundle.c"\n')
        cls.command += ['-DLX06_UPLOAD_PLAN_FIXTURE','-DLX06_WEB_REVIEW_BUNDLE_FIXTURE']
        cls.bundle_runners=[]
        for name,flags in (('review-bundle.so',['-shared','-fPIC','-Wl,-z,defs']),
            ('review-bundle-runner',['-DWEB_REVIEW_BUNDLE_RUNNER']),
            ('review-bundle-sanitized',['-DWEB_REVIEW_BUNDLE_RUNNER','-O1','-g',
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])):
            p=subprocess.run([*cls.command,*flags,'-o',str(cls.work/name)],capture_output=True)
            if p.returncode: raise AssertionError(p.stderr.decode())
            if not name.endswith('.so'):cls.bundle_runners.append(cls.work/name)
        # Keep the existing FFI bindings, but point to the new independent SO.
        old = cls.lib
        cls.lib = C.CDLL(str(cls.work/'review-bundle.so'))
        for name in ('uh_first_init','uh_init','uh_attach','uh_receive','uh_value','uh_config',
                     'uh_send_config','uh_preflight_config','uh_set_review','ud_budget','ud_busy',
                     'ud_boundary','web_catalog_begin','web_catalog_visit'):
            getattr(cls.lib,name).argtypes = getattr(old,name).argtypes
            getattr(cls.lib,name).restype = getattr(old,name).restype
        cls.lib.wb_config.argtypes=[C.POINTER(Owner)]
        cls.lib.uh_set_event.argtypes=[EVENT]
        cls.lib.uh_first_init();cls.addClassCleanup(cls.lib.uh_init)

    def setUp(self):
        catalog.WebDeclarationCatalog.setUp(self)
        self.acquired = self.released = self.checked = self.finished = 0
        self.valid = True
        self.local_wakes = ()
        self.snapshot = None
        self.lease_id = 97
        self.observation = plan.Observation()
        self.receipt = Receipt()
        for value in (self.observation,self.receipt):
            C.memset(C.byref(value),0x5a,C.sizeof(value))
        self.observation_prior = bytes(self.observation)
        self.actions = {}
        self.analysis_refused = []
        self.events = []
        self.target = self.persistent/self.name
        self.target.write_bytes(b'prior script')
        self.target.chmod(0o755)
        self.target_prior = self.target.read_bytes(),self.target.stat().st_ino

    def hook(self, name, *args):
        action = self.actions.get(name)
        return action(*args) if action else 0

    def bind(self, *, missing=None):
        def guarded(name, fallback, callback):
            def call(*args):
                try: return callback(*args)
                except Invalid as error:
                    self.analysis_refused.append(str(error));return fallback
                except BaseException as error:
                    self.errors.append(error);return fallback
            return call
        def acquire(scope,ctx):
            self.acquired += 1
            self.scope = scope
            # Verify the real helper lock is held, without reacquiring it.
            with (self.hcls.store/'.lock').open('rb') as lock:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.snapshot = tuple(self.local_wakes)
            return None if self.hook('acquire',scope) else self.lease_id
        def current(lease,ctx):
            self.assertEqual(lease,self.lease_id);self.checked += 1
            return self.hook('current',lease) or (0 if self.valid else -1)
        def release(lease,ctx):
            self.assertEqual(lease,self.lease_id);self.released += 1
            self.assertEqual(self.lib.wc_active(),0)
            return self.hook('release',lease)
        def session(script,app,out,ctx):
            self.peer_names.append((script.decode(),app.decode()));out[0] = 2
            return self.hook('peer_session',script,app)
        def consume(name,defaults,effective,metadata,app,table,ctx):
            self.projections.append(self.analysis_owner.capture(table,effective,name.decode()))
            return self.hook('consume',name)
        def finish(scope,lease,ctx):
            self.assertEqual((scope,lease),(self.scope,self.lease_id))
            self.finished += 1
            report = analysis.preflight(self.projections,self.snapshot,self.analysis_owner,pair_budget=1)
            self.reports.append(report)
            return self.hook('finish',report) or (0 if report['saveable'] else -1)
        self.bundle_callbacks = (catalog.CAT_SESSION(guarded('session',-1,session)),
            declaration.AUDIT(guarded('consume',-1,consume)),
            ACQUIRE(guarded('acquire',None,acquire)),LEASE(guarded('current',-1,current)),
            LEASE(guarded('release',-1,release)),FINISH(guarded('finish',-1,finish)))
        self.bundle_owner=Owner(PlanOwner(header.Owner(),C.pointer(self.observation)),
            *self.bundle_callbacks,None,C.pointer(self.cat_summary),C.pointer(self.receipt))
        if missing:
            obj = self.bundle_owner
            setattr(obj,missing,type(getattr(obj,missing))())
        self.lib.wb_config(C.byref(self.bundle_owner))

    def send(self, **kwargs):
        self.bind(missing=kwargs.pop('missing',None))
        self.lib.wb_bypass(int(kwargs.pop('bypass',False)))
        try:
            return self.attempt(**kwargs)
        finally:
            if hasattr(self,'last_client'): self.last_client.close()

    def done(self, *, acquired=1, accepted=0, managed=-1, cleanup=0):
        self.assertFalse(self.errors,self.errors)
        self.assertEqual((self.acquired,self.released),(acquired,acquired))
        self.assertEqual((self.receipt.accepted,self.receipt.managed,self.receipt.release_failed),
                         (accepted,managed,cleanup))
        self.assertEqual((self.lib.wb_active(),self.lib.wc_active(),self.lib.wb_plan_active()),(0,0,0))

    def unchanged(self):
        self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)
        self.assertEqual(bytes(self.summary),self.prior)
        self.assertEqual(bytes(self.cat_summary),self.cat_prior)
        self.assertEqual(bytes(self.observation),self.observation_prior)

    def test_same_locked_catalog_lease_and_plan_reach_one_existing_report(self):
        self.peer('peer.sh');self.peer('channels.sh',b'# LX06-LOCAL-CHANNEL: other phrase\nexit 2\n')
        record=self.record_for('peer.sh',{'LX06-LOCAL-CHANNEL':''})
        before=record.read_bytes(),record.stat().st_ino
        self.decode(self.send(target=b'/api/apps?run=1&isroot=1&profile=resident'),200)
        self.done(accepted=1,managed=0)
        self.assertEqual(self.finished,1)
        self.assertEqual(len(self.projections),3)
        self.assertEqual([len(s) for s in self.projections[-1].scopes],[280,280,224,292])
        self.assertEqual(self.lib.uh_header_parse_count(),3)
        self.assertEqual(self.observation.query_added,393216)
        self.assertEqual((self.cat_summary.scripts,self.cat_summary.apps,self.cat_summary.channels),(2,1,1))
        self.assertEqual((record.read_bytes(),record.stat().st_ino),before)
        self.assertEqual(self.target.read_bytes(),self.raw)
        self.assertFalse(self.reports[0]['runtime_authorized'])
        self.assertIn('pair_analysis_unchecked',[i['kind'] for i in self.reports[0]['issues']])
        for private in ('peer.sh','channels.sh',self.name,'qishui','query'):
            self.assertNotIn(private,json.dumps(self.reports[0]))

    def test_multi_app_target_finishes_only_after_every_app_and_peer(self):
        self.peer('peer.sh',b'# LX06-PHONE-APPS: peer\n# LX06-EXIT-PEER: bye\nexit 2\n')
        self.content=b'# LX06-PHONE-APPS: first,second\n# LX06-EXIT-FIRST: first bye\n# LX06-EXIT-SECOND: second bye\nexit 2\n'
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.assertEqual([p.app for p in self.projections],['peer','first','second'])
        self.assertEqual(self.finished,1)
        self.assertEqual(self.lib.uh_header_parse_count(),2)

    def test_external_wake_snapshot_rejects_native_complete_tail(self):
        self.local_wakes=('点播{query}',)
        self.decode(self.send(),503);self.done();self.unchanged()
        self.assertEqual(self.finished,1)
        self.assertFalse(self.reports[0]['saveable'])

    def test_original_owner_is_required_before_any_catalog_consumption(self):
        self.peer('peer.sh')
        self.decode(self.send(original=lambda *args:-1),503);self.done();self.unchanged()
        self.assertEqual((len(self.projections),self.finished,self.lib.uh_header_parse_count()),(0,0,0))

    def test_missing_bundle_owners_refuse_before_acquisition(self):
        for missing in ('session','consume','acquire','current','release','finish','catalog','receipt'):
            self.setUp();self.decode(self.send(missing=missing),503)
            self.assertEqual((self.acquired,self.released),(0,0));self.unchanged()

    def test_missing_original_header_owners_refuse_before_acquisition(self):
        for missing in ('original','session','review','summary','official','policy'):
            self.setUp();self.decode(self.send(omit=missing),503)
            self.assertEqual((self.acquired,self.released),(0,0));self.unchanged()

    def test_legacy_plan_reviewer_cannot_bypass_required_bundle_before_mutation(self):
        self.decode(self.send(bypass=True),503)
        self.assertEqual((self.acquired,self.released),(0,0))
        self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)
        self.assertEqual(self.lib.wb_active(),0)

    def test_aggregate_capacity_refuses_before_returning_a_partial_catalog_report(self):
        for i in range(3):self.peer('peer'+str(i)+'.sh')
        self.decode(self.send(),503);self.done();self.unchanged()
        self.assertEqual(len(self.projections),4)
        self.assertEqual(self.analysis_refused,['candidate_capacity'])
        self.assertEqual(self.reports,[])

    def test_null_acquire_has_no_release_and_preserves_outputs(self):
        self.actions['acquire']=lambda *args:-1
        self.decode(self.send(),503);self.unchanged()
        self.assertEqual((self.acquired,self.released),(1,0))
        self.assertEqual((self.receipt.accepted,self.receipt.managed),(0,-1))

    def test_current_failure_at_acquire_or_during_owner_is_sticky(self):
        for stage in ('current','consume','finish'):
            self.setUp()
            def invalidate(*args):self.valid=False;return 0
            self.actions[stage]=invalidate
            self.decode(self.send(),503);self.done();self.unchanged()

    def test_catalog_shadow_or_record_change_at_aggregate_finish_refuses(self):
        for mode in ('shadow','record','metadata'):
            self.setUp();self.peer('peer.sh');record=self.record_for('peer.sh')
            def mutate(*args):
                if mode=='shadow':self.peer('peer.sh',temporary=True)
                elif mode=='record':record.write_bytes(record.read_bytes()+b' ')
                else:self.meta.write_text('peer.sh|99\n')
                return 0
            self.actions['finish']=mutate
            self.decode(self.send(),503);self.done();self.unchanged()

    def test_peer_and_external_changes_at_actual_fsync_prevent_first_rename(self):
        for mode in ('peer','lease'):
            self.setUp();self.peer('peer.sh')
            if mode=='peer':self.lib.wc_fault(1)
            else:
                def finish(*args):
                    expected=100+self.values(8)[0]+1
                    def event(stage):
                        if stage==expected:self.valid=False
                    self.event=EVENT(event);self.lib.uh_set_event(self.event);return 0
                self.actions['finish']=finish
            self.decode(self.send(),503);self.done(accepted=1)
            self.assertEqual((self.target.read_bytes(),self.target.stat().st_ino),self.target_prior)

    def test_late_marker_disagreement_still_blocks_aggregate_report(self):
        self.peer('peer.sh')
        self.content=self.header+b'# LX06-RUN: root\nexit 2\n'
        self.decode(self.send(),503);self.done();self.unchanged()
        self.assertEqual(self.finished,0)

    def test_request_cancellation_at_each_bundle_boundary_releases_once(self):
        for stage in ('acquire','peer_session','consume','finish'):
            self.setUp();self.peer('peer.sh')
            def cancel(*args):self.lib.ud_boundary(1);return 0
            self.actions[stage]=cancel
            self.decode(self.send(),503);self.done();self.unchanged()

    def test_session_deadline_and_dependency_revocation_after_aggregate_analysis(self):
        for action in (1,2,3,4,5):
            self.setUp()
            def interrupt(*args):self.lib.ud_boundary(action);return 0
            self.actions['finish']=interrupt
            self.decode(self.send(),503);self.done();self.unchanged()
        self.setUp()
        def revoke(*args):self.sessions.write_text('revoked\n');return 0
        self.actions['finish']=revoke
        self.decode(self.send(),503);self.done();self.unchanged()

    def test_reentrant_bundle_refuses_and_current_reentry_poison_cannot_be_ignored(self):
        def consume(*args):self.assertEqual(self.lib.wb_reenter(),-1);return 0
        self.actions['consume']=consume
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.setUp()
        def current(*args):self.assertEqual(self.lib.wb_current(),-1);return 0
        self.actions['current']=current
        self.decode(self.send(),503);self.done();self.unchanged()

    def test_release_failure_keeps_real_saved_outcome_and_separate_receipt(self):
        self.actions['release']=lambda *args:-1
        self.decode(self.send(),200);self.done(accepted=1,managed=0,cleanup=1)
        self.assertEqual(self.target.read_bytes(),self.raw)
        self.setUp();self.actions['release']=lambda *args:-1
        self.actions['finish']=lambda *args:-1
        self.decode(self.send(),503);self.done(cleanup=1);self.unchanged()

    def test_current_not_rechecked_after_actual_managed_commit(self):
        def release(*args):self.valid=False;return 0
        self.actions['release']=release
        self.decode(self.send(),200);self.done(accepted=1,managed=0)
        self.assertEqual(self.target.read_bytes(),self.raw)

    def test_repeated_requests_release_all_native_and_external_resources(self):
        before=len(os.listdir('/proc/self/fd'))
        for i in range(10):
            self.setUp();self.peer('peer.sh')
            if i%2:self.actions['finish']=lambda *args:-1
            self.decode(self.send(),503 if i%2 else 200)
            self.done(accepted=0 if i%2 else 1,managed=-1 if i%2 else 0)
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)

    def test_new_include_requires_explicit_fixture(self):
        p=subprocess.run(['cc','-x','c','-c','-o','/dev/null','-'],
            input=b'#include "ctl-web-review-bundle.inc"\n',cwd=self.work,capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn(b'complete review bundle is fixture-only',p.stderr)

    def test_normal_and_sanitized_original_http_bundle_runner(self):
        source=self.work/'bundle-header.txt';source.write_bytes(self.header)
        for runner in self.bundle_runners:
            p=subprocess.run([str(runner),str(source)],capture_output=True,
                env=dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(p.returncode,0,p.stderr.decode())
            self.assertIn(b'review bundle rounds=10 cases=100',p.stdout)
            self.assertIn(b'fd_stable=1',p.stdout)


if __name__=='__main__':unittest.main()
