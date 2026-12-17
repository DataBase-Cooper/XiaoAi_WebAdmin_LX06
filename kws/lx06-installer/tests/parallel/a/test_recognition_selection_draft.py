"""Same recognition save/preview over retained two roots and original appmeta."""
import ctypes as C
import fcntl
import json
import os
import shutil
import subprocess
import unittest

import test_recognition_catalog_draft as prior
import selection_catalog_draft as selector
import recognition_selection_draft as api
from recognition_transaction_draft import Resolve, Ready
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionSelection(unittest.TestCase):
    build = prior.RecognitionCatalog.__dict__['build']
    run_patch = prior.RecognitionCatalog.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        prior.RecognitionCatalog.setUpClass.__func__(cls)
        selector.write_appmeta_adapter(prior.prior.ROOT / 'kws/lx06-installer/hooks/webd/webd.c',
                                       cls.work / 'selection-appmeta.generated.h')
        with cls.wrapper.open('a') as out:
            out.write('#include "ctl-selection.inc"\n#include "recognition-selection.inc"\n'
                      '#include "test-recognition-selection.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_SELECTION_FIXTURE', '-I' + str(cls.work)]
        cls.build('recognition-selection.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work / 'recognition-selection.so'
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int] * 3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.selection_runners = []
        for name, extra in [('selection-owner-runner', []), ('selection-owner-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DREC_SELECTION_RUNNER', *extra])
            cls.selection_runners.append(cls.work / name)

    def setUp(self):
        self.lib.rr_config(1, 0, 0); self.lib.wo_fault(0); self.lib.ro_fault(0)
        self.lib.rc_io_fault(b'', 0)
        self.base = self.work / 'selected-case'
        if self.base.exists():
            shutil.rmtree(self.base)  # private class-owned temporary child
        self.base.mkdir(mode=0o700)
        self.persistent, self.uploads, self.metadata = [self.base / n for n in ('persistent', 'uploads', 'metadata')]
        for path in (self.persistent, self.uploads, self.metadata): path.mkdir(mode=0o700)
        for record in self.store.glob('*.json'): record.unlink()
        self.meta = self.metadata / '.appmeta'
        self.script = self.peer(self.uploads, 'target.sh')
        self.record = self.store / 'target.sh.json'
        self.session = self.new_session(); self.session.load(); self.audits = 0

    def new_session(self):
        session = api.SelectedRecognitionTransaction(self.library, self.persistent, self.uploads,
            self.metadata, 'target.sh', field='fixture_rec', app=None,
            resolve=Resolve(('ro_resolve', self.lib)), ready=Ready(('ro_ready', self.lib)))
        self.addCleanup(session.close)
        return session

    def peer(self, root, name='peer.sh', raw=None):
        path = root / name
        path.write_bytes(raw if raw is not None else '# LX06-LOCAL-CHANNEL: 播放{query}\nexit 2\n'.encode())
        path.chmod(0o600)
        return path

    def policy(self, policy=None, name='peer.sh', **extra):
        if policy is not None:
            extra['fixture_rec'] = json.dumps(policy, ensure_ascii=False, separators=(',', ':'))
        path = self.store / (name + '.json')
        path.write_text(json.dumps(extra, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        path.chmod(0o600)
        return path

    def audit(self, candidate):
        self.audits += 1
        self.assertNotIn('fixture_private', json.dumps(candidate))
        with (self.store / '.lock').open('rb') as lock:
            with self.assertRaises(BlockingIOError): fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True

    def edit(self, changes=None, **kwargs):
        return self.session.edit_recognition(changes or {}, kwargs.pop('audit', self.audit), **kwargs)

    def refused(self, result, rc=-3):
        self.assertEqual(result['rc'], rc)
        self.assertIsNone(result['ctl']); self.assertIsNone(result['recognition'])
        self.assertFalse(list(self.store.glob('.target.sh.*.new')))
        self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))

    def meta_write(self, raw):
        self.meta.write_bytes(raw); self.meta.chmod(0o600)

    def test_upload_zero_app_noop_preview_save_and_peer_preservation(self):
        p = self.peer(self.persistent); before = p.read_bytes()
        self.assertEqual(self.edit()['rc'], 0); self.assertFalse(self.record.exists())
        self.assertEqual(self.edit({'local.mode': 'off'}, preview=True)['rc'], 0)
        self.assertFalse(self.record.exists())
        self.assertEqual(self.edit({'local.mode': 'off'})['recognition']['effective']['dispatch'], 'direct')
        self.assertEqual(p.read_bytes(), before)
        self.assertFalse((self.store / 'peer.sh.json').exists())
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_persistent_wins_and_invalid_shadow_is_not_a_second_effective_script(self):
        bad = b'# broken \xff\nexit 2\n'
        self.peer(self.uploads, raw=bad); p = self.peer(self.persistent)
        self.assertEqual(self.edit()['rc'], 0)
        p.write_bytes(bad); self.refused(self.edit({'local.mode': 'off'}))
        self.assertFalse(self.record.exists())

    def test_appmeta_order_ghosts_duplicates_and_unregistered_union(self):
        self.peer(self.uploads, 'z.sh'); self.peer(self.persistent, 'b.sh'); self.peer(self.uploads, 'a.sh')
        self.meta_write(b'z.sh|9\nghost.sh|8\nz.sh|7\n../bad|5\nb.sh|2\n')
        names = []
        def inspect(candidate):
            self.audit(candidate)
            lease = self.session.acquire_catalog()
            try:
                self.assertTrue(lease.current())
                names.extend(name for name, _ in lease.public_views())
            finally: lease.release()
            return True
        self.assertEqual(self.edit(audit=inspect)['rc'], 0)
        self.assertEqual(names, ['z.sh', 'b.sh', 'a.sh'])

    def test_selected_last_app_uses_saved_record_and_all_apps_are_checked(self):
        self.peer(self.persistent, raw=('# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n'
            '# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n').encode())
        p = self.policy(dict(recognition=dict(regex_enabled=False)), opaque='fixture_private')
        before = p.read_bytes(); self.refused(self.edit({'local.mode': 'off'}))
        self.assertEqual(self.audits, 0); self.assertEqual(p.read_bytes(), before)
        self.policy(dict(recognition=dict(regex_enabled=True)), opaque='fixture_private')
        self.assertEqual(self.edit()['rc'], 0)

    def test_full_selected_header_beyond_old_prefix_is_not_skipped(self):
        self.peer(self.persistent, raw=(b'# padding\n' * 1000 +
            '# LX06-PHONE-APPS: late\n# LX06-LATE-CTL: 播放{query} => play value={query}\nexit 2\n'.encode()))
        self.policy(dict(recognition=dict(regex_enabled=False)))
        self.refused(self.edit({'local.mode': 'off'}, preview=True))
        self.assertFalse(self.record.exists())
        self.policy(dict(recognition=dict(regex_enabled=True)))
        self.assertEqual(self.edit()['rc'], 0)

    def test_target_priority_change_requires_new_selected_session(self):
        self.peer(self.persistent, 'target.sh')
        self.refused(self.edit({'local.mode': 'off'}))
        self.assertFalse(self.record.exists())
        self.session.close(); self.session = self.new_session(); self.session.load()
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)

    def test_peer_priority_change_in_external_audit_refuses(self):
        self.peer(self.uploads)
        def mutate(candidate):
            self.audit(candidate); self.peer(self.persistent); return True
        self.refused(self.edit({'local.mode': 'off'}, audit=mutate))
        self.assertFalse(self.record.exists())

    def test_shadow_body_not_effective_but_directory_members_remain_dependencies(self):
        shadow = self.peer(self.uploads); self.peer(self.persistent)
        def body(candidate):
            self.audit(candidate); shadow.write_bytes(b'# invalid \xff\n'); return True
        self.assertEqual(self.edit({'local.mode': 'off'}, audit=body)['rc'], 0)
        before = self.record.read_bytes()
        def remove(candidate):
            self.audit(candidate); shadow.unlink(); return True
        self.refused(self.edit({'local.mode': 'regex'}, audit=remove))
        self.assertEqual(self.record.read_bytes(), before)

    def test_peer_record_missing_and_explicit_empty_are_distinct_in_both_directions(self):
        self.peer(self.persistent)
        def create(candidate):
            self.audit(candidate); self.policy(); return True
        self.refused(self.edit({'local.mode': 'off'}, audit=create))
        def remove(candidate):
            self.audit(candidate); (self.store / 'peer.sh.json').unlink(); return True
        self.refused(self.edit({'local.mode': 'off'}, audit=remove))
        self.assertFalse(self.record.exists())

    def test_metadata_changes_same_bytes_replacement_and_missing_state_refuse(self):
        for kind in ('missing', 'body', 'replace'):
            self.meta.unlink(missing_ok=True)
            if kind != 'missing': self.meta_write(b'target.sh|1\n')
            def mutate(candidate):
                self.audit(candidate)
                if kind == 'replace':
                    p = self.metadata / '.new'; p.write_bytes(self.meta.read_bytes()); p.chmod(0o600); p.replace(self.meta)
                else: self.meta_write(b'target.sh|2\n')
                return True
            with self.subTest(kind=kind):
                self.refused(self.edit({'local.mode': 'off'}, audit=mutate))
                self.assertFalse(self.record.exists())

    def test_missing_root_can_be_used_but_creation_during_audit_refuses(self):
        self.session.close(); self.persistent.rmdir(); self.session = self.new_session(); self.session.load()
        self.assertEqual(self.edit()['rc'], 0)
        def create(candidate):
            self.audit(candidate); self.persistent.mkdir(mode=0o700); return True
        self.refused(self.edit({'local.mode': 'off'}, audit=create))
        self.assertFalse(self.record.exists())

    def test_independent_metadata_ancestor_replaced_during_audit_refuses(self):
        self.session.close()
        parent = self.base / 'metadata-parent'; parent.mkdir(mode=0o700)
        self.metadata.rename(parent / 'metadata'); self.metadata = parent / 'metadata'
        self.meta = self.metadata / '.appmeta'; self.meta_write(b'target.sh|1\n')
        self.session = self.new_session(); self.session.load()
        def replace(candidate):
            self.audit(candidate); retired = parent.with_name('metadata-retired')
            parent.rename(retired); shutil.copytree(retired, parent); return True
        self.refused(self.edit({'local.mode': 'off'}, audit=replace))
        self.assertFalse(self.record.exists())

    def test_final_gate_rechecks_selection_and_model_owner(self):
        p = self.peer(self.persistent)
        for kind in ('metadata', 'model'):
            self.policy(prior.RecognitionCatalog.model_policy())
            self.lib.rr_config(1, 0, 0); calls = 0
            def gate():
                nonlocal calls
                calls += 1
                if calls == 2:
                    if kind == 'metadata': self.meta_write(b'peer.sh|2\n')
                    else: self.lib.rr_config(0, 0, 0)
                return True
            with self.subTest(kind=kind):
                self.refused(self.edit({'local.mode': 'off'}, gate=gate))
                self.assertFalse(self.record.exists()); self.assertTrue(p.exists())

    def test_post_temp_fsync_selection_record_and_metadata_changes_refuse(self):
        peer = self.peer(self.persistent)
        for path, mode in ((peer, 1), (self.store / 'peer.sh.json', 2), (self.meta, 2)):
            self.lib.rc_io_fault(os.fsencode(path), mode)
            with self.subTest(path=path.name):
                self.refused(self.edit({'local.mode': 'off'})); self.assertFalse(self.record.exists())
            self.lib.rc_io_fault(b'', 0)

    def test_target_model_callback_cannot_invalidate_selection_after_first_final_check(self):
        self.peer(self.persistent)
        self.policy(prior.RecognitionCatalog.model_policy(), name='target.sh')
        self.session.load(); before = self.record.read_bytes(); phase = calls = 0
        def resolve(ctx, scope, connection, override, out):
            C.memmove(out, b'Valid prompt\0', 13)
            if phase: self.meta_write(b'peer.sh|9\n')
            return 0
        def gate():
            nonlocal phase, calls
            calls += 1
            if calls == 2: phase = 1
            return True
        self.session._resolve = Resolve(resolve)
        self.refused(self.edit(gate=gate)); self.assertEqual(self.record.read_bytes(), before)

    def test_aggregate_budget_includes_target_and_only_selected_bytes(self):
        def body(n): return b'exit 2\n' + b'#' * (n - 7)
        self.peer(self.persistent, 'first.sh', body(1024 * 1024))
        self.peer(self.uploads, 'first.sh', b'x' * (1024 * 1024 + 1))  # shadow body not read
        last = 2 * 1024 * 1024 - self.script.stat().st_size - 1024 * 1024
        self.peer(self.uploads, 'last.sh', body(last))
        self.assertEqual(self.edit()['rc'], 0)
        self.peer(self.uploads, 'last.sh', body(last + 1))
        self.refused(self.edit({'local.mode': 'off'})); self.assertFalse(self.record.exists())

    def test_union_32_names_and_33rd_rejected_without_partial_audit(self):
        for i in range(31): self.peer(self.persistent if i % 2 else self.uploads, f'p{i:02}.sh')
        self.assertEqual(self.edit()['rc'], 0); audits = self.audits
        self.peer(self.persistent, 'p31.sh')
        self.refused(self.edit({'local.mode': 'off'})); self.assertEqual(self.audits, audits)

    def test_ctl_edit_restore_share_same_candidate_and_selected_audit(self):
        self.peer(self.persistent)
        request = dict(action='ctl-save', body=dict(version=1, values={'LX06-LOCAL-CHANNEL': ''}))
        out = self.edit({'local.mode': 'off'}, ctl=request)
        self.assertEqual(out['rc'], 0); self.assertEqual(out['recognition']['effective']['dispatch'], 'direct')
        before = self.record.read_bytes()
        restore = dict(action='ctl-restore', body=dict(version=1, keys=['LX06-LOCAL-CHANNEL']))
        self.assertEqual(self.edit({'local.mode': 'regex'}, ctl=restore, preview=True)['rc'], 0)
        self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual(self.edit({'local.mode': 'regex'}, ctl=restore)['rc'], 0)

    def test_failure_uncertainty_old_page_and_competing_lock_keep_original_rules(self):
        self.peer(self.persistent)
        for fault in (1, 3):
            self.lib.wo_fault(fault); self.refused(self.edit({'local.mode': 'off'}), -1)
            self.assertFalse(self.record.exists())
        self.lib.wo_fault(2); self.refused(self.edit({'local.mode': 'off'}), 1)
        self.lib.wo_fault(0); self.refused(self.edit(), -2)
        self.session.load(); other = self.new_session(); other.load()
        self.assertEqual(self.edit({'local.mode': 'regex'})['rc'], 0)
        self.refused(other.edit_recognition({}, self.audit), -2)
        self.session.load()
        with (self.store / '.lock').open('rb') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB); self.refused(self.edit(), -1)

    def test_bad_selection_constructor_and_old_writer_cannot_bypass_recognition(self):
        with self.assertRaisesRegex(Invalid, 'recognition_composed_entry_required'):
            self.session.write_observed({}, lambda _: True)
        self.session.close(); self.script.unlink(); self.script.symlink_to('/dev/null')
        before = len(os.listdir('/proc/self/fd'))
        for _ in range(20):
            with self.assertRaisesRegex(Invalid, 'selection_open_refused'): self.new_session()
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)

    def test_plain_and_sanitized_native_selection_cycles(self):
        self.session.close()
        for runner in self.selection_runners:
            for record in self.store.glob('*.json'): record.unlink()
            p = subprocess.run([str(runner), str(self.work)], capture_output=True, text=True,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:abort_on_error=1',
                     'UBSAN_OPTIONS': 'halt_on_error=1'}, timeout=180)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn('40 recognition selection cycles', p.stdout)
            print(p.stdout.strip(), flush=True)


if __name__ == '__main__': unittest.main()
