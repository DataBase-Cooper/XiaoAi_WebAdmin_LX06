"""Selected recognition defaults in the original retained owner transaction."""
import ctypes as C
import json
import os
import subprocess
import unittest

import test_recognition_selection_draft as prior
from owner_transaction_draft import ScopedAudit, Gate
from settings_draft import Invalid

DRAFT = prior.DRAFT


class RecognitionRestore(unittest.TestCase):
    build = prior.RecognitionSelection.__dict__['build']
    run_patch = prior.RecognitionSelection.__dict__['run_patch']
    setUp = prior.RecognitionSelection.setUp
    new_session = prior.RecognitionSelection.new_session
    peer = prior.RecognitionSelection.peer
    policy = prior.RecognitionSelection.policy
    audit = prior.RecognitionSelection.audit
    edit = prior.RecognitionSelection.edit
    refused = prior.RecognitionSelection.refused
    meta_write = prior.RecognitionSelection.meta_write

    @classmethod
    def setUpClass(cls):
        prior.RecognitionSelection.setUpClass.__func__(cls)
        with cls.wrapper.open('a') as out:
            out.write('#include "test-recognition-restore.c"\n')
        cls.build('recognition-restore.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work / 'recognition-restore.so'
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int] * 3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.restore_runners = []
        for name, extra in [('restore-owner-runner', []), ('restore-owner-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DREC_RESTORE_RUNNER', *extra])
            cls.restore_runners.append(cls.work / name)

    def install(self, policy, **extra):
        self.policy(policy, name='target.sh', **extra)
        self.session.load()
        return self.record.read_bytes(), self.record.stat().st_ino

    def stored(self):
        return json.loads(json.loads(self.record.read_bytes()).get('fixture_rec', '{}'))

    def raw_edit(self, raw):
        """Bypass JSON projection to prove duplicate/type rejection is native."""
        a, b = C.create_string_buffer(b'Z' * 8193, 8193), C.create_string_buffer(b'Z' * 8193, 8193)
        audit = ScopedAudit(lambda p, s, c: 0)
        rc = self.session._native_edit(self.session.dir, self.session.parent, self.session.entry,
            self.session.name, self.session.revision, self.session._field, self.session._app,
            raw, len(raw), None, 0, 0, 0, self.session._resolve, self.session._ready, None,
            audit, None, Gate(), None, a, b)
        if rc:
            self.assertEqual(a.raw, b'Z' * 8193); self.assertEqual(b.raw, b'Z' * 8193)
        return rc

    def test_restore_missing_keeps_absence_and_exact_bytes(self):
        for unit in ('fixed_enabled', 'regex_enabled', 'model_enabled', 'official', 'local'):
            self.assertEqual(self.edit(restore=[unit])['rc'], 0)
            self.assertFalse(self.record.exists())
        raw = b' { "opaque" : "keep\\u0056alue", "fixture_rec" : "{ }" } '
        self.record.write_bytes(raw); self.record.chmod(0o600); self.session.load()
        for unit in ('local', 'regex_enabled'):
            inode = self.record.stat().st_ino
            self.assertEqual(self.edit(restore=[unit])['rc'], 0)
            self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, inode))

    def test_missing_restore_does_not_normalize_unselected_archived_dispatch(self):
        self.install(dict(channels=dict(local=dict(mode='regex', wake_dispatch='direct'))))
        raw, inode = self.record.read_bytes(), self.record.stat().st_ino
        out = self.edit(restore=['fixed_enabled'])
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'listen')
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, inode))

    def test_channel_restore_reveals_current_saved_ctl_and_preserves_other_values(self):
        official = dict(mode='off', connection_id='archived', prompt_override='Archive')
        self.install(dict(channels=dict(local=dict(mode='off', wake_dispatch='direct'), official=official)),
                     opaque='fixture_private', lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL': ''}))
        out = self.edit(restore=['local'])
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'direct')
        self.assertEqual(self.stored()['channels'], dict(official=official))
        value = json.loads(self.record.read_bytes())
        self.assertEqual(value['opaque'], 'fixture_private')
        self.assertEqual(json.loads(value['lx06_ctl_v1']), {'LX06-LOCAL-CHANNEL': ''})

    def test_restore_and_ctl_restore_are_one_final_candidate(self):
        self.install(dict(channels=dict(local=dict(mode='off'))),
                     lx06_ctl_v1=json.dumps({'LX06-LOCAL-CHANNEL': ''}))
        before = self.record.read_bytes()
        ctl = dict(action='ctl-restore', body=dict(version=1, keys=['LX06-LOCAL-CHANNEL']))
        preview = self.edit(restore=['local'], ctl=ctl, preview=True)
        self.assertEqual(preview['rc'], 0)
        self.assertEqual(preview['recognition']['effective']['dispatch'], 'listen')
        self.assertEqual(self.record.read_bytes(), before)
        out = self.edit(restore=['local'], ctl=ctl)
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'listen')
        self.assertNotIn('fixture_rec', json.loads(self.record.read_bytes()))
        self.assertEqual(self.audits, 2)

    def test_global_restore_removes_only_selected_flag_and_retains_model_arrays(self):
        arrays = dict(connections=[{'fixture': 'private'}], intent_connections=[], extract_connections=[])
        self.install(dict(recognition=dict(fixed_enabled=False),
                          model_understanding=dict(enabled=False, **arrays)))
        self.assertEqual(self.edit(restore=['fixed_enabled'])['rc'], 0)
        self.assertEqual(self.stored(), dict(model_understanding=dict(enabled=False, **arrays)))
        self.assertEqual(self.edit(restore=['model_enabled'])['rc'], 0)
        self.assertEqual(self.stored(), dict(model_understanding=arrays))

    def test_last_override_prunes_only_newly_empty_containers_and_policy_field(self):
        self.install(dict(recognition=dict(fixed_enabled=False)), opaque='preserve')
        self.assertEqual(self.edit(restore=['fixed_enabled'])['rc'], 0)
        self.assertEqual(json.loads(self.record.read_bytes()), dict(opaque='preserve'))
        self.install(dict(recognition=dict(fixed_enabled=False), model_understanding={}))
        self.assertEqual(self.edit(restore=['fixed_enabled'])['rc'], 0)
        self.assertEqual(self.stored(), dict(model_understanding={}))

    def test_explicit_false_and_empty_are_preserved_unless_selected(self):
        self.install(dict(recognition=dict(fixed_enabled=False), channels=dict(
            local=dict(mode='off', connection_id='', prompt_override=''),
            official=dict(mode='off', connection_id='', prompt_override=''))))
        self.assertEqual(self.edit(restore=['official'])['rc'], 0)
        self.assertEqual(self.stored(), dict(recognition=dict(fixed_enabled=False),
            channels=dict(local=dict(mode='off', connection_id='', prompt_override=''))))

    def test_restore_uses_same_final_global_flags_and_does_not_activate_invalid_regex(self):
        self.install(dict(recognition=dict(regex_enabled=False), channels=dict(local=dict(mode='off'))))
        before, inode = self.record.read_bytes(), self.record.stat().st_ino
        self.refused(self.edit(restore=['local']))
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (before, inode))
        out = self.edit(restore=['local', 'regex_enabled'])
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'listen')

    def test_model_default_off_cannot_be_restored_while_active_channel_needs_it(self):
        self.install(dict(model_understanding=dict(enabled=True),
                          channels=dict(local=dict(mode='model', connection_id='example'))))
        before = self.record.read_bytes()
        self.refused(self.edit(restore=['model_enabled']))
        self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual(self.edit(restore=['model_enabled', 'local'])['rc'], 0)

    def test_unselected_independent_model_permission_is_still_required(self):
        self.install(dict(model_understanding=dict(enabled=True), channels=dict(
            local=dict(mode='off'), official=dict(mode='model', connection_id='example'))))
        before = self.record.read_bytes(); self.lib.rr_config(0, 0, 0)
        self.refused(self.edit(restore=['local']))
        self.assertEqual(self.record.read_bytes(), before)

    def test_disjoint_restore_and_edit_with_same_ctl_candidate(self):
        self.install(dict(channels=dict(local=dict(mode='off'), official=dict(mode='off'))))
        out = self.edit({'official.mode': 'regex'}, restore=['local'])
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective'], dict(local='regex', official='off', dispatch='listen'))
        # Official mode regex with no official phrase is effectively off.
        self.assertEqual(self.stored(), dict(channels=dict(official=dict(mode='regex'))))

    def test_overlap_unknown_duplicate_empty_and_malformed_restore_refused_natively(self):
        before = self.install(dict(channels=dict(local=dict(mode='off'))))
        cases = [b'{"$restore":[]}', b'{"$restore":null}', b'{"$restore":"local"}',
            b'{"$restore":[true]}', b'{"$restore":[{}]}', b'{"$restore":["*"]}',
            b'{"$restore":["local.mode"]}', b'{"$restore":["local","local"]}',
            b'{"$restore":["local"],"local.mode":"off"}',
            b'{"$restore":["official"],"official.prompt_override":"x"}',
            b'{"$restore":["fixed_enabled"],"fixed_enabled":true}',
            b'{"$restore":["local"],"$restore":["official"]}',
            b'{"$restore":["lo\\u0063al"]}', b'{"$restore":["local"]}\x00',
            b'{"$restore":["local"],"unknown":true}']
        for raw in cases:
            with self.subTest(raw=raw):
                self.assertEqual(self.raw_edit(raw), -3)
                self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), before)

    def test_adapter_input_is_not_mutated_and_old_invalid_null_stays_invalid(self):
        self.install(dict(channels=dict(local=dict(mode='off'))))
        changes, units = {'fixed_enabled': False}, ['local']
        self.assertEqual(self.edit(changes, restore=units)['rc'], 0)
        self.assertEqual(changes, {'fixed_enabled': False}); self.assertEqual(units, ['local'])
        self.assertEqual(self.raw_edit(b'{"local.mode":null}'), -3)
        for units in (True, 'local', ('local',)):
            with self.assertRaises(Invalid): self.edit(restore=units)

    def test_bad_last_peer_app_blocks_restore_without_changing_any_record(self):
        self.install(dict(channels=dict(local=dict(mode='off'))))
        self.peer(self.persistent, raw=('# LX06-PHONE-APPS: first,last\n'
            '# LX06-FIRST-CTL: 暂停 => pause\n# LX06-LAST-CTL: 播放{query} => play value={query}\nexit 2\n').encode())
        peer = self.policy(dict(recognition=dict(regex_enabled=False)))
        before, other = self.record.read_bytes(), peer.read_bytes()
        self.refused(self.edit(restore=['local']))
        self.assertEqual(self.audits, 0)
        self.assertEqual((self.record.read_bytes(), peer.read_bytes()), (before, other))

    def test_source_metadata_or_peer_record_change_during_review_refuses(self):
        self.install(dict(channels=dict(local=dict(mode='off'))))
        peer = self.peer(self.persistent); before = self.record.read_bytes()
        for mode in ('source', 'metadata', 'record'):
            def mutate(candidate):
                self.audit(candidate)
                if mode == 'source': peer.write_bytes(peer.read_bytes() + b'# changed\n')
                elif mode == 'metadata': self.meta_write(b'peer.sh|7\n')
                else: self.policy(dict(channels=dict(local=dict(mode='off'))))
                return True
            self.refused(self.edit(restore=['local'], audit=mutate))
            self.assertEqual(self.record.read_bytes(), before)

    def test_post_temp_fsync_peer_change_blocks_restore_before_rename(self):
        self.install(dict(channels=dict(local=dict(mode='off'))))
        peer = self.peer(self.persistent); before = self.record.read_bytes()
        self.lib.rc_io_fault(os.fsencode(peer), 1)
        self.refused(self.edit(restore=['local']))
        self.assertEqual(self.record.read_bytes(), before)

    def test_old_editor_and_cancellation_refuse_before_restore(self):
        self.install(dict(channels=dict(local=dict(mode='off'))))
        other = self.new_session(); other.load()
        self.assertEqual(self.edit({'local.prompt_override': 'archived'})['rc'], 0)
        before = self.record.read_bytes()
        self.refused(other.edit_recognition({}, self.audit, restore=['local']), -2)
        self.refused(self.edit(restore=['local'], gate=lambda: False), -4)
        self.assertEqual(self.record.read_bytes(), before)

    def test_uncertain_sync_invalidates_editor_and_explicit_read_does_not_retry(self):
        self.install(dict(channels=dict(local=dict(mode='off'))), opaque='kept')
        self.lib.wo_fault(2)
        self.refused(self.edit(restore=['local']), 1)
        self.assertEqual(json.loads(self.record.read_bytes()), dict(opaque='kept'))
        self.lib.wo_fault(0)
        self.refused(self.edit(restore=['local']), -2)
        self.session.load(); inode = self.record.stat().st_ino
        self.assertEqual(self.edit(restore=['local'])['rc'], 0)
        self.assertEqual(self.record.stat().st_ino, inode)

    def test_full_encoded_record_boundary_and_unselected_token_bytes(self):
        raw = b'{"opaque":"keep\\u0056alue","padding":"", "fixture_rec":"{\\"channels\\":{\\"local\\":{\\"mode\\":\\"off\\"}}}"}'
        raw = raw.replace(b'"padding":""', b'"padding":"' + b'x' * (8192 - len(raw)) + b'"')
        self.assertEqual(len(raw), 8192)
        self.record.write_bytes(raw); self.record.chmod(0o600); self.session.load()
        self.refused(self.edit({'official.prompt_override': 'x' * 256}, restore=['local']))
        self.assertEqual(self.record.read_bytes(), raw)
        self.assertEqual(self.edit(restore=['local'])['rc'], 0)
        self.assertIn(b'"opaque":"keep\\u0056alue"', self.record.read_bytes())
        self.assertEqual(json.loads(self.record.read_bytes())['padding'], json.loads(raw)['padding'])
        self.assertNotIn('fixture_rec', json.loads(self.record.read_bytes()))
        self.record.write_bytes(raw + b' ')
        self.refused(self.edit(restore=['local']), -1)

    def test_restore_allocation_failures_clear_work_and_preserve_outputs(self):
        before = self.install(dict(recognition=dict(fixed_enabled=False),
            model_understanding=dict(enabled=False), channels=dict(local=dict(mode='off'))))
        raw = b'{"$restore":["fixed_enabled","model_enabled","local"]}'
        self.lib.ro_fault(0); self.assertEqual(self.raw_edit(raw), 0)
        allocations = self.lib.ro_memory(0)
        self.assertGreater(allocations, 8)
        for at in range(1, allocations + 1):
            self.record.write_bytes(before[0]); self.session.load(); self.lib.ro_fault(at)
            self.assertIn(self.raw_edit(raw), (-1, -3))
            self.assertEqual(self.record.read_bytes(), before[0])
            self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))
            self.lib.ro_fault(0)

    def test_native_plain_and_sanitized_restore_cycles(self):
        self.session.close()
        for runner in self.restore_runners:
            for record in self.store.glob('*.json'): record.unlink()
            result = subprocess.run([str(runner), str(self.work)], capture_output=True, text=True,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:abort_on_error=1',
                     'UBSAN_OPTIONS': 'halt_on_error=1'}, timeout=180)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr, '')
            self.assertIn('20 recognition restore cycles', result.stdout)
            print(result.stdout.strip(), flush=True)


if __name__ == '__main__': unittest.main()
