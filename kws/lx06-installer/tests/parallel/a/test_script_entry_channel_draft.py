"""Script-wide saved recognition -> same retained entry/WINDOW/dispatch."""
import ctypes as C
import fcntl
import json
import os
import subprocess
import sys
import unittest

import test_recognition_channel_draft as prior

DRAFT = prior.DRAFT
ROOT = DRAFT.parents[4]
sys.path.insert(0, str(ROOT / 'kws/lx06-installer/scripts/bridge-generator'))
import recognition_transaction_draft as owner


class ScriptEntryChannel(unittest.TestCase):
    HEADER_STAGE = True
    for _name in ('run_patch', 'multipart', 'wire', 'receive_all', 'values', 'attempt', 'attach',
                 'decode', 'peer', 'record_for', 'bind', 'send', 'done', 'unchanged', 'hook', 'put',
                 'source_acquire', 'source_release', 'source_send', 'snapshot_files', 'assert_free',
                 'effects', 'run_caller', 'fixture', 'poll', 'take', 'policy', 'final', 'stats', 'saved'):
        locals()[_name] = prior.RecognitionChannel.__dict__[_name]

    @classmethod
    def setUpClass(cls):
        prior.RecognitionChannel.setUpClass.__func__(cls)
        cls.wrapper.write_text(cls.wrapper.read_text() + '\n#include "test-script-entry-channel.c"\n')
        cls.command += ['-DLX06_RECOGNITION_OWNER_FIXTURE']
        cls.script_runners = []
        old = cls.lib
        for name, flags in (
            ('script-entry.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
            ('script-entry-runner', ['-DSCRIPT_ENTRY_CHANNEL_RUNNER']),
            ('script-entry-sanitized', ['-DSCRIPT_ENTRY_CHANNEL_RUNNER', '-O1', '-g',
                '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            result = subprocess.run([*cls.command, *flags, '-o', str(cls.work / name)], capture_output=True)
            if result.returncode:
                raise AssertionError(result.stderr.decode())
            if name.endswith('.so'):
                cls.library = cls.work / name
                cls.lib = C.CDLL(str(cls.library))
            else:
                cls.script_runners.append(cls.work / name)
        for name, fn in old.__dict__.items():
            if isinstance(fn, C._CFuncPtr):
                getattr(cls.lib, name).argtypes = fn.argtypes
                getattr(cls.lib, name).restype = fn.restype
        cls.lib.se_prepare.argtypes = [C.c_char_p, C.c_char_p]

    def setUp(self):
        prior.RecognitionChannel.setUp(self)
        self.header = self.header.replace(b'# LX06-PHONE-APPS: demo\n', b'')
        self.put(self.script, self.header + b'exit 2\n')

    tearDown = prior.RecognitionChannel.tearDown

    def start(self, source='local', expected=0):
        self.assertEqual(self.lib.se_prepare(os.fsencode(self.persistent), source.encode()), expected)

    def apps(self):
        self.put(self.script, self.header +
            '# LX06-PHONE-APPS: first,second\n# LX06-FIRST-CTL: 首控制 => pause\n'
            '# LX06-SECOND-CTL: 末控制 => resume\nexit 2\n'.encode())

    def session(self):
        session = owner.NativeRecognitionTransaction(self.library, self.persistent, 'demo.sh',
            field='fixture_rec', app=None, resolve=owner.Resolve(('se_resolve', self.lib)),
            ready=owner.Ready(('se_ready', self.lib)))
        self.addCleanup(session.close)
        return session

    def test_zero_app_local_and_official_keep_original_index_branch_and_raw_fields(self):
        before = self.script.read_bytes()
        for source, text in [('local', '本用 A => B，C！'), ('official', '官用 A => B，C！')]:
            self.lib.ce_reset(); self.start(source)
            result = self.final(text)[1]
            self.assertEqual((result.status, result.match.index, result.branch), (1, 1, 1))
            self.assertEqual(self.lib.ce_take(3, 4), 0)
            saved = self.saved()
            self.assertEqual((saved.script, saved.source, saved.text), (b'demo.sh', source.encode(), text.encode()))
            self.assertEqual(saved.match.vars[0].value, 'A => B，C'.encode())
            self.assertLess(self.lib.ce_take(3, 4), 0)
            self.assertEqual(self.stats()[-1], 1)
        self.assertEqual(self.script.read_bytes(), before)

    def test_multi_app_does_not_choose_first_last_or_ctl_candidates(self):
        self.apps()
        for source, text in [('local', '首控制'), ('official', '末控制')]:
            self.lib.ce_reset(); self.start(source)
            self.assertEqual(self.final(text)[1].status, 4)
            self.assertLess(self.lib.ce_take(3, 4), 0)
        self.lib.ce_reset(); self.start('official')
        self.assertEqual(self.final('官方固定')[1].status, 1)
        self.assertEqual(self.lib.ce_take(3, 4), 0)

    def test_old_app_entry_rejects_missing_empty_unknown_without_inference(self):
        self.apps()
        for app in (None, b'', b'missing'):
            self.lib.ce_reset()
            self.assertEqual(self.lib.ce_prepare(os.fsencode(self.persistent), app, b'local'), -1)
            self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.assertEqual(self.lib.ce_prepare(os.fsencode(self.persistent), b'second', b'local'), 0)

    def test_saved_off_and_reenable_consumed_without_reupload_or_app(self):
        session = self.session(); session.load()
        before = self.script.read_bytes()
        out = session.edit_recognition({'local.mode': 'off'}, lambda _: True)
        self.assertEqual(out['rc'], 0)
        self.start('official')
        self.assertEqual(self.stats()[:3], (0, 0, 0))
        self.assertEqual(self.lib.ce_take(3, 4), 0)
        self.assertEqual((self.saved().legacy, self.stats()[-1]), (1, 0))
        self.lib.ce_release()
        self.assertEqual(session.edit_recognition({'local.mode': 'regex'}, lambda _: True)['rc'], 0)
        self.lib.ce_reset(); self.start('official')
        self.assertEqual(self.final('官方固定')[1].status, 1)
        self.assertEqual(self.lib.ce_take(3, 4), 0)
        self.assertEqual(self.script.read_bytes(), before)

    def test_saved_official_off_cannot_bypass_with_direct_or_listen(self):
        session = self.session(); session.load()
        for local in ('off', 'regex'):
            self.lib.ce_reset()
            self.assertEqual(session.edit_recognition({'official.mode': 'off', 'local.mode': local},
                lambda _: True)['rc'], 0)
            self.start('official', -1)
            self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
            self.start('local')
            if local == 'regex':
                self.assertEqual(self.final('本地固定')[1].status, 1)
            self.assertEqual(self.lib.ce_take(3, 4), 0)

    def test_saved_same_record_channel_overlay_and_flags_reach_entry(self):
        self.apps(); session = self.session(); session.load()
        # Each App initially has only a fixed control row. The complete
        # owner correctly refuses disabling fixed recognition for that cfg.
        self.assertEqual(session.edit_recognition({'fixed_enabled': False}, lambda _: True)['rc'], -3)
        self.assertFalse(self.record.exists())
        ctl = dict(action='ctl-save', body=dict(version=1, values={
            '小爱通道唤醒词': '用户官{query}', 'LX06-LOCAL-CHANNEL': '用户本{query}',
            'LX06-FIRST-CTL': '首{query} => play value={query}',
            'LX06-SECOND-CTL': '末{query} => play value={query}'}))
        result = session.edit_recognition({'fixed_enabled': False}, lambda _: True, ctl=ctl)
        self.assertEqual(result['rc'], 0)
        raw = self.record.read_bytes()
        for source, text in [('official', '用户官 A B！'), ('local', '用户本 A B！')]:
            self.lib.ce_reset(); self.start(source)
            self.assertEqual(self.final(text)[1].status, 1)
            self.assertEqual(self.lib.ce_take(3, 4), 0)
            self.assertEqual(self.saved().match.vars[0].value, b'A B')
        self.assertEqual(self.record.read_bytes(), raw)

    def test_preview_does_not_change_runtime_and_noop_retains_missing_record(self):
        session = self.session(); session.load()
        self.assertEqual(session.edit_recognition({'local.mode': 'off'}, lambda _: True, preview=True)['rc'], 0)
        self.assertFalse(self.record.exists())
        self.start(); self.assertEqual(self.stats()[0], 1)
        self.lib.ce_release()
        self.assertEqual(session.edit_recognition({}, lambda _: True)['rc'], 0)
        self.assertFalse(self.record.exists())

    def test_retained_entry_lock_blocks_settings_until_source_release(self):
        session = self.session(); session.load(); self.start()
        self.assertEqual(session.edit_recognition({'local.mode': 'off'}, lambda _: True)['rc'], -1)
        self.final('本地固定'); self.assertEqual(self.lib.ce_take(3, 4), 0)
        self.assertEqual(session.edit_recognition({'local.mode': 'off'}, lambda _: True)['rc'], -1)
        self.lib.ce_release()
        self.assertEqual(session.edit_recognition({'local.mode': 'off'}, lambda _: True)['rc'], 0)

    def test_zero_app_missing_marker_and_empty_official_never_direct(self):
        for header in (self.header.replace(b'# LX06-OFFICIALWAKEUP: on\n', b''),
                       self.header.split('# 小爱通道唤醒词:'.encode())[0]):
            self.lib.ce_reset(); self.put(self.script, header + b'exit 2\n')
            self.start('official', -1)
            self.assertEqual(self.stats()[:4], (0, 0, 0, 0))

    def test_entry_never_borrows_other_channel_and_listen_failure_never_direct(self):
        for source, text in [('official', '本地固定'), ('local', '官方固定')]:
            self.lib.ce_reset(); self.start(source)
            self.assertEqual(self.final(text)[1].status, 4)
            self.assertLess(self.lib.ce_take(3, 4), 0)
        self.lib.ce_reset(); self.start()
        self.assertEqual(self.final(now=5000)[1].status, 2)
        self.assertLess(self.lib.ce_take(3, 4), 0)

    def test_source_change_during_callbacks_and_after_hit_revoke_zero_app(self):
        for event in (1, 2, 3, 4, 5, 6, 7):
            self.lib.ce_reset(); self.put(self.script, self.header + b'exit 2\n')
            if event == 1:
                self.lib.es_config(event, 1, 0, 0); self.start(expected=-1)
            else:
                self.start(); self.lib.es_config(event, 1, 0, 0)
                if event == 2:
                    self.assertLess(self.lib.ce_feed(), 0)
                else:
                    self.assertEqual(self.final('本地固定')[1].status, 6)
                self.assertLess(self.lib.ce_take(3, 4), 0)
            self.assertEqual(self.stats()[0], 0)
        self.lib.ce_reset(); self.put(self.script, self.header + b'exit 2\n'); self.start()
        self.assertEqual(self.final('本地固定')[1].status, 1)
        self.policy({'channels': {'local': {'mode': 'off'}}})
        self.assertLess(self.lib.ce_take(3, 4), 0)

    def test_model_only_zero_app_is_pending_and_releases_without_fake_hit(self):
        self.put(self.script, b'# LX06-LOCALWAKEUP: on\n# LX06-OFFICIALWAKEUP: on\nexit 2\n')
        self.policy({'recognition': {'fixed_enabled': False, 'regex_enabled': False},
            'model_understanding': {'enabled': True}, 'channels': {
                'local': {'mode': 'model', 'connection_id': 'example'},
                'official': {'mode': 'model', 'connection_id': 'example'}}})
        for source in ('local', 'official'):
            self.lib.ce_reset(); self.start(source)
            self.assertEqual(self.stats()[0], 1)
            self.assertEqual(self.final('示例请求')[1].status, 3)
            self.assertEqual(self.lib.ce_stat(0), 4)
            self.assertEqual(self.stats()[:4], (0, 1, 1, 0))

    def test_duplicate_record_bad_source_and_policy_refuse_before_asr(self):
        self.put(self.record, b'{"fixture_rec":"{}","fixture_rec":"{}"}')
        self.start(expected=-1); self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.put(self.record, b'{}')
        self.start('other', -1); self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        self.policy({'channels': {'local': {'mode': 'direct'}}})
        self.start(expected=-1); self.assertEqual(self.stats()[:4], (0, 0, 0, 0))
        with (self.store / '.lock').open('rb') as fd:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_plain_and_sanitized_script_entry_cycles(self):
        for runner in self.script_runners:
            result = subprocess.run([str(runner)], capture_output=True, env=dict(os.environ,
                ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((result.returncode, result.stderr), (0, b''), result.stdout.decode(errors='replace'))
            self.assertIn(b'40 script entry cycles', result.stdout)


if __name__ == '__main__':
    unittest.main()
