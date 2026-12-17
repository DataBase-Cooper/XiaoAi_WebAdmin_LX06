"""Script-wide recognition editing through the same loaded native owner."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import unittest

import test_recognition_owner_draft as prior

api, DRAFT, Invalid = prior.api, prior.DRAFT, prior.Invalid


class EntryRecognitionOwner(unittest.TestCase):
    read = prior.RecognitionOwner.read
    cfg = prior.RecognitionOwner.cfg
    build = prior.RecognitionOwner.__dict__['build']
    run_patch = prior.RecognitionOwner.__dict__['run_patch']
    encoded = staticmethod(prior.RecognitionOwner.encoded)
    put = prior.RecognitionOwner.put
    policy = prior.RecognitionOwner.policy
    ctl = staticmethod(prior.RecognitionOwner.ctl)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionOwner.setUpClass.__func__(cls)
        with cls.wrapper.open('a') as out:
            out.write('\n#include "test-entry-recognition-owner.c"\n')
        cls.entry_runners = []
        for name, extra in [('entry-owner-runner', []), ('entry-owner-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DREC_ENTRY_OWNER_RUNNER', *extra])
            cls.entry_runners.append(cls.work / name)

    def setUp(self):
        self.lib.rr_config(1, 0, 0)
        self.lib.wo_fault(0)
        self.lib.ro_fault(0)
        self.record = self.store / 'entry.sh.json'
        self.record.unlink(missing_ok=True)
        self.header = ('# 小爱通道唤醒词: 暂停,播放{query}\n'
                       '# LX06-LOCAL-CHANNEL: 暂停|播放{query}\n').encode()
        self.script = self.work / 'entry.sh'
        self.set_header(self.header)
        self.session = self.new_session()
        self.addCleanup(self.session.close)
        self.audits = 0

    def set_header(self, header):
        self.script.write_bytes(b'#!/bin/sh\n' + header + b'exit 2\n')
        self.script.chmod(0o600)

    def new_session(self, app=None):
        return api.NativeRecognitionTransaction(self.library, self.work, self.script.name,
            field='fixture_rec', app=app, resolve=api.Resolve(('ro_resolve', self.lib)),
            ready=api.Ready(('ro_ready', self.lib)))

    def audit(self, candidate):
        self.audits += 1
        self.assertNotIn('fixture_private', json.dumps(candidate))
        with (self.store / '.lock').open('rb') as fd:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.last_candidate = candidate
        return True

    def edit(self, changes=None, **kwargs):
        return self.session.edit_recognition(changes or {}, kwargs.pop('audit', self.audit), **kwargs)

    def assert_refused(self, result, rc=-3):
        self.assertEqual(result['rc'], rc)
        self.assertIsNone(result['ctl'])
        self.assertIsNone(result['recognition'])
        self.assertFalse(list(self.store.glob('.entry.sh.*.new')))

    def test_no_app_read_load_preview_and_noop_never_materialize_record(self):
        loaded = self.session.load()
        self.assertEqual(loaded['ctl']['apps'], [])
        self.assertEqual(loaded['effective'], dict(local='regex', official='regex', dispatch='listen'))
        self.assertEqual(self.edit({'local.mode': 'off'}, preview=True)['rc'], 0)
        self.assertFalse(self.record.exists())
        self.assertEqual(self.edit()['rc'], 0)
        self.assertEqual(self.session.load()['effective'], loaded['effective'])
        self.assertFalse(self.record.exists())
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_independent_off_direct_and_regex_same_loaded_revision(self):
        self.put(dict(opaque='fixture_private', model='retained'))
        self.session.load()
        out = self.edit({'local.mode': 'off'})
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['ctl']['apps'], [])
        self.assertEqual(out['recognition']['effective'], dict(local='off', official='regex', dispatch='direct'))
        self.assertEqual(json.loads(self.record.read_bytes())['opaque'], 'fixture_private')
        out = self.edit({'local.mode': 'regex', 'official.mode': 'off'})
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective'], dict(local='regex', official='off', dispatch='listen'))
        self.assertNotIn('wake_dispatch', self.policy()['channels']['local'])
        self.assertNotIn('PHONE-APPS', self.script.read_text())
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_channel_override_and_restore_share_entry_policy_transaction(self):
        self.session.load()
        out = self.edit({'local.mode': 'regex'}, ctl=self.ctl({'LX06-LOCAL-CHANNEL': ''}))
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['dispatch'], 'direct')
        restore = dict(action='ctl-restore', body=dict(version=1, keys=['LX06-LOCAL-CHANNEL']))
        out = self.edit({'official.mode': 'off'}, ctl=restore)
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective'], dict(local='regex', official='off', dispatch='listen'))
        self.assertNotIn('LX06-LOCAL-CHANNEL', json.loads(json.loads(self.record.read_bytes()).get('lx06_ctl_v1', '{}')))

    def test_missing_channel_seed_uses_same_candidate_and_keeps_archive(self):
        self.session.load()
        out = self.edit({'local.prompt_override': 'Archive only'},
                        ctl=self.ctl({'LX06-LOCAL-CHANNEL': ''}))
        self.assertEqual(out['rc'], 0)
        self.assertEqual(self.policy()['channels']['local'], dict(mode='off', prompt_override='Archive only'))
        self.assertEqual(out['recognition']['effective']['official'], 'regex')

    def test_global_policy_rejects_no_enabled_method_and_invalid_mode(self):
        self.session.load()
        for changes in ({'fixed_enabled': False, 'regex_enabled': False},
                        {'local.mode': 'direct'}, {'official.mode': 'invalid'}):
            self.assert_refused(self.edit(changes))
            self.assertFalse(self.record.exists())
        self.assertEqual(self.edit({'fixed_enabled': False})['rc'], 0)

    def test_model_resolver_and_last_gate_owner_revocation_still_apply(self):
        self.session.load()
        out = self.edit({'model_enabled': True, 'local.mode': 'model', 'local.connection_id': 'example'})
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['effective']['local'], 'model')
        before = self.record.read_bytes()
        self.assert_refused(self.edit({'official.mode': 'model', 'official.connection_id': 'misspelled'}))
        calls = 0
        def gate():
            nonlocal calls
            calls += 1
            if calls == 2:
                self.lib.rr_config(0, 0, 0)
            return True
        self.assert_refused(self.edit({'official.mode': 'off'}, gate=gate), -3)
        self.assertEqual(self.record.read_bytes(), before)

    def test_stale_other_page_and_missing_vs_empty_are_not_bypassed(self):
        self.session.load()
        other = self.new_session()
        self.addCleanup(other.close)
        other.load()
        self.assertEqual(other.edit_recognition({'official.mode': 'off'}, self.audit)['rc'], 0)
        before = self.record.read_bytes()
        self.assert_refused(self.edit({'local.mode': 'off'}), -2)
        self.assertEqual(self.record.read_bytes(), before)
        self.session.load()
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        self.record.unlink()
        self.session.load()
        self.put(b'{}')
        self.assert_refused(self.edit(), -2)

    def test_entry_projection_multi_app_never_chooses_first_app(self):
        fields = ('# LX06-PHONE-APPS: first,second\n'
                  '# LX06-FIRST-CTL: 暂停 => pause\n'
                  '# LX06-SECOND-CTL: 继续 => resume\n').encode()
        self.set_header(self.header + fields)
        loaded = self.session.load()
        self.assertEqual([a['app'] for a in loaded['ctl']['apps']], ['first', 'second'])
        out = self.edit({'local.mode': 'off'}, ctl=self.ctl({'LX06-SECOND-CTL': '停止 => stop'}))
        self.assertEqual(out['rc'], 0)
        self.assertEqual([a['app'] for a in out['ctl']['apps']], ['first', 'second'])
        self.assertEqual(out['ctl']['apps'][1]['rows'], ['停止 => stop'])
        self.assertEqual(out['recognition']['effective']['dispatch'], 'direct')

    def test_entry_selection_still_validates_other_app_ctl_not_just_channels(self):
        self.set_header(self.header + b'# LX06-PHONE-APPS: first,second\n')
        self.session.load()
        self.assert_refused(self.edit({'local.mode': 'off'},
            ctl=self.ctl({'LX06-SECOND-CTL-TIMEOUT': 'invalid'})), -1)
        self.assertFalse(self.record.exists())
        self.assert_refused(self.edit({'local.mode': 'off'},
            ctl=self.ctl({'LX06-MISSING-CTL': 'no => pause'})), -1)
        self.assertFalse(self.record.exists())

    def test_script_flags_validate_last_app_expression_against_same_candidate(self):
        fields = ('# LX06-PHONE-APPS: first,second\n'
                  '# LX06-FIRST-CTL: 暂停 => pause\n'
                  '# LX06-SECOND-CTL: 播放{query} => play value={query}\n').encode()
        self.set_header(self.header + fields)
        self.session.load()
        # Entry channels retain a fixed word, first App is fixed too; only
        # the LAST App exposes the no-usable-method error. No first-App pass.
        self.assert_refused(self.edit({'regex_enabled': False}))
        self.assertFalse(self.record.exists())
        # Replacing the second App's row and disabling regex is a valid FINAL
        # candidate. No rejection against its former default or UI snapshot.
        out = self.edit({'regex_enabled': False}, ctl=self.ctl({'LX06-SECOND-CTL': '继续 => resume'}))
        self.assertEqual(out['rc'], 0)
        self.assertEqual(out['recognition']['settings']['regex_enabled'], False)
        self.assertEqual(out['ctl']['apps'][1]['rows'], ['继续 => resume'])
        # Restoring the default regex row alone is invalid; changing the flag
        # in the same native transaction restores a valid complete object.
        before = self.record.read_bytes()
        restore = dict(action='ctl-restore', body=dict(version=1, keys=['LX06-SECOND-CTL']))
        self.assert_refused(self.edit({}, ctl=restore))
        self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual(self.edit({'regex_enabled': True}, ctl=restore)['rc'], 0)

    def test_load_and_preview_refuse_invalid_expression_in_last_app(self):
        bad = ('# LX06-PHONE-APPS: first,second\n'
               '# LX06-FIRST-CTL: 暂停 => pause\n'
               '# LX06-SECOND-CTL: 播放{query} OR 点播{query} => play value={query}\n').encode()
        self.set_header(self.header + bad)
        with self.assertRaises(Invalid):
            self.session.load()
        self.assertFalse(self.record.exists())
        good = bad.replace(b' OR ', b'|')
        # Independent external phrases may reuse a variable. The original
        # parser/compiler, not a Python validator, makes this distinction.
        self.set_header(self.header + good)
        self.session.load()
        self.assert_refused(self.edit({}, ctl=self.ctl({'LX06-SECOND-CTL':
            '播放{query} OR 点播{query} => play value={query}'}), preview=True), -1)
        self.assertFalse(self.record.exists())

    def test_multi_app_validation_allocation_refusal_preserves_snapshot(self):
        self.set_header(self.header + b'# LX06-PHONE-APPS: first,second\n')
        self.session.load()
        self.lib.ro_fault(0)
        self.assertEqual(self.edit({'local.mode': 'off'}, preview=True)['rc'], 0)
        allocations = self.lib.ro_memory(0)
        self.assertGreaterEqual(allocations, 4)
        for at in range(1, allocations + 1):
            self.lib.ro_fault(at)
            self.assertIn(self.edit({'local.mode': 'off'}, preview=True)['rc'], (-1, -3))
            self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))
            self.assertFalse(self.record.exists())
        self.lib.ro_fault(0)
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)

    def test_explicit_bad_app_does_not_fall_back_to_entry_projection(self):
        for app in ('demo', '', 'bad-app'):
            with self.subTest(app=app):
                wrong = self.new_session(app)
                try:
                    with self.assertRaises(Invalid):
                        wrong.load()
                finally:
                    wrong.close()
        self.assertEqual(self.session.load()['ctl']['apps'], [])

    def test_busy_lock_and_reupload_refuse_without_writes(self):
        self.session.load()
        with (self.store / '.lock').open('rb') as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assert_refused(self.edit({'local.mode': 'off'}), -1)
        self.set_header(self.header + b'# changed body origin\n')
        self.assert_refused(self.edit({'local.mode': 'off'}), -2)
        self.assertFalse(self.record.exists())

    def test_8192b_noop_and_overflow_preserve_full_record(self):
        raw = b'{"opaque":"' + b'x' * (8192 - len(b'{"opaque":""}')) + b'"}'
        self.put(raw)
        self.session.load()
        self.assertEqual(self.edit()['rc'], 0)
        self.assertEqual(self.record.read_bytes(), raw)
        self.assert_refused(self.edit({'local.mode': 'off'}))
        self.assertEqual(self.record.read_bytes(), raw)

    def test_uncertain_durability_invalidates_until_explicit_reload(self):
        self.session.load()
        self.lib.wo_fault(2)
        self.assert_refused(self.edit({'local.mode': 'off'}), 1)
        self.lib.wo_fault(0)
        self.assert_refused(self.edit({'official.mode': 'off'}), -2)
        self.assertEqual(self.session.load()['effective']['dispatch'], 'direct')
        self.assertEqual(self.edit({'official.mode': 'off'})['rc'], 0)

    def test_plain_and_sanitized_entry_cycles(self):
        for runner in self.entry_runners:
            result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((result.returncode, result.stderr), (0, b''), result.stdout.decode(errors='replace'))
            self.assertIn(b'40 entry owner cycles', result.stdout)


if __name__ == '__main__':
    unittest.main()
