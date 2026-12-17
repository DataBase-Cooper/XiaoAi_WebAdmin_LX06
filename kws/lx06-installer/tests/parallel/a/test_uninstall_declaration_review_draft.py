"""Complete native declarations within the original full HTTP uninstall chain."""
import ctypes as C
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_extension_uninstall_wake_draft as prior
import test_declaration_snapshot_review_draft as snapshot
from uninstall_declaration_review_draft import UninstallDeclarationReview
from settings_draft import Invalid

DRAFT = prior.DRAFT
OWNER = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_char_p)


class UninstallDeclarationReviewTest(prior.ExtensionUninstallWake):
    build = classmethod(prior.ExtensionUninstallWake.build.__func__)
    run_patch = classmethod(prior.ExtensionUninstallWake.run_patch.__func__)
    for _name in ('seed', 'state', 'attach', 'value', 'wire', 'attempt', 'peer', 'policy',
                  'init', 'fresh', 'receipt', 'events', 'assert_released', 'write_record'):
        locals()[_name] = getattr(prior.ExtensionUninstallWake, _name)

    @classmethod
    def setUpClass(cls):
        prior.ExtensionUninstallWake.setUpClass.__func__(cls)
        old = cls.http_lib
        driver = cls.work/'extension-uninstall-driver.generated.h'
        driver.write_text(cls.preparer.once(driver.read_text(),
            '    int rc=uc_review(scope,op,name,data,size,ctx);',
            '    int rc=uc_review(scope,op,name,data,size,ctx);\n'
            '    if(!rc) rc=udn_test_review(scope,op,name);'))
        spec = importlib.util.spec_from_file_location('uninstall_declaration_prepare',
            DRAFT/'prepare-uninstall-declaration-review.py')
        cls.complete_preparer = importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.complete_preparer)
        cls.complete_composition = cls.complete_preparer.prepare(Path(cls.wake_composition['wrapper']),cls.work)
        cls.flags += cls.complete_composition['flags']
        wrapper = Path(cls.complete_composition['wrapper'])
        # The independent original suite owns its complete legacy matrix.
        # Keep its driver/functions, run only the dedicated native cases here.
        driver.write_text('#ifdef UNINSTALL_BINDING_HTTP_RUNNER\n#define main udn_legacy_main\n#endif\n'+
                          driver.read_text()+'\n#ifdef UNINSTALL_BINDING_HTTP_RUNNER\n#undef main\n#endif\n')
        wrapper.write_text('static int udn_test_review(void *,int,const char *);\n'
            '#ifdef UNINSTALL_BINDING_HTTP_RUNNER\n'
            'static void udn_native_cases(const char *,const char *,const char *);\n#endif\n'+wrapper.read_text()+
            '\n#include "uninstall-declaration-review.inc"\n#include "test-uninstall-declaration-review.c"\n')
        cls.flags += ['-DLX06_UNINSTALL_DECLARATION_REVIEW_FIXTURE']
        cls.sources[1] = str(wrapper)
        cls.build('uninstall-declaration.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.http_library = cls.work/'uninstall-declaration.so'
        cls.http_lib = C.CDLL(str(cls.library))
        for name, function in old.__dict__.items():
            if isinstance(function, C._CFuncPtr):
                target = getattr(cls.http_lib, name)
                target.argtypes, target.restype = function.argtypes, function.restype
        cls.http_lib.udn_test_config.argtypes = [OWNER]
        cls.http_lib.udn_test_size.argtypes = [C.c_int]
        cls.http_lib.udn_test_size.restype = C.c_size_t
        cls.http_lib.uc_first_init(); cls.addClassCleanup(cls.http_lib.http_init)
        snapshot.DeclarationSnapshotReview.setUpClass()
        cls.addClassCleanup(snapshot.DeclarationSnapshotReview.doClassCleanups)
        cls.snapshots = snapshot.DeclarationSnapshotReview
        # Exact original loan layout; remove only the pinned upload API block.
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
        for i, name in enumerate(('decl_test_cfg_size', 'decl_test_table_size')):
            fn = getattr(cls.snapshots.lib, name); fn.restype = C.c_size_t
            if fn() != cls.http_lib.udn_test_size(i): raise AssertionError('native sizeof drift')
        cls.methods = []; cls.native_outputs = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_UNINSTALL_DECLARATION_REPORT')
        if report:
            dest = Path(report).parent/'materialized'; sources = {}
            for label, root in [('uninstall', cls.work), ('snapshot', cls.snapshots.work)]:
                for p in root.rglob('*'):
                    if p.is_file() and p.suffix in ('.c', '.h', '.inc', '.patch'):
                        name = str(Path(label)/p.relative_to(root)); out = dest/name
                        out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(p.read_bytes())
                        sources[name] = hashlib.sha256(p.read_bytes()).hexdigest()
            Path(report).write_text(json.dumps(dict(methods=cls.methods, commands=cls.extension_commands,
                generated_sources_sha256=sources, fixture_only=True, integrated=False,
                native=cls.native_outputs,
                artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                    [cls.library,*[cls.work/r['name'] for r in cls.native_outputs]]}), indent=2)+'\n')

    def setUp(self):
        # Same original full HTTP/wake/record/scripts/metadata chain.
        super().setUp()
        self.lib.rks_test_fault(0, 0); self.lib.rks_test_late(0); self.lib.rkt_test_config(0)
        self.lib.rku_test_config(0)
        self.snapshots.lib.gdr_test_fault(0)
        self.valid = True; self.inspections = []; self.refused = []; self.actions = {}
        self.session_calls = []; self.kind = 0
        self.options = dict(pair_budget=1, pronunciation_budget=1)
        self.reviewer = UninstallDeclarationReview(self.library, self.snapshots.copy_owner,
                                                   lambda: self.valid, self.session)
        self.addCleanup(self.reviewer.close)
        def review(scope, name):
            try:
                action = self.actions.get('before')
                if action: action()
                result = self.reviewer.review(scope, name, **self.options)
                self.inspections.append(result)
                action = self.actions.get('after')
                if action: action()
                return 0 if json.loads(result.report)['saveable'] else -1
            except Invalid as error:
                self.refused.append(str(error)); return -1
            except BaseException as error:
                self.errors.append(error); return -1
        self.callback = OWNER(review); self.lib.udn_test_config(self.callback)
        self.addCleanup(self.lib.udn_test_config, OWNER())

    def session(self, name, app):
        self.session_calls.append((name, app))
        action = self.actions.get('session')
        if action: action()
        return self.kind

    def tearDown(self):
        self.methods.append(self.id())
        self.reviewer.close()
        self.assertEqual(self.lib.uninstall_declaration_current(), -1)
        self.assertFalse(self.errors, self.errors)

    def reports(self): return [json.loads(r.report) for r in self.inspections]

    def test_survivors_complete_multi_app_channels_and_records_preserved(self):
        self.peer(name='multi.sh', raw=('# LX06-PHONE-APPS: first,last\n'
            '# LX06-FIRST-CTL: pause => pause\n# LX06-LAST-CTL: play{query} => play query={query}\n'
            '# LX06-LOCAL-CHANNEL: play{query}\nexit 2\n').encode())
        self.peer(name='channels.sh', raw=b'# LX06-LOCAL-CHANNEL: other\nexit 2\n')
        self.meta.write_text('multi.sh|3\nchannels.sh|2\nuninstall.sh|1\n')
        record = self.policy(name='multi.sh', raw=json.dumps(dict(opaque='synthetic_private',
            lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL':''}))).encode())
        before = [(p, p.read_bytes(), p.stat().st_ino) for p in (self.persistent/'multi.sh', record)]
        self.assertEqual(self.attempt(), 200)
        self.assertEqual(len(self.inspections), 6)
        for result in self.inspections:
            report = json.loads(result.report)
            self.assertEqual(len(report['sources']), 3)
            self.assertFalse(report['runtime_authorized'])
            self.assertNotIn(b'synthetic_private', result.report+b''.join(result.views))
            self.assertEqual([s['script'] for s in report['sources']], ['0','0','1'])
            self.assertEqual(json.loads(result.views[0])['channel']['local'], '')
        for p, raw, inode in before: self.assertEqual((p.read_bytes(), p.stat().st_ino), (raw, inode))
        self.reviewer.close(); self.assertTrue(self.inspections[0].report)

    def test_last_script_empty_audit_and_invalid_target_not_restored(self):
        self.peer(name=self.name, raw=b'# malformed target \xff\nexit 2\n')
        self.assertEqual(self.attempt(), 200)
        self.assertEqual(len(self.inspections), 6)
        self.assertTrue(all(r['sources'] == [] for r in self.reports()))

    def test_protected_expression_in_last_peer_blocks_first_file_delete(self):
        self.peer(name='first.sh', raw=b'# LX06-LOCAL-CHANNEL: other\nexit 2\n')
        self.peer(name='last.sh', raw='# 小爱通道唤醒词: "小爱同学" OR 测试甲\nexit 2\n'.encode())
        before = self.record.read_bytes(), self.binding.read_bytes(), self.meta.read_bytes()
        self.assertEqual(self.attempt(), 503)
        self.assertEqual(self.state(), (True, True, True, True))
        self.assertEqual((self.record.read_bytes(), self.binding.read_bytes(), self.meta.read_bytes()), before)
        self.assertFalse(self.reports()[0]['saveable'])

    def test_budget_allocation_nonliteral_and_bad_session_refuse(self):
        self.peer(name='peer.sh', raw=b'# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: pause => pause\nexit 2\n')
        for mode in ('budget', 'allocation', 'current', 'session'):
            with self.subTest(mode=mode):
                self.fresh(); self.reviewer.close()
                self.peer(name='peer.sh', raw=b'# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: pause => pause\nexit 2\n')
                self.reviewer = UninstallDeclarationReview(self.library, self.snapshots.copy_owner,
                    (lambda: 1) if mode=='current' else (lambda: self.valid), self.session,
                    snapshot_budget=0 if mode=='budget' else 8*1024*1024)
                self.kind = True if mode=='session' else 0
                self.snapshots.lib.gdr_test_fault(int(mode=='allocation'))
                self.assertEqual(self.attempt(), 503)
                self.assertEqual(self.state(), (True, True, True, True))

    def test_source_and_lease_revocation_after_report_block_original_delete(self):
        peer = self.peer()
        for mode in ('peer', 'record', 'lease', 'cancel'):
            with self.subTest(mode=mode):
                self.fresh(); self.valid = True
                peer = self.peer()
                self.actions.clear()
                self.reviewer.close()
                self.reviewer = UninstallDeclarationReview(self.library, self.snapshots.copy_owner,
                                                           lambda: self.valid, self.session)
                def change():
                    if mode=='peer': peer.write_bytes(peer.read_bytes()+b'# change\n')
                    elif mode=='record': self.policy(raw=b'{"opaque":"changed"}')
                    elif mode=='lease': self.lib.rkn_test_config(1)
                    else: self.lib.udn_test_cancel()
                self.actions['after'] = change
                self.assertEqual(self.attempt(), 503)
                self.assertEqual(self.state(), (True, True, True, True))
                self.lib.rkn_test_config(0)

    def test_wrong_scope_and_late_reuse_have_no_authority(self):
        with self.assertRaises(Invalid): self.reviewer.review(None, self.name.encode())
        self.assertEqual(self.state(), (True, True, True, True))

    def test_complete_tail_candidates_survive_every_original_phase(self):
        self.peer(raw=self.snapshots.declaration.header().encode()+b'exit 2\n')
        self.assertEqual(self.attempt(), 200)
        self.assertEqual(len(self.inspections), 6)
        for report in self.reports():
            self.assertEqual(report['sources'][0]['declared_counts'], [280,280,224,292])
            self.assertFalse(report['sources'][0]['policy_projected'])

    def test_exact_snapshot_and_output_budget_are_whole_audit_limits(self):
        self.peer(raw=b'# LX06-LOCAL-CHANNEL: one\nexit 2\n')
        self.reviewer.budget = self.snapshots.lib.gdr_size()
        self.assertEqual(self.attempt(), 200)
        needed = len(self.inspections[0].report)+sum(map(len,self.inspections[0].views))
        for delta, status in ((0,200),(-1,503)):
            self.fresh(); self.options['output_budget'] = needed+delta
            self.peer(raw=b'# LX06-LOCAL-CHANNEL: one\nexit 2\n')
            self.assertEqual(self.attempt(),status)
        self.fresh(); self.reviewer.close()
        self.peer(raw=b'# LX06-LOCAL-CHANNEL: one\nexit 2\n')
        self.reviewer = UninstallDeclarationReview(self.library,self.snapshots.copy_owner,
            lambda: True,self.session,snapshot_budget=self.snapshots.lib.gdr_size()-1)
        self.assertEqual(self.attempt(),503)
        self.assertEqual(self.state(),(True,True,True,True))

    def test_reentrant_session_ignored_error_still_poisoned(self):
        self.peer(raw=b'# LX06-PHONE-APPS: demo\n# LX06-DEMO-CTL: pause => pause\nexit 2\n')
        def reenter():
            try: self.reviewer.review(None,self.name.encode())
            except Invalid: pass
        self.actions['session'] = reenter
        self.assertEqual(self.attempt(),503)
        self.assertEqual(self.inspections,[])
        self.assertEqual(self.state(),(True,True,True,True))

    def test_8192_surviving_record_preserved_8193_refused(self):
        self.peer()
        for size,status in ((8192,200),(8193,503)):
            self.fresh()
            self.peer()
            record = self.policy(raw=b'{"opaque":"'+b'x'*(size-13)+b'"}')
            before = record.read_bytes(),record.stat().st_ino
            self.assertEqual(len(before[0]),size)
            self.assertEqual(self.attempt(),status)
            self.assertEqual((record.read_bytes(),record.stat().st_ino),before)

    def test_native_plain_and_sanitized_full_http_chain(self):
        outputs = []
        for name,flags in [('uninstall-declaration-normal',[]),('uninstall-declaration-sanitized',
                ['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])]:
            self.build(name,['-DUNINSTALL_BINDING_HTTP_RUNNER',*flags])
            # Original runner owns these two direct private TMP children.
            for leaf in ('http-wake','http-locks'):
                path = self.backup/leaf
                if path.exists():
                    for child in path.iterdir(): child.unlink()
                    path.rmdir()
            env = dict(os.environ,ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
            run = subprocess.run([str(self.work/name)],capture_output=True,text=True,env=env,timeout=120)
            outputs.append(dict(name=name,rc=run.returncode,stdout=run.stdout,stderr=run.stderr))
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn('uninstall_declaration cycles=20',run.stdout)
            self.assertIn('fd_stable=1',run.stdout)
        type(self).native_outputs = outputs

    def test_fixture_guard_required(self):
        flags = [f for f in self.flags if f != '-DLX06_UNINSTALL_DECLARATION_REVIEW_FIXTURE']
        result = subprocess.run([*flags, *self.sources, '-shared', '-fPIC', '-o', str(self.work/'forbidden-udn.so')],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('uninstall declaration review is fixture-only', result.stderr)


def load_tests(loader, tests, pattern):
    # Inherited suites have independent reports; run only this entry's cases.
    return unittest.TestSuite(UninstallDeclarationReviewTest(name) for name in
        sorted(UninstallDeclarationReviewTest.__dict__) if name.startswith('test_'))


if __name__ == '__main__': unittest.main()
