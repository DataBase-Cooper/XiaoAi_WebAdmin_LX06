"""Complete collector through ORIGINAL HTTP/recognition/bundle/write gates."""
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_recognition_upload_draft as recognition
import test_web_review_bundle_draft as bundle
import test_web_declaration_review_draft as declaration
import test_web_writer_draft as writers
import test_declaration_snapshot_review_draft as snapshot
from upload_declaration_collector_draft import UploadDeclarationCollector
from settings_draft import Invalid


class UploadCollector(unittest.TestCase):
    HEADER_STAGE = True
    run_patch = recognition.RecognitionUpload.__dict__['run_patch']
    for _name in ('multipart', 'wire', 'receive_all', 'values', 'attempt', 'attach',
                  'decode', 'peer', 'record_for', 'hook', 'send', 'done', 'unchanged',
                  'policy', 'model_policy'):
        locals()[_name] = recognition.RecognitionUpload.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        recognition.RecognitionUpload.setUpClass.__func__(cls)
        native = (cls.work/'recognition-upload-bundle.generated.h')
        text = native.read_text()
        old = '.peer_session=br_peer_session,.consume=br_review,'
        if text.count(old) != 1:
            raise AssertionError('original runner consumer drift')
        text = text.replace(old, '.peer_session=br_peer_session,.consume=udct_review,')
        text = ('#ifdef WEB_REVIEW_BUNDLE_RUNNER\n'
                'static int udct_review(const char *,const struct cfg *,const struct cfg *,\n'
                ' const struct cfg_metadata *,const struct cfg_bridge_app *,\n'
                ' const struct decl_table *,void *);\n#endif\n')+text
        native.write_text(text)
        cls.wrapper.write_text(cls.wrapper.read_text()+'\n#include "upload-declaration-collector.inc"\n'
                               '#include "test-upload-declaration-collector.c"\n')
        cls.command += ['-DLX06_UPLOAD_DECLARATION_COLLECTOR_FIXTURE']
        cls.collector_commands, cls.collector_runners, cls.native_outputs = [], [], []
        oldlib = cls.lib
        cls.library = cls.work/'upload-collector.so'
        for name, flags in [('upload-collector.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('upload-collector-normal', ['-DWEB_REVIEW_BUNDLE_RUNNER']),
                ('upload-collector-sanitized', ['-DWEB_REVIEW_BUNDLE_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            command = [*cls.command, *flags, '-o', str(cls.work/name)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode:
                raise AssertionError(run.stdout+run.stderr)
            cls.collector_commands.append(command)
            if not name.endswith('.so'):
                cls.collector_runners.append(cls.work/name)
        cls.lib = C.CDLL(str(cls.library))
        for name in ('uh_first_init', 'uh_init', 'uh_attach', 'uh_receive', 'uh_value', 'uh_config',
                     'uh_send_config', 'uh_preflight_config', 'uh_set_review', 'ud_budget', 'ud_busy',
                     'ud_boundary', 'web_catalog_begin', 'web_catalog_visit', 'wb_config', 'uh_set_event',
                     'ru_config', 'ro_fault'):
            getattr(cls.lib, name).argtypes = getattr(oldlib, name).argtypes
            getattr(cls.lib, name).restype = getattr(oldlib, name).restype
        snapshot.DeclarationSnapshotReview.setUpClass()
        cls.addClassCleanup(snapshot.DeclarationSnapshotReview.doClassCleanups)
        cls.snapshots = snapshot.DeclarationSnapshotReview
        # Same exact ABI rule as the preceding directory collector, no struct
        # or macro differences ignored. Only the pinned upload API is removed.
        for name in ('ctl-config.h', 'declaration-reader.h', 'template-matcher.h'):
            source = (cls.work/name).read_bytes()
            if name == 'ctl-config.h':
                patch = (writers.DRAFT/'rev11-upload-parser.patch').read_bytes().replace(b'\r\n', b'\n')
                block = b''.join(line[1:]+b'\n' for line in patch.split(b'--- a/ctl-config.c')[0].splitlines()
                                 if line.startswith(b'+') and not line.startswith(b'+++'))
                if source.count(block) != 1:
                    raise AssertionError('original upload API drift')
                source = source.replace(block, b'', 1)
            if source != (cls.snapshots.work/name).read_bytes():
                raise AssertionError('native loan ABI drift: '+name)
        cls.lib.udct_size.argtypes = [C.c_int]
        cls.lib.udct_size.restype = C.c_size_t
        for i, name in enumerate(('decl_test_cfg_size', 'decl_test_table_size')):
            fn = getattr(cls.snapshots.lib, name); fn.restype = C.c_size_t
            if fn() != cls.lib.udct_size(i):
                raise AssertionError('native sizeof drift')
        cls.lib.uh_first_init(); cls.addClassCleanup(cls.lib.uh_init)
        cls.methods = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_UPLOAD_COLLECTOR_REPORT')
        if report:
            dest = Path(report).parent/'materialized'
            sources = {}
            for label, root in [('upload', cls.work), ('snapshot', cls.snapshots.work)]:
                for p in root.rglob('*'):
                    if p.is_file() and p.suffix in ('.c', '.h', '.inc', '.patch'):
                        key = str(Path(label)/p.relative_to(root))
                        out = dest/key; out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(p.read_bytes())
                        sources[key] = hashlib.sha256(p.read_bytes()).hexdigest()
            Path(report).write_text(json.dumps(dict(methods=cls.methods,
                commands=cls.collector_commands, native=cls.native_outputs,
                generated_sources_sha256=sources, fixture_only=True, integrated=False,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in [cls.library, *cls.collector_runners]}), indent=2)+'\n')

    def setUp(self):
        recognition.RecognitionUpload.setUp(self)
        self.snapshots.lib.gdr_test_fault(0)
        self.collector = UploadDeclarationCollector(self.library, self.snapshots.copy_owner,
                                                   lambda: self.valid)
        self.addCleanup(self.collector.close)
        self.inspections = []
        self.collect_actions = {}
        self.review_budgets = dict(pair_budget=1, pronunciation_budget=1)

    def tearDown(self):
        self.methods.append(self.id())
        self.assertEqual(self.lib.upload_declaration_current(), -1)
        self.collector.close()
        self.assertEqual((self.collector.batch.used, self.collector.batch.entries), (0, []))

    def bind(self, *, missing=None):
        bundle.ReviewBundle.bind(self, missing=missing)
        def consume(name, defaults, effective, metadata, app, table, ctx):
            try:
                self.collector.consume(name, effective, table)
                fn = self.collect_actions.get('consume')
                return fn(name, effective, table) if fn else 0
            except Invalid as e:
                self.analysis_refused.append(str(e)); return -1
            except BaseException as e:
                self.errors.append(e); return -1
        def finish(scope, lease, ctx):
            try:
                self.finished += 1
                fn = self.collect_actions.get('before_finish')
                if fn: fn()
                result = self.collector.finish(self.snapshot, **self.review_budgets)
                self.inspections.append(result)
                report = json.loads(result.report)
                # Actual original owner save policy; collector issues no grant.
                return self.hook('finish', report) or (0 if report['saveable'] else -1)
            except Invalid as e:
                self.analysis_refused.append(str(e)); return -1
            except BaseException as e:
                self.errors.append(e); return -1
        self.collect_callbacks = declaration.AUDIT(consume), bundle.FINISH(finish)
        if missing != 'consume': self.bundle_owner.consume = self.collect_callbacks[0]
        if missing != 'finish': self.bundle_owner.finish = self.collect_callbacks[1]
        self.lib.wb_config(C.byref(self.bundle_owner))

    def test_actual_http_full_records_tail_order_and_user_values_preserved(self):
        self.peer('peer.sh'); self.peer('channels.sh', b'# LX06-LOCAL-CHANNEL: other phrase\nexit 2\n')
        self.meta.write_text('peer.sh|2\nchannels.sh|1\n'); self.meta.chmod(0o600)
        record = self.record_for('peer.sh', {'LX06-LOCAL-CHANNEL': ''})
        before = record.read_bytes(), record.stat().st_ino
        self.decode(self.send(), 200); self.done(accepted=1, managed=0)
        self.assertEqual((record.read_bytes(), record.stat().st_ino), before)
        self.assertEqual(self.target.read_bytes(), self.raw)
        result = self.inspections[0]; report = json.loads(result.report)
        self.assertEqual([s['declared_counts'] for s in report['sources']],
                         [[280, 0, 224, 292], [0, 1, 0, 0], [280, 280, 224, 292]])
        self.assertEqual(self.lib.uh_header_parse_count(), 3)
        self.assertEqual(json.loads(result.views[0])['channel']['local'], '')
        self.assertFalse(report['runtime_authorized'])
        self.assertNotIn(b'synthetic_private', result.report+b''.join(result.views))
        self.collector.close()
        self.assertEqual(json.loads(result.views[0])['channel']['local'], '')

    def test_original_aggregate_capacity_retained_no_partial_directory_result(self):
        for count in (3, 4):
            self.setUp()
            for i in range(count-1): self.peer('peer%d.sh' % i)
            self.decode(self.send(), 200 if count == 3 else 503)
            self.done(accepted=int(count == 3), managed=0 if count == 3 else -1)
            self.assertEqual(self.lib.uh_header_parse_count(), count)
            self.assertEqual(len(self.collector.batch.entries), count)
            if count == 3:
                report = json.loads(self.inspections[0].report)
                self.assertEqual(len(report['sources']), count)
                self.assertTrue(all(s['declared_counts'] == [280, 280, 224, 292]
                                    for s in report['sources']))
            else:
                self.assertEqual(self.inspections, [])
                self.unchanged()

    def test_blocking_expression_report_refuses_before_first_mutation(self):
        self.content = '# 小爱通道唤醒词: "小爱同学" OR 测试甲\nexit 2\n'.encode()
        self.decode(self.send(), 503); self.done(); self.unchanged()
        self.assertFalse(json.loads(self.inspections[0].report)['saveable'])

    def test_original_recognition_header_and_policy_gates_remain_mandatory(self):
        self.content = b'# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n'
        self.policy(policy=dict(recognition=dict(regex_enabled=False)))
        self.decode(self.send(), 503); self.done(); self.unchanged()
        self.assertEqual(self.inspections, [])
        self.assertEqual(self.collector.batch.entries, [])

    def test_8192_full_record_preserved_and_8193_refuses(self):
        for size in (8192, 8193):
            self.setUp()
            record = self.store/(self.name+'.json')
            raw = b'{"opaque":"'+b'x'*(size-13)+b'"}'
            self.assertEqual(len(raw), size)
            record.write_bytes(raw); record.chmod(0o600)
            before = record.read_bytes(), record.stat().st_ino
            self.decode(self.send(), 200 if size == 8192 else 503)
            self.done(accepted=int(size == 8192), managed=0 if size == 8192 else -1)
            self.assertEqual((record.read_bytes(), record.stat().st_ino), before)
            if size == 8193: self.unchanged()

    def test_snapshot_allocation_and_budget_refusal_release_original_lease(self):
        for fault in (False, True):
            self.setUp()
            if fault: self.snapshots.lib.gdr_test_fault(1)
            else: self.collector.batch.budget = 0
            self.decode(self.send(), 503); self.done(); self.unchanged()
            self.assertEqual(self.inspections, [])

    def test_source_change_or_external_revocation_after_analysis_blocks_rename(self):
        for mode in ('source', 'lease'):
            self.setUp(); self.peer('peer.sh')
            def finish(*args):
                expected = 100+self.values(8)[0]+1
                def event(code):
                    if code == expected:
                        if mode == 'lease': self.valid = False
                        else: (self.persistent/'peer.sh').write_bytes(b'changed\n')
                self.event = bundle.EVENT(event); self.lib.uh_set_event(self.event)
                return 0
            self.actions['finish'] = finish
            try:
                self.decode(self.send(), 503); self.done(accepted=1)
                self.assertEqual((self.target.read_bytes(), self.target.stat().st_ino), self.target_prior)
            finally: self.lib.uh_set_event(bundle.EVENT())

    def test_owner_finish_refusal_and_release_failure_keep_distinct_receipts(self):
        self.actions['finish'] = lambda *args: -1
        self.decode(self.send(), 503); self.done(); self.unchanged()
        self.setUp(); self.actions['release'] = lambda *args: -1
        self.decode(self.send(), 200); self.done(accepted=1, managed=0, cleanup=1)
        self.assertEqual(self.target.read_bytes(), self.raw)

    def test_nonliteral_external_current_and_reentry_poison_entire_review(self):
        self.collector.external = lambda: 1
        self.decode(self.send(), 503); self.done(); self.unchanged()
        self.setUp()
        def reenter(name, cfg, table):
            self.collector.external = lambda: self.collector.consume(name, cfg, table) or True
            return 0
        self.collect_actions['consume'] = reenter
        self.decode(self.send(), 503); self.done(); self.unchanged()

    def test_finish_without_native_scope_cannot_reuse_previous_report(self):
        self.decode(self.send(), 200); self.done(accepted=1, managed=0)
        result = self.inspections[0]
        with self.assertRaises(Invalid): self.collector.finish()
        self.collector.close()
        with self.assertRaises(Invalid): self.collector.consume(self.name.encode(), None, None)
        self.assertTrue(json.loads(result.report)['saveable'])

    def test_multi_app_channel_only_and_empty_overrides_use_same_records(self):
        self.content = b'# LX06-PHONE-APPS: first,second\n# LX06-EXIT-FIRST: bye\n' \
            b'# LX06-EXIT-SECOND: goodbye\n# LX06-LOCAL-CHANNEL: target\nexit 2\n'
        self.peer('peer.sh', b'# LX06-LOCAL-CHANNEL: peer phrase\nexit 2\n')
        record = self.record_for(self.name, {'LX06-LOCAL-CHANNEL': ''})
        before = record.read_bytes(), record.stat().st_ino
        self.decode(self.send(), 200); self.done(accepted=1, managed=0)
        self.assertEqual(self.lib.uh_header_parse_count(), 2)
        result = self.inspections[0]
        self.assertEqual(len(result.views), 3)
        self.assertEqual([json.loads(v)['channel']['local'] for v in result.views[1:]], ['', ''])
        self.assertEqual((record.read_bytes(), record.stat().st_ino), before)

    def test_exact_snapshot_and_aggregate_output_budget_refuse_whole_upload(self):
        self.decode(self.send(), 200); self.done(accepted=1, managed=0)
        result = self.inspections[0]
        total = len(result.report)+sum(map(len, result.views))
        size = self.snapshots.copy_owner.lib.gdr_size()
        for snapshot_bytes, output_bytes, status in ((size, total, 200),
                (size-1, total, 503), (size, total-1, 503)):
            self.setUp()
            self.collector.batch.budget = snapshot_bytes
            self.review_budgets['output_budget'] = output_bytes
            self.decode(self.send(), status)
            self.done(accepted=int(status == 200), managed=0 if status == 200 else -1)
            if status != 200:
                self.assertEqual(self.inspections, []); self.unchanged()

    def test_request_cancellation_after_finish_and_record_change_refuse(self):
        for action in range(1, 6):
            self.setUp()
            self.actions['finish'] = lambda *args: self.lib.ud_boundary(action) or 0
            self.decode(self.send(), 503); self.done(); self.unchanged()
        self.setUp()
        record = self.record_for(self.name)
        self.collect_actions['consume'] = lambda *args: record.write_bytes(b'{}') and 0
        self.decode(self.send(), 503); self.done(); self.unchanged()

    def test_full_32_script_directory_and_last_peer_blocker(self):
        self.content = b'# LX06-LOCAL-CHANNEL: target phrase\nexit 2\n'
        for i in range(31): self.peer('peer%02d.sh' % i, b'# ordinary script\nexit 2\n')
        self.decode(self.send(), 200); self.done(accepted=1, managed=0)
        self.assertEqual(len(self.inspections[0].views), 32)
        self.assertEqual(self.lib.uh_header_parse_count(), 32)
        self.setUp(); self.content = b'# LX06-LOCAL-CHANNEL: target phrase\nexit 2\n'
        for i in range(31): self.peer('peer%02d.sh' % i, b'# ordinary script\nexit 2\n')
        self.peer('peer30.sh', '# 小爱通道唤醒词: 小爱同学\nexit 2\n'.encode())
        self.decode(self.send(), 503); self.done(); self.unchanged()
        self.assertFalse(json.loads(self.inspections[0].report)['saveable'])

    def test_original_native_normal_and_sanitizer_http_runner_with_new_collector(self):
        source = self.work/'collector-header.txt'; source.write_bytes(self.header)
        for runner in self.collector_runners:
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',
                       UBSAN_OPTIONS='halt_on_error=1')
            run = subprocess.run([str(runner), str(source)], capture_output=True,
                                 text=True, env=env)
            self.native_outputs.append(dict(runner=runner.name, rc=run.returncode,
                                            stdout=run.stdout, stderr=run.stderr))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)


if __name__ == '__main__':
    unittest.main()
