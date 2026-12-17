"""Complete declarations in ORIGINAL recognition preview/save/restore lock."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_selection_draft as prior
import test_declaration_snapshot_review_draft as snapshot
from recognition_declaration_review_draft import RecognitionDeclarationReview
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionDeclarationReviewTest(unittest.TestCase):
    @classmethod
    def build(cls, name, extra=()):
        if '_compile_commands' not in cls.__dict__: cls._compile_commands = []
        cls._compile_commands.append([*cls.flags,*extra,*cls.sources,'-o',str(cls.work/name)])
        prior.RecognitionSelection.build.__func__(cls,name,extra)

    run_patch = classmethod(prior.RecognitionSelection.run_patch.__func__)
    for _name in ('new_session', 'peer', 'policy', 'refused', 'meta_write'):
        locals()[_name] = getattr(prior.RecognitionSelection, _name)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionSelection.setUpClass.__func__(cls)
        old = cls.lib
        # The original projection preparer pins the complete historical helper.
        # Its consumed public fragments must still equal CURRENT runtime code.
        # Keep the current helper on compiler include paths; the pinned resource
        # below is only input to the unchanged original projection preparers.
        current = (DRAFT/'ctl-helper.inc').read_bytes()
        pinned = (Path(__file__).parent/'shared/original-ctl-projection.inc').read_bytes()
        if hashlib.sha256(pinned).hexdigest() != '02baff6f1b9981bfaffd040765164dd432869af878ea04b3869a9832b391cda8':
            raise AssertionError('original public projection resource drift')
        spans = {}
        for start, end in ((b'static int ctl_put(', b'static int ctl_find('),
                           (b'static int ctl_public(', b'static int ctl_map_json(')):
            if any(source.count(marker) != 1 for source in (current, pinned) for marker in (start, end)):
                raise AssertionError('original public projection boundary drift')
            original = pinned[pinned.index(start):pinned.index(end)]
            if current[current.index(start):current.index(end)] != original:
                raise AssertionError('current public projection differs from original')
            spans[start.decode()] = hashlib.sha256(original).hexdigest()
        projection = cls.work/'original-public-projection'
        projection.mkdir()
        for name in ('prepare-recognition-declaration-review.py', 'prepare-uninstall-declaration-review.py',
                     'recognition-catalog.inc', 'generated-settings-view.inc', 'prepare-generated-settings-view.py'):
            (projection/name).write_bytes((DRAFT/name).read_bytes())
        (projection/'ctl-helper.inc').write_bytes(pinned)
        cls.public_projection_source = dict(current_sha256=hashlib.sha256(current).hexdigest(),
            original_sha256=hashlib.sha256(pinned).hexdigest(), consumed_spans=spans,
            runtime_helper=str(DRAFT/'ctl-helper.inc'), source_only=str(projection/'ctl-helper.inc'))
        spec = importlib.util.spec_from_file_location('recognition_declaration_prepare',
            projection/'prepare-recognition-declaration-review.py')
        cls.preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.preparer)
        text = cls.wrapper.read_text()
        seam = '#include "test-recognition-selection.c"'
        if text.count(seam) != 1: raise AssertionError('original native runner seam')
        cls.wrapper.write_text(text.replace(seam,
            '#ifdef REC_SELECTION_RUNNER\n#define main rdn_legacy_main\n#endif\n'+seam+
            '\n#ifdef REC_SELECTION_RUNNER\n#undef main\n#endif',1))
        cls.composition = cls.preparer.prepare(cls.wrapper, cls.work)
        cls.wrapper = Path(cls.composition['wrapper'])
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#ifdef REC_SELECTION_RUNNER\n#undef main\n#endif\n'
                               '#include "test-recognition-declaration-review.c"\n')
        cls.flags += cls.composition['flags']
        cls.sources[1] = str(cls.wrapper)
        cls.build('recognition-declaration.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work/'recognition-declaration.so'
        cls.lib = C.CDLL(str(cls.library))
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                target = getattr(cls.lib, name)
                target.argtypes, target.restype = fn.argtypes, fn.restype
        snapshot.DeclarationSnapshotReview.setUpClass()
        cls.addClassCleanup(snapshot.DeclarationSnapshotReview.doClassCleanups)
        cls.snapshots = snapshot.DeclarationSnapshotReview
        # Exact shared native loan layout; only the original upload API differs.
        for name in ('ctl-config.h', 'declaration-reader.h', 'template-matcher.h'):
            source = (cls.work/name).read_bytes()
            if name == 'ctl-config.h':
                patch = (DRAFT/'rev11-upload-parser.patch').read_bytes().replace(b'\r\n', b'\n')
                block = b''.join(line[1:]+b'\n' for line in patch.split(b'--- a/ctl-config.c')[0].splitlines()
                                 if line.startswith(b'+') and not line.startswith(b'+++'))
                if source.count(block) != 1: raise AssertionError('original upload API drift')
                source = source.replace(block, b'', 1)
            if source != (cls.snapshots.work/name).read_bytes():
                raise AssertionError('native loan ABI drift: '+name)
        cls.methods, cls.native_outputs = [], []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_RECOGNITION_DECLARATION_REPORT')
        if report:
            destination = Path(report).parent/'materialized'
            sources = {}
            for label, root in [('recognition', cls.work), ('snapshot', cls.snapshots.work)]:
                for path in root.rglob('*'):
                    if path.is_file() and path.suffix in ('.c', '.h', '.inc', '.patch'):
                        name = str(Path(label)/path.relative_to(root))
                        out = destination/name
                        out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(path.read_bytes())
                        sources[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            Path(report).write_text(json.dumps(dict(methods=cls.methods,
                generated_sources_sha256=sources, fixture_only=True, integrated=False,
                commands=cls._compile_commands,
                snapshot_commands=cls.snapshots.commands,
                native=cls.native_outputs, composition_before_native_driver_include=cls.composition,
                artifacts={**{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                           [cls.library,*[cls.work/r['name'] for r in cls.native_outputs]]},
                           'snapshot/declaration-copy.so':hashlib.sha256(
                               (cls.snapshots.work/'declaration-copy.so').read_bytes()).hexdigest()}
                ), indent=2)+'\n')

    def setUp(self):
        prior.RecognitionSelection.setUp(self)
        self.valid = True
        self.inspections, self.errors, self.session_calls = [], [], []
        self.before = self.after = self.on_session = None
        self.kind = 0
        self.options = dict(pair_budget=1, pronunciation_budget=1)
        self.snapshots.lib.gdr_test_fault(0)
        self.reviewer = self.make_reviewer()

    def make_reviewer(self, **kwargs):
        reviewer = RecognitionDeclarationReview(self.library, self.snapshots.copy_owner,
            kwargs.pop('current', lambda: self.valid), self.session_kind, **kwargs)
        self.addCleanup(reviewer.close)
        return reviewer

    def session_kind(self, name, app):
        self.session_calls.append((name, app))
        if self.on_session: self.on_session()
        return self.kind

    def audit(self, candidate):
        prior.RecognitionSelection.audit(self, candidate)
        if self.before: self.before()
        try:
            result = self.reviewer.review(self.session._scope, self.session.name, **self.options)
            self.inspections.append(result)
            if self.after: self.after()
            return json.loads(result.report)['saveable']
        except Invalid as error:
            self.errors.append(str(error))
            return False

    def edit(self, changes=None, **kwargs):
        return self.session.edit_recognition(changes or {}, kwargs.pop('audit', self.audit), **kwargs)

    def tearDown(self):
        self.methods.append(self.id())
        self.reviewer.close()
        self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))
        self.assertEqual(self.lib.recognition_declaration_current(), -1)
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def seed_target(self, raw=None, **record):
        if raw is not None: self.script.write_bytes(raw)
        self.policy(name='target.sh', **record)
        self.session.load()
        return self.record.read_bytes(), self.record.stat().st_ino

    def reports(self):
        return [json.loads(result.report) for result in self.inspections]

    def test_restore_uses_final_ctl_candidate_not_old_record_and_preview_is_zero_write(self):
        before = self.seed_target(opaque='synthetic_private',
            policy=dict(channels=dict(local=dict(mode='off'))),
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL': ''}))
        ctl = dict(action='ctl-restore', body=dict(version=1, keys=['LX06-LOCAL-CHANNEL']))
        for preview in (True, False):
            out = self.edit(restore=['local'], ctl=ctl, preview=preview)
            self.assertEqual(out['rc'], 0)
            self.assertEqual(out['recognition']['effective']['dispatch'], 'listen')
            view = json.loads(self.inspections[-1].views[0])
            self.assertEqual(view['channel']['local'], '播放{query}')
            self.assertNotIn(b'synthetic_private', self.inspections[-1].report+self.inspections[-1].views[0])
            if preview: self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)
        self.assertEqual(json.loads(self.record.read_bytes()), dict(opaque='synthetic_private'))
        self.assertTrue(all(not r['runtime_authorized'] for r in self.reports()))

    def test_restored_protected_default_refuses_and_preserves_exact_record(self):
        before = self.seed_target(raw='# 小爱通道唤醒词: "小爱同学" OR 测试甲\nexit 2\n'.encode(),
            opaque='retained', lx06_ctl_v1=json.dumps({'小爱通道唤醒词': '测试乙'},ensure_ascii=False))
        self.assertEqual(self.edit()['rc'], 0)
        ctl = dict(action='ctl-restore', body=dict(version=1, keys=['小爱通道唤醒词']))
        self.refused(self.edit(ctl=ctl))
        self.assertFalse(self.reports()[-1]['saveable'])
        self.assertIn('protected_name', [i['kind'] for i in self.reports()[-1]['issues']])
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_metadata_order_persistent_shadow_all_apps_and_channel_only(self):
        self.peer(self.uploads, 'multi.sh', raw=b'# broken shadow \xff\n')
        self.peer(self.persistent, 'multi.sh', raw=(
            '# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n'
            '# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n').encode())
        p = self.policy(name='multi.sh', opaque='synthetic_private',
                        lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL': ''}))
        before = p.read_bytes(), p.stat().st_ino
        self.meta_write(b'multi.sh|3\ntarget.sh|2\n')
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        self.assertEqual(self.session_calls, [('multi.sh','first'),('multi.sh','last')])
        self.assertEqual([s['script'] for s in self.reports()[0]['sources']], ['0','0','1'])
        self.assertEqual((p.read_bytes(),p.stat().st_ino), before)

    def test_full_tail_peer_and_empty_channels_are_reviewed(self):
        raw = self.snapshots.declaration.header().encode()+b'\nexit 2\n'
        self.peer(self.persistent, 'full.sh', raw=raw)
        p = self.policy(name='full.sh', opaque='synthetic_private')
        before = p.read_bytes()
        self.assertEqual(self.edit({'local.mode': 'off'}, preview=True)['rc'], 0)
        sources = self.reports()[0]['sources']
        self.assertIn([280,280,224,292], [s['declared_counts'] for s in sources])
        self.assertGreater(max(map(len,self.inspections[0].views)), 8192)
        self.assertEqual(p.read_bytes(), before)
        self.assertFalse(self.record.exists())

    def test_last_peer_protected_expression_blocks_write(self):
        self.peer(self.persistent, 'last.sh', raw='# 小爱通道唤醒词: 小爱同学\nexit 2\n'.encode())
        self.refused(self.edit({'local.mode': 'off'}))
        self.assertFalse(self.record.exists())
        self.assertFalse(self.reports()[0]['saveable'])

    def test_snapshot_budget_allocation_nonliteral_and_bad_session_refuse(self):
        self.peer(self.persistent, raw=b'# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: pause => pause\nexit 2\n')
        for mode in ('budget','allocation','current','session'):
            with self.subTest(mode=mode):
                self.reviewer.close()
                self.reviewer = self.make_reviewer(snapshot_budget=0 if mode=='budget' else 8*1024*1024,
                    current=(lambda: 1) if mode=='current' else (lambda: self.valid))
                self.kind = True if mode=='session' else 0
                self.snapshots.lib.gdr_test_fault(int(mode=='allocation'))
                self.refused(self.edit({'local.mode':'off'}))
                self.assertFalse(self.record.exists())

    def test_complete_peer_record_8192_and_8193(self):
        self.peer(self.persistent)
        for size in (8192,8193):
            path = self.store/'peer.sh.json'
            path.write_bytes(b'{"opaque":"'+b'x'*(size-13)+b'"}');path.chmod(0o600)
            before = path.read_bytes(),path.stat().st_ino
            out = self.edit(preview=True)
            self.assertEqual(out['rc'], 0 if size==8192 else -3)
            self.assertEqual((path.read_bytes(),path.stat().st_ino),before)

    def test_source_change_after_report_is_still_refused_by_original_writer(self):
        peer = self.peer(self.persistent)
        self.after = lambda: peer.write_bytes(peer.read_bytes()+b'# changed\n')
        self.refused(self.edit({'local.mode':'off'}))
        self.assertTrue(self.inspections)
        self.assertFalse(self.record.exists())

    def test_fsync_record_change_uncertainty_and_explicit_readback(self):
        self.peer(self.persistent)
        self.lib.rc_io_fault(str(self.store/'peer.sh.json').encode(),2)
        self.refused(self.edit({'local.mode':'off'}))
        self.assertFalse(self.record.exists())
        self.lib.wo_fault(2)
        self.refused(self.edit({'local.mode':'off'}), 1)
        self.lib.wo_fault(0)
        self.refused(self.edit(), -2)
        self.session.load()
        self.assertEqual(self.edit(preview=True)['rc'],0)

    def test_no_review_duplicate_review_wrong_scope_and_native_reentry_cannot_bypass(self):
        self.refused(self.edit(audit=lambda _: True))
        def duplicate(_):
            self.audit(_)
            self.audit(_)
            return True
        self.refused(self.edit(audit=duplicate))
        self.reviewer.close();self.reviewer=self.make_reviewer()
        def wrong(_):
            try: self.reviewer.review(None,self.session.name,**self.options)
            except Invalid: pass
            return True
        self.refused(self.edit(audit=wrong))
        self.reviewer.close();self.reviewer=self.make_reviewer()
        self.peer(self.persistent, raw=b'# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: pause => pause\nexit 2\n')
        def reenter():
            try: self.reviewer.review(None,self.session.name)
            except Invalid: pass
        self.on_session=reenter
        self.refused(self.edit())
        self.assertFalse(self.record.exists())

    def test_original_gate_cancel_policy_and_stale_editor_remain_required(self):
        self.refused(self.edit({'local.mode':'off'},gate=lambda:False), -4)
        old = self.new_session();old.load()
        self.assertEqual(self.edit({'local.mode':'off'})['rc'],0)
        self.refused(old.edit_recognition({},self.audit),-2)
        self.refused(self.edit({'regex_enabled':False,'local.mode':'regex'}))

    def test_owned_report_survives_scope_and_python_owner_close(self):
        self.assertEqual(self.edit(preview=True)['rc'],0)
        result=self.inspections[0]
        self.reviewer.close();self.session.close()
        self.assertTrue(json.loads(result.report)['sources'])
        self.assertTrue(json.loads(result.views[0])['channel'])
        with self.assertRaises(Invalid): self.reviewer.review(None,b'target.sh')

    def test_exact_snapshot_and_aggregate_output_budgets(self):
        self.assertEqual(self.edit(preview=True)['rc'],0)
        first = self.inspections[-1]
        output_bytes = len(first.report)+sum(map(len,first.views))
        size = self.snapshots.lib.gdr_size()
        self.reviewer.close();self.reviewer=self.make_reviewer(snapshot_budget=size)
        self.options['output_budget']=output_bytes
        self.assertEqual(self.edit(preview=True)['rc'],0)
        self.assertEqual(self.inspections[-1],first)
        self.options['output_budget']=output_bytes-1
        self.refused(self.edit(preview=True))
        self.reviewer.close();self.reviewer=self.make_reviewer(snapshot_budget=size-1)
        self.options.pop('output_budget')
        self.refused(self.edit(preview=True))
        self.assertFalse(self.record.exists())

    def test_external_dependency_revocation_after_report_uses_original_gate(self):
        self.after=lambda:setattr(self,'valid',False)
        # The new audit's post-callback current catches it BEFORE mutation:
        # original audit refusal (-3), not the later writer-gate code (-4).
        self.refused(self.edit({'local.mode':'off'},gate=lambda:self.valid))
        self.assertTrue(self.inspections)
        self.assertFalse(self.record.exists())

    def test_late_target_declaration_is_not_silently_replaced_by_complete_audit(self):
        self.script.write_bytes(b'# padding\n'*1000+b'# LX06-LOCAL-CHANNEL: changed\nexit 2\n')
        self.session.load()
        self.refused(self.edit({'local.mode':'off'}))
        self.assertFalse(self.inspections)
        self.assertFalse(self.record.exists())

    def test_preparer_pins_and_fixture_macro_refuse_drift(self):
        old=self.preparer.PINS
        self.preparer.PINS={name:'0'*64 for name in old}
        try:
            with self.assertRaisesRegex(ValueError,'dependency drift'):
                self.preparer.prepare(self.wrapper,self.work)
        finally: self.preparer.PINS=old
        flags=[f for f in self.flags if f!='-DLX06_RECOGNITION_DECLARATION_REVIEW_FIXTURE']
        command=[*flags,'-fsyntax-only',*self.sources]
        run=subprocess.run(command,capture_output=True,text=True,timeout=60)
        self.assertNotEqual(run.returncode,0)
        self.assertIn('recognition declaration review is fixture-only',run.stderr)
        self._compile_commands.append(command)

    def test_native_plain_and_sanitized_original_restore_chain(self):
        self.session.close()
        for name, flags in [('recognition-declaration-normal', []),
                ('recognition-declaration-sanitized', ['-O1','-g','-fsanitize=address,undefined',
                 '-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            self.build(name, ['-DREC_SELECTION_RUNNER', *flags])
            for path in self.store.glob('*.json'): path.unlink()
            env = dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            run = subprocess.run([str(self.work/name),str(self.work)],capture_output=True,text=True,
                                 env=env,timeout=120)
            self.native_outputs.append(dict(name=name,rc=run.returncode,stdout=run.stdout,stderr=run.stderr))
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn('20 recognition declaration cycles',run.stdout)


if __name__ == '__main__': unittest.main()
