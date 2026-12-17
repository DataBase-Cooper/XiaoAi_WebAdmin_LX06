"""Real original directory/lock/record callbacks feed the complete reviewer."""
import ctypes as C
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_web_declaration_catalog_draft as catalog
import test_web_writer_draft as writers
import test_declaration_snapshot_review_draft as snapshot
import directory_declaration_review_draft as review
from settings_draft import Invalid


class DirectoryDeclarationReview(unittest.TestCase):
    HEADER_STAGE = True
    run_patch = catalog.WebDeclarationCatalog.__dict__['run_patch']
    peer = catalog.WebDeclarationCatalog.peer
    record_for = catalog.WebDeclarationCatalog.record_for

    @classmethod
    def setUpClass(cls):
        catalog.WebDeclarationCatalog.setUpClass.__func__(cls)
        cls.setup_command = cls.command
        for patch in ('rev12-expression.patch', 'rev12-runtime.patch'):
            cls.run_patch(writers.DRAFT/patch)
        # Exact existing upload-context adaptation (RecognitionUpload).
        raw = (writers.DRAFT/'rev12-declaration.patch').read_bytes().replace(b'\r\n', b'\n')
        old = b' int cfg_parse(const char *header,size_t length,struct cfg *out) {\n'
        if raw.count(old) != 1:
            raise AssertionError('original declaration context drift')
        raw = raw.replace(old, b' static int cfg_parse_common(const char *header,size_t length,int script,\n')
        raw = raw.replace(b' static int cfg_parse_common(const char *header,size_t length,int script,\n'
            b'     if(!header||!out) return CFG_INVALID;\n',
            b' static int cfg_parse_common(const char *header,size_t length,int script,\n'
            b'                             struct cfg *out,size_t *extent) {\n')
        adapted = cls.work/'directory-rev12-declaration.patch'
        adapted.write_bytes(raw); cls.run_patch(adapted)
        cls.wrapper.write_text(cls.wrapper.read_text() +
            '\n#include "directory-declaration-review.inc"\n'
            '#include "test-directory-declaration-review.c"\n')
        cls.command = [*cls.command, '-DLX06_REV12_EXPRESSION_FIXTURE',
            '-DLX06_REV12_RUNTIME_FIXTURE', '-DLX06_REV12_DECLARATION_FIXTURE',
            '-DLX06_RECOGNITION_UPLOAD_FIXTURE', '-DLX06_DIRECTORY_DECLARATION_REVIEW_FIXTURE']
        cls.commands, cls.native_outputs, cls.directory_runners = [], [], []
        for name, flags in [('directory-review.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('directory-review-normal', ['-DDIRECTORY_DECLARATION_REVIEW_RUNNER']),
                ('directory-review-sanitized', ['-DDIRECTORY_DECLARATION_REVIEW_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            command = [*cls.command, *flags, '-o', str(cls.work/name)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode:
                raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command)
            if name.endswith('.so'):
                cls.lib = C.CDLL(str(cls.work/name))
            else:
                cls.directory_runners.append(cls.work/name)
        # This independent original snapshot/reviewer ABI must match the loans.
        snapshot.DeclarationSnapshotReview.setUpClass()
        cls.addClassCleanup(snapshot.DeclarationSnapshotReview.doClassCleanups)
        cls.snapshots = snapshot.DeclarationSnapshotReview
        for name in ('ctl-config.h', 'declaration-reader.h', 'template-matcher.h'):
            source = (cls.work/name).read_bytes()
            if name == 'ctl-config.h':
                # Upload-only API declaration from the ORIGINAL pinned patch;
                # no layout/macros are allowed to differ between both TUs.
                patch = (writers.DRAFT/'rev11-upload-parser.patch').read_bytes().replace(b'\r\n', b'\n')
                block = b''.join(line[1:]+b'\n' for line in patch.split(b'--- a/ctl-config.c')[0].splitlines()
                                 if line.startswith(b'+') and not line.startswith(b'+++'))
                if source.count(block) != 1:
                    raise AssertionError('original upload API declaration drift')
                source = source.replace(block, b'', 1)
            if source != (cls.snapshots.work/name).read_bytes():
                raise AssertionError('native loan ABI drift: '+name)
        cls.directory = review.DirectoryDeclarationReviewOwner(cls.work/'directory-review.so',
                                                              cls.snapshots.copy_owner)
        cls.lib.ddr_test_size.argtypes = [C.c_int]
        cls.lib.ddr_test_size.restype = C.c_size_t
        for n, name in enumerate(('decl_test_cfg_size', 'decl_test_table_size')):
            fn = getattr(cls.snapshots.lib, name); fn.restype = C.c_size_t
            if cls.lib.ddr_test_size(n) != fn():
                raise AssertionError('native loan sizeof drift')
        cls.lib.ddr_test_fault.argtypes = [C.c_int]
        cls.lib.ddr_test_stat.argtypes = [C.c_int]
        cls.lib.uh_first_init()
        cls.methods = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_DIRECTORY_REVIEW_REPORT')
        if report:
            dest = Path(report).parent/'materialized'
            files = {}
            for label, root in [('directory', cls.work), ('snapshots', cls.snapshots.work)]:
                for p in root.rglob('*'):
                    if p.is_file() and p.suffix in ('.c', '.h', '.inc', '.patch'):
                        name = str(Path(label)/p.relative_to(root))
                        out = dest/name; out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(p.read_bytes())
                        files[name] = hashlib.sha256(p.read_bytes()).hexdigest()
            Path(report).write_text(json.dumps(dict(methods=cls.methods, commands=cls.commands,
                setup_command=cls.setup_command, snapshot_commands=cls.snapshots.commands,
                inherited_snapshot_commands=cls.snapshots.inherited_commands,
                generated_sources_sha256=files, native=cls.native_outputs,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in [cls.work/'directory-review.so', *cls.directory_runners]},
                fixture_only=True, integrated=False), indent=2)+'\n')

    def setUp(self):
        # Reset ONLY the synthetic fixture directories owned by this class.
        catalog.WebDeclarationCatalog.setUp(self)
        self.lib.ddr_test_fault(0)
        self.snapshots.lib.gdr_test_fault(0)
        self.lib.uh_header_reset()
        self.session_calls = []

    def tearDown(self):
        self.methods.append(self.id())
        self.assertEqual(self.lib.ddr_test_stat(0), 0)
        self.assertEqual(self.directory.lib.directory_declaration_current(), -1)

    def kind(self, script, app):
        self.session_calls.append((script, app))
        # Prove the callbacks are inside the ORIGINAL settings lock.
        with (self.hcls.store/'.lock').open('rb') as lock:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return 2  # explicit synthetic owner, no app inference

    def prepare(self, operation='upload', **kwargs):
        return self.directory.prepare(operation, self.name,
            kwargs.pop('content', self.raw if operation == 'upload' else None),
            session=kwargs.pop('session', self.kind), current=kwargs.pop('current', lambda: True),
            **kwargs)

    def state(self):
        return {str(p.relative_to(self.work)): (p.read_bytes(), p.stat().st_ino)
            for root in (self.uploads, self.persistent, self.metadata, self.hcls.store)
            for p in root.iterdir() if p.is_file() and p.name != '.lock'}

    def test_real_directory_full_tail_records_views_and_no_mutation(self):
        self.peer('z.sh'); self.peer('a.sh', temporary=True)
        self.peer('z.sh', b'# stale shadow\nexit 2\n', temporary=True)
        self.record_for('z.sh', {'LX06-LOCAL-CHANNEL': ''})
        self.meta.write_text('z.sh|2\na.sh|1\n'); self.meta.chmod(0o600)
        before = self.state()
        result = self.prepare(pair_budget=1, pronunciation_budget=1)
        report = json.loads(result.report)
        self.assertEqual([s['declared_counts'] for s in report['sources']],
                         [[280, 0, 224, 292], [280, 280, 224, 292], [280, 280, 224, 292]])
        self.assertEqual(self.session_calls, [('z.sh', 'qishui'), ('a.sh', 'qishui'), (self.name, 'qishui')])
        self.assertEqual(self.lib.uh_header_parse_count(), 3)
        self.assertEqual(self.state(), before)
        self.assertFalse(report['runtime_authorized'])
        self.assertTrue(all(not s['policy_projected'] for s in report['sources']))
        self.assertGreater(len(result.views[-1]), 8192)
        public = json.loads(result.views[0])
        self.assertEqual(public['channel']['local'], '')
        self.assertIn('LX06-LOCAL-CHANNEL', public['overridden'])
        self.assertNotIn(b'synthetic_private', result.report+b''.join(result.views))

    def test_replacement_target_is_candidate_not_old_disk_and_original_cr_normalization(self):
        self.peer(self.name, b'# malformed stale disk\nexit 2\n')
        before = self.state()
        result = self.prepare(content='# 小爱通道唤醒词: "小爱同学" OR 测试甲\r\nexit 2\r\n'.encode())
        report = json.loads(result.report)
        self.assertEqual(len(report['sources']), 1)
        self.assertFalse(report['saveable'])  # observation succeeds, saving is NOT granted
        self.assertTrue(any(i['kind'] == 'protected_name' for i in report['issues']))
        self.assertEqual(self.lib.uh_header_parse_count(), 1)
        self.assertEqual(self.state(), before)

    def test_remove_audits_remaining_peers_not_retired_target_defaults_or_record(self):
        self.peer(self.name, b'# malformed target\nexit 2\n')
        self.record_for(self.name, {'LX06-LOCAL-CHANNEL': ''})
        self.peer('survivor.sh', '# 小爱通道唤醒词: "小明小明" OR 测试甲\nexit 2\n'.encode())
        before = self.state()
        result = self.prepare('remove')
        self.assertEqual(len(result.views), 1)
        self.assertEqual(self.session_calls, [])  # channel only, no fabricated App
        self.assertEqual(self.lib.uh_header_parse_count(), 1)
        self.assertEqual(self.state(), before)
        self.assertNotIn(b'malformed', b''.join(result.views))

    def test_last_remove_has_empty_review_and_retains_target(self):
        self.peer(self.name)
        before = self.state()
        result = self.prepare('remove')
        self.assertEqual(result.views, ())
        self.assertEqual(json.loads(result.report)['sources'], [])
        self.assertEqual(self.lib.uh_header_parse_count(), 0)
        self.assertEqual(self.state(), before)

    def test_multi_app_same_full_record_does_not_reparse_or_drop_channels(self):
        self.peer('multi.sh', b'# LX06-PHONE-APPS: demo,other\n# LX06-EXIT-DEMO: bye\n'
            b'# LX06-EXIT-OTHER: goodbye\n# LX06-LOCAL-CHANNEL: test\nexit 2\n')
        self.record_for('multi.sh', {'LX06-LOCAL-CHANNEL': ''})
        result = self.prepare(content=b'# LX06-LOCAL-CHANNEL: target\nexit 2\n')
        self.assertEqual(len(result.views), 3)
        self.assertEqual(self.session_calls, [('multi.sh', 'demo'), ('multi.sh', 'other')])
        self.assertEqual(self.lib.uh_header_parse_count(), 2)
        self.assertTrue(all(json.loads(v)['channel']['local'] == '' for v in result.views[:2]))

    def test_expression_cross_script_pronunciation_uses_selected_peer_and_candidate(self):
        self.peer('peer.sh', '# 小爱通道唤醒词: "小明小明" OR 测试甲\nexit 2\n'.encode())
        result = self.prepare(content='# 小爱通道唤醒词: 小智小智\nexit 2\n'.encode())
        found = [i for i in json.loads(result.report)['issues'] if i['kind'] == 'expression_pronunciation_near']
        self.assertTrue(found)
        self.assertEqual([i['script'] for i in found[0]['locations']], ['0', '1'])

    def test_session_refusal_exception_bool_or_unknown_refuses_whole_review(self):
        before = self.state()
        def broken(*args): raise ValueError('synthetic_private')
        for kind in (lambda *a: True, lambda *a: -1, lambda *a: 3, broken):
            with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
                self.prepare(session=kind)
            self.assertEqual(self.state(), before)
        self.assertTrue(self.prepare())  # a fresh explicit audit may reread

    def test_gate_refusal_and_exception_cannot_publish_private_text(self):
        def broken(): raise ValueError('synthetic_private')
        for current in (lambda: False, lambda: 1, broken):
            with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
                self.prepare(current=current)

    def test_copy_allocation_and_byte_budget_failure_refuses_all(self):
        self.peer('peer.sh')
        size = self.snapshots.lib.gdr_size()
        for fault, budget in ((1, 8*1024*1024), (0, size), (0, size*2-1)):
            self.snapshots.lib.gdr_test_fault(fault)
            with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
                self.prepare(snapshot_budget=budget)
        self.snapshots.lib.gdr_test_fault(0)
        self.assertEqual(len(self.prepare(snapshot_budget=size*2, pair_budget=1, pronunciation_budget=1).views), 2)

    def test_input_and_record_failures_never_publish_partial_views(self):
        for raw in (b'{', b'{}\0', b'x'*8193):
            self.setUp(); self.peer('peer.sh')
            path = self.hcls.store/'peer.sh.json'; path.write_bytes(raw); path.chmod(0o600)
            before = self.state()
            with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
                self.prepare()
            self.assertEqual(self.state(), before)

    def test_original_directory_record_and_target_changes_during_finish_refuse(self):
        for mutation in ('tail', 'shadow', 'added', 'metadata', 'record', 'target_record', 'remove_record'):
            self.setUp(); peer = self.peer('peer.sh')
            record = self.record_for('peer.sh'); target = self.record_for(self.name)
            original = self.directory.snapshots.inspect
            def inspect(*args, **kwargs):
                result = original(*args, **kwargs)
                if mutation == 'tail': peer.write_bytes(peer.read_bytes()+b'# changed\n')
                elif mutation == 'shadow': self.peer('peer.sh', b'# new shadow\n', temporary=True)
                elif mutation == 'added': self.peer('new.sh')
                elif mutation == 'metadata': self.meta.write_text('peer.sh|2\n'); self.meta.chmod(0o600)
                elif mutation == 'record': record.write_bytes(b'{}')
                else: target.write_bytes(b'{}')
                return result
            self.directory.snapshots.inspect = inspect
            try:
                with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
                    self.prepare('remove' if mutation == 'remove_record' else 'upload',
                                 pair_budget=1, pronunciation_budget=1)
            finally:
                self.directory.snapshots.inspect = original
            self.assertFalse((self.persistent/self.name).exists())

    def test_reentrant_request_poisoning_even_if_caller_swallows_refusal(self):
        def kind(*args):
            with self.assertRaisesRegex(Invalid, 'directory_review_unavailable'):
                self.prepare()
            return 2
        with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
            self.prepare(session=kind)

    def test_exact_output_limit_and_one_byte_short_after_real_collection(self):
        raw = '# 小爱通道唤醒词: "小明小明" OR 测试甲\nexit 2\n'.encode()
        result = self.prepare(content=raw)
        total = len(result.report)+sum(map(len, result.views))
        self.assertEqual(self.prepare(content=raw, output_budget=total), result)
        with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
            self.prepare(content=raw, output_budget=total-1)

    def test_native_failure_atomic_summary_and_reentrant_preparation(self):
        for mode in (1, 2, 3, 4):
            self.lib.ddr_test_fault(mode)
            # C fault runner uses valid original callbacks, no Python review.
            self.assertEqual(self.lib.ddr_test_attempt(), 0)

    def test_normal_and_sanitized_directory_lifecycle(self):
        for runner in self.directory_runners:
            self.setUp()
            env = dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1')
            run = subprocess.run([str(runner), str(self.script_path)], capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.native_outputs.append(dict(runner=runner.name, stdout=run.stdout, stderr=run.stderr))
            self.assertIn('directory preparations=80', run.stdout)

    def test_fixture_guard_and_native_fd_stability(self):
        before = len(os.listdir('/proc/self/fd'))
        for _ in range(6):
            self.prepare(content=b'# LX06-LOCAL-CHANNEL: target\nexit 2\n')
            with self.assertRaises(Invalid): self.prepare(current=lambda: False)
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)
        flags = [f for f in self.command if f != '-DLX06_DIRECTORY_DECLARATION_REVIEW_FIXTURE']
        run = subprocess.run([*flags, '-fsyntax-only'], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'directory declaration review is fixture-only', run.stderr)

    def test_full_logical_directory_capacity_and_last_peer_are_not_truncated(self):
        for n in range(31):
            self.peer('peer%02d.sh' % n,
                ('# LX06-LOCAL-CHANNEL: value%02d\nexit 2\n' % n).encode())
        result = self.prepare(content=b'# LX06-LOCAL-CHANNEL: target\nexit 2\n', pair_budget=1)
        self.assertEqual(len(result.views), 32)
        self.assertEqual(json.loads(result.views[30])['channel']['local'], 'value30')
        self.assertEqual(self.lib.uh_header_parse_count(), 32)
        self.peer('overflow.sh', b'# ordinary\nexit 2\n')
        with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
            self.prepare(content=b'# LX06-LOCAL-CHANNEL: target\nexit 2\n')

    def test_snapshot_aggregate_ceiling_can_reject_before_directory_count(self):
        apps = ['app'+chr(97+i) for i in range(16)]
        raw = ('# LX06-PHONE-APPS: '+','.join(apps)+'\n'+
            ''.join('# LX06-EXIT-%s: bye%s\n' % (a.upper(), a) for a in apps)+'exit 2\n').encode()
        for n in range(3): self.peer('multi%d.sh' % n, raw)
        with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
            self.prepare(content=b'# ordinary\nexit 2\n')
        self.assertFalse((self.persistent/self.name).exists())

    def test_missing_metadata_member_and_unsafe_peer_never_become_empty_review(self):
        self.meta.write_text('missing.sh|1\n'); self.meta.chmod(0o600)
        with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
            self.prepare('remove')
        self.meta.unlink()
        path = self.persistent/'unsafe.sh'; path.symlink_to(self.script_path)
        with self.assertRaisesRegex(Invalid, '^directory_review_refused$'):
            self.prepare('remove')

    def test_result_owns_bytes_after_sources_change_and_next_request(self):
        raw = b'# LX06-LOCAL-CHANNEL: original\nexit 2\n'
        result = self.prepare(content=raw)
        expected = result.report, result.views
        self.peer('later.sh', b'# LX06-LOCAL-CHANNEL: later\nexit 2\n')
        self.prepare('remove')
        self.assertEqual((result.report, result.views), expected)
        self.assertEqual(json.loads(result.views[0])['channel']['local'], 'original')

    def test_bad_inputs_do_not_enter_native_parser(self):
        for operation, script, content in [('save', 'x.sh', b'abc'),
                ('upload', 'x.sh', b''), ('upload', 'x.sh', 'abc'),
                ('remove', 'x.sh', b'abc'), ('remove', 'x\0.sh', None)]:
            with self.assertRaisesRegex(Invalid, '^directory_review_input$'):
                self.directory.prepare(operation, script, content, session=self.kind, current=lambda: True)
        self.assertEqual(self.lib.uh_header_parse_count(), 0)


if __name__ == '__main__': unittest.main()
