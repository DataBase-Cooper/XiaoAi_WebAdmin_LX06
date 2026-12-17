"""Complete anchored flat peer catalog in the original recognition save owner."""
import ctypes as C
import fcntl
import json
import os
import shutil
import subprocess
import unittest

import test_recognition_owner_draft as prior
import recognition_catalog_draft as api

DRAFT = prior.DRAFT


class RecognitionCatalog(unittest.TestCase):
    build = prior.RecognitionOwner.__dict__['build']
    run_patch = prior.RecognitionOwner.__dict__['run_patch']

    @classmethod
    def setUpClass(cls):
        prior.RecognitionOwner.setUpClass.__func__(cls)
        typed = DRAFT / 'rev13-typed-script.patch'
        if typed.is_file():
            # RecognitionOwner already built the pinned capacity -> rev12
            # parser. Apply its accepted typed full-script extension once;
            # the legacy upload patch targets the older scalar signatures.
            cls.run_patch(typed)
        else:
            # Same parser extension, applied after rev12's existing validator.
            # Only its context return changed; retain the entire parser algorithm.
            patch = (DRAFT / 'rev11-upload-parser.patch').read_bytes().replace(b'\r\n', b'\n')
            old = b'     return CFG_OK;\n }\n-int cfg_parse('
            if patch.count(old) != 1:
                raise AssertionError('original upload parser patch context drift')
            patch = patch.replace(old, b'     return cfg_expr_channels(c);\n }\n-int cfg_parse(')
            adapted = cls.work / 'catalog-upload-parser.patch'
            adapted.write_bytes(patch)
            cls.run_patch(adapted)
        with cls.wrapper.open('a') as out:
            out.write('\n#define calloc ro_calloc\n#define free ro_free\n'
                '#include "recognition-catalog.inc"\n#undef calloc\n#undef free\n'
                '#include "test-recognition-catalog.c"\n')
        cls.flags += ['-DLX06_REV11_UPLOAD_FIXTURE', '-DLX06_RECOGNITION_CATALOG_FIXTURE']
        cls.sources[-1] = str(DRAFT / 'test-recognition-catalog-io.c')
        cls.build('recognition-catalog.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work / 'recognition-catalog.so'
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int] * 3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.catalog_runners = []
        for name, extra in [('catalog-owner-runner', []), ('catalog-owner-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DREC_CATALOG_RUNNER', *extra])
            cls.catalog_runners.append(cls.work / name)

    def setUp(self):
        self.lib.rr_config(1, 0, 0)
        self.lib.wo_fault(0)
        self.lib.ro_fault(0)
        self.lib.rc_io_fault(b'', 0)
        self.managed = self.work / 'managed'
        if self.managed.exists():
            shutil.rmtree(self.managed)  # this class's private temporary child
        self.managed.mkdir(mode=0o700)
        for record in self.store.glob('*.json'):
            record.unlink()
        self.script = self.peer('target.sh')
        self.record = self.store / 'target.sh.json'
        self.session = self.new_session()
        self.addCleanup(self.session.close)
        self.session.load()
        self.audits = 0

    def new_session(self):
        return api.NativeRecognitionCatalogTransaction(self.library, self.managed, 'target.sh',
            field='fixture_rec', app=None, resolve=prior.api.Resolve(('ro_resolve', self.lib)),
            ready=prior.api.Ready(('ro_ready', self.lib)))

    def peer(self, name='peer.sh', raw=None):
        path = self.managed / name
        path.write_bytes(raw if raw is not None else
            '# LX06-LOCAL-CHANNEL: 播放{query}\n# 小爱通道唤醒词: 暂停\nexit 2\n'.encode())
        path.chmod(0o600)
        return path

    def policy(self, name='peer.sh', policy=None, **extra):
        path = self.store / (name + '.json')
        value = dict(extra)
        if policy is not None:
            value['fixture_rec'] = json.dumps(policy, ensure_ascii=False)
        path.write_text(json.dumps(value, ensure_ascii=False))
        path.chmod(0o600)
        return path

    def audit(self, candidate):
        self.audits += 1
        self.assertNotIn('fixture_private', json.dumps(candidate))
        with (self.store / '.lock').open('rb') as lock:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True

    def edit(self, changes=None, **kwargs):
        return self.session.edit_recognition(changes or {}, kwargs.pop('audit', self.audit), **kwargs)

    def refused(self, result, rc=-3):
        self.assertEqual(result['rc'], rc)
        self.assertIsNone(result['ctl'])
        self.assertIsNone(result['recognition'])
        self.assertFalse(list(self.store.glob('.target.sh.*.new')))
        self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))

    @staticmethod
    def model_policy():
        return dict(model_understanding=dict(enabled=True),
                    channels=dict(local=dict(mode='model', connection_id='example')))

    def test_missing_peer_record_noop_preview_and_save_preserve_peer(self):
        p = self.peer(); before = p.read_bytes()
        self.assertEqual(self.edit()['rc'], 0)
        self.assertFalse(self.record.exists())
        self.assertEqual(self.edit({'local.mode': 'off'}, preview=True)['rc'], 0)
        self.assertFalse(self.record.exists())
        out = self.edit({'local.mode': 'off'})
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'direct')
        self.assertEqual(p.read_bytes(), before)
        self.assertFalse((self.store / 'peer.sh.json').exists())
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_same_peer_overrides_are_used_and_never_rewritten(self):
        self.peer()
        p = self.policy(policy=dict(recognition=dict(regex_enabled=False)), opaque='fixture_private',
                        lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL': ''}))
        before, inode = p.read_bytes(), p.stat().st_ino
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        self.assertEqual((p.read_bytes(), p.stat().st_ino), (before, inode))
        p.write_bytes(before.replace(b'false', b'true'))
        self.assertEqual(self.edit()['rc'], 0)  # fresh catalog every transaction

    def test_last_app_invalid_under_saved_policy_refuses_whole_save(self):
        self.peer(raw=('# LX06-PHONE-APPS: first,last\n# LX06-FIRST-CTL: 暂停 => pause\n'
                       '# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n').encode())
        p = self.policy(policy=dict(recognition=dict(regex_enabled=False)))
        before = p.read_bytes()
        self.refused(self.edit({'local.mode': 'off'}))
        self.assertEqual(self.audits, 0)
        self.assertFalse(self.record.exists())
        self.assertEqual(p.read_bytes(), before)
        self.policy(policy=dict(recognition=dict(regex_enabled=True)))
        self.assertEqual(self.edit()['rc'], 0)

    def test_complete_header_beyond_8192_is_not_partially_admitted(self):
        p = self.peer(raw=(b'# padding\n' * 1000 +
            '# LX06-PHONE-APPS: last\n# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n'.encode()))
        self.policy(policy=dict(recognition=dict(regex_enabled=False)))
        self.assertGreater(p.stat().st_size, 8192)
        self.refused(self.edit())
        self.policy(policy=dict(recognition=dict(regex_enabled=True)))
        self.assertEqual(self.edit()['rc'], 0)

    def test_target_tail_and_preview_use_full_candidate_and_not_old_record(self):
        # The old loaded-owner prefix alone sees neither the later App nor its
        # CTL. The catalog audit must not bless that partial target projection.
        self.script.write_bytes(b'# padding\n' * 1000 +
            '# LX06-PHONE-APPS: late\n# LX06-LATE-CTL: 播放{query} => play value={query}\nexit 2\n'.encode())
        self.session.load()
        self.refused(self.edit({'regex_enabled': False}, preview=True))
        self.assertFalse(self.record.exists())
        self.refused(self.edit({'local.mode': 'off'}, preview=True))
        self.assertFalse(self.record.exists())
        self.refused(self.edit({'local.mode': 'off'}))
        self.assertFalse(self.record.exists())
        # A full body/long comments alone do not create a cfg discrepancy.
        self.script.write_bytes(b'# ordinary\n' + b'# padding\n' * 1000 + b'exit 2\n')
        self.session.load()
        self.assertEqual(self.edit({'local.mode': 'off'}, preview=True)['rc'], 0)

    def test_original_ctl_mapping_and_expression_checks_refuse(self):
        for raw in ('# LX06-PHONE-APPS: bad\n# LX06-BAD-CTL: 播放{query} => play value={missing}\n',
                    '# LX06-LOCAL-CHANNEL: (播放 OR )\n'):
            with self.subTest(raw=raw):
                self.peer(raw=(raw + 'exit 2\n').encode())
                self.refused(self.edit({'local.mode': 'off'}))
                self.assertFalse(self.record.exists())

    def test_missing_to_empty_and_empty_to_missing_peer_record_are_stale(self):
        self.peer()
        def create(candidate):
            self.audit(candidate); self.policy(); return True
        self.refused(self.edit({'local.mode': 'off'}, audit=create))
        def remove(candidate):
            self.audit(candidate); (self.store / 'peer.sh.json').unlink(); return True
        self.refused(self.edit({'local.mode': 'off'}, audit=remove))
        self.assertFalse(self.record.exists())

    def test_peer_body_same_bytes_reupload_and_name_changes_are_stale(self):
        for action in ('body', 'replace', 'add', 'remove'):
            with self.subTest(action=action):
                p = self.peer(); before = p.read_bytes()
                def mutate(candidate):
                    self.audit(candidate)
                    if action == 'body': p.write_bytes(before + b'# new body\n')
                    elif action == 'replace':
                        q = self.managed / '.replacement'; q.write_bytes(before); q.chmod(0o600); q.replace(p)
                    elif action == 'add': self.peer('added.sh')
                    else: p.unlink()
                    return True
                self.refused(self.edit({'local.mode': 'off'}, audit=mutate))
                (self.managed / 'added.sh').unlink(missing_ok=True)
                self.assertFalse(self.record.exists())

    def test_final_gate_cannot_change_peer_or_revoke_its_model_owner(self):
        p = self.peer()
        for mode in ('script', 'model'):
            self.policy(policy=self.model_policy())
            self.lib.rr_config(1, 0, 0); calls = 0
            def gate():
                nonlocal calls
                calls += 1
                if calls == 2:
                    if mode == 'script': p.write_bytes(p.read_bytes() + b'# changed\n')
                    else: self.lib.rr_config(0, 0, 0)
                return True
            with self.subTest(mode=mode):
                self.refused(self.edit({'local.mode': 'off'}, gate=gate))
                self.assertGreaterEqual(calls, 2)
                self.assertFalse(self.record.exists())

    def test_peer_model_resolution_mutation_does_not_publish_candidate(self):
        p = self.peer(); self.policy(policy=self.model_policy())
        calls = []
        def resolve(ctx, scope, connection, override, out):
            calls.append(scope)
            C.memmove(out, b'Valid prompt\0', 13)
            p.write_bytes(p.read_bytes() + b'# altered by resolver\n')
            return 0
        self.session._resolve = prior.api.Resolve(resolve)
        self.refused(self.edit({'local.mode': 'off'}))
        self.assertEqual(calls, [1])
        self.assertFalse(self.record.exists())

    def test_target_resolver_after_first_final_peer_check_cannot_invalidate_peer(self):
        p = self.peer()
        self.policy('target.sh', self.model_policy())
        self.session.load(); before = self.record.read_bytes()
        phase, calls = 0, 0
        def resolve(ctx, scope, connection, override, out):
            C.memmove(out, b'Valid prompt\0', 13)
            if phase:
                p.write_bytes(p.read_bytes() + b'# changed by target\n')
            return 0
        def gate():
            nonlocal phase, calls
            calls += 1
            if calls == 2: phase = 1
            return True
        self.session._resolve = prior.api.Resolve(resolve)
        self.refused(self.edit(gate=gate))
        self.assertEqual(self.record.read_bytes(), before)

    def test_peer_bad_complete_record_and_bad_header_never_admit_partial_catalog(self):
        p = self.peer(); record = self.store / 'peer.sh.json'
        for raw in (b'{"fixture_rec":"{}","fixture_rec":"{}"}', b'{"opaque":1}',
                    b'{"opaque":"ok"}\x00tail',
                    b'{"fixture_rec":"{\\"recognition\\":{\\"fixed_enabled\\":1}}"}'):
            with self.subTest(raw=raw):
                record.write_bytes(raw); record.chmod(0o600)
                self.refused(self.edit())
                self.assertFalse(self.record.exists())
        record.unlink()
        for header in (b'# padding\n' * 1000 + b'# broken \xff\n', b'#' * 65537 + b'\n'):
            with self.subTest(header_bytes=len(header)):
                p.write_bytes(header + b'exit 2\n')
                self.refused(self.edit())
                self.assertFalse(self.record.exists())

    def test_schema_collision_in_last_peer_refuses_and_restores_target_schema(self):
        self.peer(raw=('# LX06-EXTENSION-BEGIN\n# {"version":1,"fields":['
            '{"name":"fixture_rec","type":"text","label":"Fixture"}],"actions":[]}'
            '\n# LX06-EXTENSION-END\nexit 2\n').encode())
        self.refused(self.edit())
        self.peer(raw=b'# ordinary no extension\nexit 2\n')
        self.assertEqual(self.edit()['rc'], 0)

    def test_32_scripts_including_target_and_overflow_refuses(self):
        for i in range(31): self.peer(f'p{i:02}.sh', b'# ordinary\nexit 2\n')
        self.assertEqual(self.edit()['rc'], 0)
        p = self.peer('p31.sh', b'# ordinary\nexit 2\n')
        self.refused(self.edit({'local.mode': 'off'}))
        p.unlink(); self.assertEqual(self.edit()['rc'], 0)

    def test_peer_capture_budget_and_unsafe_file_types_refuse(self):
        p = self.peer()
        for kind in ('symlink', 'fifo', 'writable', 'large', 'elf'):
            p.unlink(missing_ok=True)
            with self.subTest(kind=kind):
                if kind == 'symlink': p.symlink_to(self.script)
                elif kind == 'fifo': os.mkfifo(p, 0o600)
                elif kind == 'writable': self.peer(); p.chmod(0o622)
                elif kind == 'large': self.peer(raw=b'x' * (1024 * 1024 + 1))
                else: self.peer(raw=b'\x7fELF\x00body')
                self.refused(self.edit({'local.mode': 'off'}))
                self.assertFalse(self.record.exists())

    def test_aggregate_two_mib_includes_target_without_truncating(self):
        def body(n):
            return b'exit 2\n' + b'#' * (n - 7)
        self.peer('first.sh', body(1024 * 1024))
        last = 2 * 1024 * 1024 - self.script.stat().st_size - 1024 * 1024
        self.peer('last.sh', body(last))
        self.assertEqual(self.edit()['rc'], 0)
        self.peer('last.sh', body(last + 1))
        self.refused(self.edit({'local.mode': 'off'}))
        self.assertFalse(self.record.exists())

    def test_post_temp_fsync_peer_change_refuses_and_cleans_original_temp(self):
        p = self.peer()
        for path, mode in ((p, 1), (self.store / 'peer.sh.json', 2)):
            with self.subTest(mode=mode):
                (self.store / 'peer.sh.json').unlink(missing_ok=True)
                self.lib.rc_io_fault(os.fsencode(path), mode)
                self.refused(self.edit({'local.mode': 'off'}))
                self.assertFalse(self.record.exists())
                self.lib.rc_io_fault(b'', 0)

    def test_original_failure_and_uncertainty_semantics_are_kept(self):
        self.peer()
        for fault in (1, 3):
            self.lib.wo_fault(fault)
            self.refused(self.edit({'local.mode': 'off'}), -1)
            self.assertFalse(self.record.exists())
        self.lib.wo_fault(2)
        self.refused(self.edit({'local.mode': 'off'}), 1)
        self.assertEqual(json.loads(json.loads(self.record.read_bytes())['fixture_rec'])['channels']['local']['mode'], 'off')
        self.lib.wo_fault(0)
        self.refused(self.edit(), -2)
        self.session.load(); self.assertEqual(self.edit()['rc'], 0)

    def test_old_loaded_revision_and_competing_writer_still_refuse(self):
        other = self.new_session(); self.addCleanup(other.close); other.load()
        self.assertEqual(other.edit_recognition({'local.mode': 'off'}, self.audit)['rc'], 0)
        self.refused(self.edit(), -2)
        self.session.load()
        with (self.store / '.lock').open('rb') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.refused(self.edit(), -1)

    def test_plain_and_sanitized_native_cycles_allocations_wipe_and_fds(self):
        self.session.close()
        for runner in self.catalog_runners:
            # Each runner owns its managed temporary child and original store.
            shutil.rmtree(self.managed); self.managed.mkdir(mode=0o700)
            p = subprocess.run([str(runner), str(self.work)], capture_output=True, text=True,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:abort_on_error=1',
                     'UBSAN_OPTIONS': 'halt_on_error=1'}, timeout=180)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn('40 recognition catalog cycles', p.stdout)
            print(p.stdout.strip(), flush=True)  # fixed counts/host budget only


if __name__ == '__main__':
    unittest.main()
