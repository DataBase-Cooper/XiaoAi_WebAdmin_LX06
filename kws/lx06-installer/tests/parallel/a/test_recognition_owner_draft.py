"""Recognition dirty fields/CTL compose in the existing loaded native owner."""
import ctypes as C
import fcntl
import json
import os
from pathlib import Path
import hashlib
import selectors
import shutil
import subprocess
import sys
import time
import unittest

import test_recognition_record_draft as prior

ROOT, DRAFT = prior.ROOT, prior.DRAFT
sys.path.insert(0, str(ROOT / 'kws/lx06-installer/scripts/bridge-generator'))
import recognition_transaction_draft as api
from settings_draft import Invalid


class LoadedFormHost:
    """Test-only RPC projection. No policy merge or disk revision check here."""
    def __init__(self, case, session):
        self.case, self.session = case, session
        self.generation = self.writes = self.commits = 0
        self.view = None

    def publish(self, recognition):
        self.generation += 1
        self.view = dict(fixture_only=True, runtime_authorized=False,
            revision=hashlib.sha256(str(self.generation).encode()).hexdigest(), **recognition)
        return self.view

    def call(self, kind, request=None):
        if kind == 'load':
            loaded = self.session.load()
            return self.publish(dict(settings=loaded['settings'], effective=loaded['effective']))
        if not self.view or request['revision'] != self.view['revision']:
            raise Invalid('fixture_revision')
        preview = kind == 'review'
        if not preview:
            self.writes += 1
        result = self.session.edit_recognition(request['changes'], self.case.audit, preview=preview)
        if preview:
            return dict(fixture_only=True, runtime_authorized=False, revision=request['revision'],
                        saveable=result['rc'] == 0,
                        **(dict(effective=result['recognition']['effective']) if result['rc'] == 0 else {}))
        out = dict(fixture_only=True, rc=result['rc'])
        if not result['rc']:
            self.commits += 1
            out['view'] = self.publish(result['recognition'])
        return out


class RecognitionOwner(unittest.TestCase):
    read = prior.RecognitionRecord.read
    cfg = prior.RecognitionRecord.cfg
    build = prior.RecognitionRecord.__dict__['build']
    run_patch = prior.RecognitionRecord.__dict__['run_patch']
    encoded = staticmethod(prior.RecognitionRecord.encoded)

    @classmethod
    def setUpClass(cls):
        prior.RecognitionRecord.setUpClass.__func__(cls)
        cls.wrapper = cls.work / 'recognition-owner.c'
        cls.wrapper.write_text('#include "test-recognition-record.c"\n'
            '#include "ctl-owner.inc"\n#include "recognition-owner-hooks.inc"\n'
            '#define calloc ro_calloc\n#define free ro_free\n#include "recognition-owner.inc"\n'
            '#undef calloc\n#undef free\n'
            'int ro_resolve(void *c,int s,const char *i,const char *p,char *o) {return rr_resolve(c,s,i,p,o);}\n'
            'int ro_ready(void *c,int s,const struct rec_channel *ch) {return rr_ready(c,s,ch);}\n'
            '#include "test-recognition-owner.c"\n')
        cls.flags += ['-DLX06_RECOGNITION_OWNER_FIXTURE']
        cls.sources = [str(cls.work / 'ctl-config.c'), str(cls.wrapper), str(cls.work / 'bridge-view.c'),
                       str(DRAFT / 'test-settings-write-outcome.c')]
        cls.flags += ['-Wl,--wrap=fsync,--wrap=renameat']
        cls.build('recognition-owner.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
        cls.library = cls.work / 'recognition-owner.so'
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.rr_config.argtypes = [C.c_int] * 3
        cls.lib.wo_fault.argtypes = [C.c_int]
        cls.lib.ro_audits.restype = C.c_int
        cls.runners = []
        for name, extra in [('recognition-owner-runner', []), ('recognition-owner-sanitized',
                ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            cls.build(name, ['-DREC_OWNER_RUNNER', *extra])
            cls.runners.append(cls.work / name)

    def setUp(self):
        self.lib.rr_config(1, 0, 0)
        self.lib.wo_fault(0)
        self.lib.ro_fault(0)
        self.header = ('# LX06-PHONE-APPS: demo\n# 小爱通道唤醒词: 暂停,播放{query}\n'
            '# LX06-LOCAL-CHANNEL: 暂停|播放{query}\n# LX06-DEMO-CTL: 暂停 => pause\n'
            '# LX06-DEMO-CTL: 播放{query} => play value={query}\n').encode()
        self.script = self.work / 'demo.sh'
        self.script.write_bytes(b'#!/bin/sh\n' + self.header + b'exit 2\n')
        self.script.chmod(0o600)
        self.initial = dict(opaque='fixture_private', model='retained', fixture_rec=self.encoded({
            'model_understanding': {'connections': [{'fixture': 'hidden'}], 'intent_connections': [],
                                    'extract_connections': []},
            'channels': {'local': {'mode': 'regex', 'wake_dispatch': 'direct',
                'connection_id': 'archived', 'prompt_override': 'Archived prompt'},
                'official': {'mode': 'regex', 'connection_id': 'archived-official'}}}).decode())
        self.put(self.initial)
        self.session = self.new_session()
        self.addCleanup(self.session.close)
        self.loaded = self.session.load()
        self.audits = 0

    def put(self, record):
        self.record.write_bytes(record if isinstance(record, bytes) else self.encoded(record))
        self.record.chmod(0o600)

    def new_session(self):
        return api.NativeRecognitionTransaction(self.library, self.work, self.script.name,
            field='fixture_rec', app='demo', resolve=api.Resolve(('ro_resolve', self.lib)),
            ready=api.Ready(('ro_ready', self.lib)))

    def audit(self, candidate):
        self.audits += 1
        self.assertNotIn('fixture_private', json.dumps(candidate))
        # Check the real original lock is held even for preview/no-op.
        with (self.store / '.lock').open('rb') as lock:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True  # no runtime caps/business grant

    def edit(self, changes=None, **kwargs):
        return self.session.edit_recognition(changes or {}, kwargs.pop('audit', self.audit), **kwargs)

    def policy(self):
        return json.loads(json.loads(self.record.read_bytes())['fixture_rec'])

    @staticmethod
    def ctl(values):
        return dict(action='ctl-save', body=dict(version=1, values=values))

    def assert_refused(self, result, rc=-3):
        self.assertEqual(result['rc'], rc)
        self.assertIsNone(result['ctl'])
        self.assertIsNone(result['recognition'])
        self.assertEqual(list(self.store.glob('.demo.sh.*.new')), [])

    def test_loaded_view_readonly_private_arrays_and_values_stay_private(self):
        before = self.record.read_bytes()
        self.assertEqual(self.loaded['effective'], dict(local='regex', official='regex', dispatch='listen'))
        self.assertNotIn('hidden', json.dumps(self.loaded))
        self.assertNotIn('fixture_private', json.dumps(self.loaded))
        self.assertEqual(self.record.read_bytes(), before)

    def test_preview_same_lock_no_rename_no_revision_advance(self):
        before, inode = self.record.read_bytes(), self.record.stat().st_ino
        result = self.edit({'local.mode': 'off'}, preview=True)
        self.assertEqual(result['rc'], 0)
        self.assertEqual(result['recognition']['effective']['dispatch'], 'direct')
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (before, inode))
        self.assertEqual((self.lib.wo_count(0), self.lib.wo_count(1)), (0, 0))
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        self.assertEqual(self.audits, 2)

    def test_save_dirty_one_channel_preserves_other_and_opaque_arrays(self):
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        stored = json.loads(self.record.read_bytes())
        for key in ('opaque', 'model'):
            self.assertEqual(stored[key], self.initial[key])
        policy = self.policy(); old = json.loads(self.initial['fixture_rec'])
        self.assertEqual(policy['model_understanding'], old['model_understanding'])
        self.assertEqual(policy['channels']['official'], old['channels']['official'])
        self.assertEqual(policy['channels']['local'], dict(old['channels']['local'], mode='off', wake_dispatch='direct'))
        self.assertEqual(self.edit({'local.mode': 'regex'})['rc'], 0)  # no hidden load
        self.assertEqual(self.policy()['channels']['local']['wake_dispatch'], 'listen')

    def test_two_forms_stale_before_any_model_or_audit_and_reloads_explicitly(self):
        other = self.new_session();self.addCleanup(other.close);other.load()
        self.assertEqual(other.edit_recognition({'local.mode': 'off'}, lambda _: True)['rc'], 0)
        before = self.record.read_bytes();self.lib.rr_config(1, 0, 0)
        self.assert_refused(self.edit({'official.mode': 'off'}), -2)
        self.assertEqual((self.audits, self.lib.rr_stat(0), self.lib.rr_stat(1)), (0, 0, 0))
        self.assertEqual(self.record.read_bytes(), before)
        self.session.load()
        self.assertEqual(self.edit({'official.mode': 'off'})['rc'], 0)

    def test_other_hidden_field_change_rejects_before_review(self):
        self.put(dict(self.initial, opaque='later'))
        self.assert_refused(self.edit({'local.mode': 'off'}), -2)
        self.assertEqual(self.audits, 0)

    def test_missing_and_explicit_empty_are_distinct(self):
        self.record.unlink();self.session.load();self.put(b'{}')
        self.assert_refused(self.edit({'local.mode': 'off'}), -2)
        self.session.load();self.record.unlink()
        self.assert_refused(self.edit({'local.mode': 'off'}), -2)

    def test_one_transaction_can_fix_intermediate_invalid_combination(self):
        changes = dict(fixed_enabled=False, regex_enabled=False, model_enabled=True,
            **{'local.mode': 'model', 'local.connection_id': 'example', 'local.prompt_override': '',
               'official.mode': 'model', 'official.connection_id': 'example'})
        result = self.edit(changes, ctl=self.ctl({'LX06-DEMO-CTL': '暂停 => pause'}))
        self.assertEqual(result['rc'], 0)
        self.assertEqual(result['recognition']['effective'], dict(local='model', official='model', dispatch='listen'))
        self.assertEqual(self.lib.wo_count(1), 1)
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_bad_recognition_rolls_back_valid_ctl_and_bad_ctl_rolls_back_recognition(self):
        before = self.record.read_bytes()
        self.assert_refused(self.edit({'local.mode': 'model', 'local.connection_id': ''},
            ctl=self.ctl({'LX06-DEMO-CTL-TIMEOUT': 'end'})))
        self.assertEqual(self.record.read_bytes(), before)
        self.assert_refused(self.edit({'local.mode': 'off'}, ctl=self.ctl({'LX06-DEMO-CTL-TIMEOUT': 'bad'})), -1)
        self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual(self.lib.wo_count(1), 0)

    def test_ctl_restore_and_recognition_share_complete_candidate(self):
        self.assertEqual(self.edit({}, ctl=self.ctl({'LX06-DEMO-CTL-TIMEOUT': 'end'}))['rc'], 0)
        restore = dict(action='ctl-restore', body=dict(version=1, keys=['LX06-DEMO-CTL-TIMEOUT']))
        self.assertEqual(self.edit({'local.mode': 'off'}, ctl=restore)['rc'], 0)
        self.assertNotIn('LX06-DEMO-CTL-TIMEOUT', json.loads(json.loads(self.record.read_bytes()).get('lx06_ctl_v1', '{}')))

    def test_native_dirty_key_and_type_allowlist(self):
        before = self.record.read_bytes()
        for changes in ({'fixed_enabled': 1}, {'model_enabled': 'true'}, {'official.mode': 'direct'},
            {'local.wake_dispatch': 'direct'}, {'local.connection_id': []}, {'local.prompt_override': None},
            {'model_understanding': {}}, {'channels': {}}, {'unknown': True}, {'local.prompt_override': '\0'},
            {'local.prompt_override': '\ud800'}):
            with self.subTest(changes=repr(changes)):
                try:
                    result = self.edit(changes)
                except UnicodeEncodeError:  # invalid Unicode cannot cross host codec
                    continue
                self.assert_refused(result)
                self.assertEqual(self.record.read_bytes(), before)
        self.assertEqual(self.audits, 0)

    def test_raw_patch_duplicates_escaped_keys_utf8_nul_and_trailing_reject_atomically(self):
        before = self.record.read_bytes()
        for raw in (b'{"local.mode":"off","local.mode":"regex"}', b'{"local.\\u006dode":"off"}',
                b'{"local.prompt_override":"\\ud800"}', b'{"local.prompt_override":"\\u0000"}',
                b'{"local.prompt_override":"\xff"}', b'{}\0', b'{}{}', b'[]', b'{"fixed_enabled":1}'):
            with self.subTest(raw=raw):
                a, b = C.create_string_buffer(b'Z'*8193, 8193), C.create_string_buffer(b'Z'*8193, 8193)
                audit = api.ScopedAudit(lambda *_: 0)
                rc = self.session.lib.rec_owner_apply_loaded(self.session.dir, self.session.parent, self.session.entry,
                    self.session.name, self.session.revision, b'fixture_rec', b'demo', raw, len(raw), None, 0, 0, 0,
                    self.session._resolve, self.session._ready, None, audit, None, api.Gate(), None, a, b)
                self.assertEqual(rc, -3)
                self.assertEqual((a.raw, b.raw), (b'Z'*8193, b'Z'*8193))
                self.assertEqual(self.record.read_bytes(), before)

    def test_every_new_allocation_failure_is_atomic_and_private_blocks_are_wiped(self):
        changes = {'local.prompt_override': 'Fixture retained text'}
        self.lib.ro_fault(0)
        self.assertEqual(self.edit(changes, preview=True)['rc'], 0)
        allocations = self.lib.ro_memory(0)
        self.assertGreaterEqual(allocations, 5)
        self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))
        before = self.record.read_bytes()
        for index in range(1, allocations+1):
            with self.subTest(index=index):
                self.lib.ro_fault(index)
                result = self.edit(changes, preview=True)
                self.assertIn(result['rc'], (-1, -3))
                self.assertIsNone(result['ctl']);self.assertIsNone(result['recognition'])
                self.assertEqual(self.record.read_bytes(), before)
                self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))
        self.lib.ro_fault(0)
        self.assertEqual(self.edit(changes)['rc'], 0)
        self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))

    def test_absent_channel_seed_allocation_failures_keep_record_and_loaded_snapshot(self):
        self.put({});self.session.load()
        changes = {'local.prompt_override': 'Fixture archive'}
        self.lib.ro_fault(0)
        self.assertEqual(self.edit(changes, preview=True)['rc'], 0)
        allocations, peak = self.lib.ro_memory(0), self.lib.ro_memory(3)
        self.assertGreaterEqual(allocations, 8)
        self.assertGreater(peak, 0)
        before = self.record.read_bytes()
        for index in range(1, allocations+1):
            self.lib.ro_fault(index)
            self.assertIn(self.edit(changes, preview=True)['rc'], (-1, -3))
            self.assertEqual(self.record.read_bytes(), before)
            self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))
        self.lib.ro_fault(0)
        self.assertEqual(self.edit(changes)['rc'], 0)

    def test_new_fixture_macro_is_required(self):
        flags = [flag for flag in self.flags if flag != '-DLX06_RECOGNITION_OWNER_FIXTURE']
        result = subprocess.run([*flags, '-fsyntax-only', str(self.wrapper)], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'recognition owner is fixture-only', result.stderr)

    def test_archive_quotes_spaces_unicode_are_preserved_as_data(self):
        prompt = ' 示例 "甲" \\ $(example) `example`\n  ' + '测' * 64
        result = self.edit({'model_enabled': True, 'local.mode': 'model',
                           'local.connection_id': 'example', 'local.prompt_override': prompt})
        self.assertEqual(result['rc'], 0)
        self.assertEqual(self.policy()['channels']['local']['prompt_override'], prompt)
        self.assertEqual(result['recognition']['settings']['local']['prompt_override'], prompt)

    def test_absent_channel_field_edit_seeds_native_legacy_mode(self):
        self.put({});self.session.load()
        result = self.edit({'local.prompt_override': 'Retained archive'})
        self.assertEqual(result['rc'], 0)
        self.assertEqual(self.policy()['channels']['local'], dict(mode='regex', prompt_override='Retained archive'))
        self.assertEqual(result['recognition']['effective']['official'], 'regex')

    def test_empty_patch_does_not_materialize_or_normalize_record(self):
        before, inode = self.record.read_bytes(), self.record.stat().st_ino
        self.assertEqual(self.edit()['rc'], 0)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (before, inode))
        self.record.unlink();self.session.load();self.assertEqual(self.edit()['rc'], 0)
        self.assertFalse(self.record.exists())

    def test_full_8192_record_noop_and_encoded_growth_refusal(self):
        row = dict(opaque='x', fixture_rec=self.encoded({'channels': {'local': {'mode': 'off'}}}).decode())
        row['opaque'] += 'x' * (8192 - len(self.encoded(row)))
        self.put(row);self.session.load();before = self.record.read_bytes()
        self.assertEqual(len(before), 8192)
        self.assertEqual(self.edit({'local.mode': 'off'})['rc'], 0)
        self.assertEqual(self.record.read_bytes(), before)
        self.assert_refused(self.edit({'local.prompt_override': '"' * 20}))
        self.assertEqual(self.record.read_bytes(), before)

    def test_fsync_rename_failures_keep_snapshot_and_uncertainty_requires_load(self):
        before = self.record.read_bytes()
        for fault in (1, 3):
            self.lib.wo_fault(fault)
            self.assert_refused(self.edit({'local.mode': 'off'}), -1)
            self.assertEqual(self.record.read_bytes(), before)
        self.lib.wo_fault(2)
        self.assert_refused(self.edit({'local.mode': 'off'}), 1)
        self.assertEqual(self.policy()['channels']['local']['mode'], 'off')
        self.lib.wo_fault(0)
        self.assert_refused(self.edit({'local.mode': 'regex'}), -2)
        self.session.load();self.assertEqual(self.edit({'local.mode': 'regex'})['rc'], 0)

    def test_audit_false_exception_or_truthy_refuses_and_keeps_both_fields(self):
        before = self.record.read_bytes()
        def raises(_):
            raise RuntimeError('fixture_private')
        for check in (lambda _: False, lambda _: 1, raises):
            self.assert_refused(self.edit({'local.mode': 'off'}, audit=check))
            self.assertEqual(self.record.read_bytes(), before)

    def test_dependency_revoked_during_audit_is_revalidated_before_rename(self):
        before = self.record.read_bytes()
        def revoke(candidate):
            self.audit(candidate);self.lib.rr_config(0, 0, 0);return True
        self.assert_refused(self.edit({'model_enabled': True, 'local.mode': 'model',
            'local.connection_id': 'example', 'local.prompt_override': ''}, audit=revoke))
        self.assertEqual(self.record.read_bytes(), before)

    def test_last_gate_changes_record_script_or_lock(self):
        for target in ('record', 'script', 'lock'):
            with self.subTest(target=target):
                self.session.load();before = self.record.read_bytes();calls = 0
                def gate():
                    nonlocal calls
                    calls += 1
                    if calls == 2:
                        if target == 'record':
                            self.put(dict(self.initial, opaque='changed'))
                        elif target == 'script':
                            self.script.write_bytes(self.script.read_bytes() + b'# changed\n')
                        else:
                            (self.store / '.lock').unlink()
                            (self.store / '.lock').touch(mode=0o600)
                    return True
                self.assert_refused(self.edit({'local.mode': 'off'}, gate=gate), -2)
                self.assertEqual(calls, 2)
                if target != 'record':
                    self.assertEqual(self.record.read_bytes(), before)

    def test_reentrant_edit_load_and_close_refuse_during_audit(self):
        def reenter(candidate):
            for call in (lambda: self.edit({'official.mode': 'off'}), self.session.load, self.session.close):
                with self.assertRaisesRegex(Invalid, 'owner_session_unavailable'):
                    call()
            return self.audit(candidate)
        self.assertEqual(self.edit({'local.mode': 'off'}, audit=reenter)['rc'], 0)

    def test_composed_session_cannot_fall_back_to_inherited_ctl_writer(self):
        before = self.record.read_bytes()
        with self.assertRaisesRegex(Invalid, 'recognition_composed_entry_required'):
            self.session.write(self.ctl({'LX06-DEMO-CTL-TIMEOUT': 'end'}), self.audit)
        self.assertEqual(self.record.read_bytes(), before)

    def test_failed_projection_load_keeps_previous_private_revision(self):
        before = self.session.revision.value
        self.put(dict(self.initial, fixture_rec='{"recognition":{"fixed_enabled":false,"regex_enabled":false}}'))
        with self.assertRaises(Invalid):
            self.session.load()
        self.assertEqual(self.session.revision.value, before)
        self.assert_refused(self.edit({'local.mode': 'off'}), -2)

    def test_real_node_two_forms_native_preview_save_no_lock_outside_cas(self):
        other = self.new_session();self.addCleanup(other.close)
        hosts = [LoadedFormHost(self, self.session), LoadedFormHost(self, other)]
        node = shutil.which('node') or shutil.which('node.exe');self.assertIsNotNone(node)
        driver = Path(__file__).with_name('recognition_owner_integration.cjs')
        filename = str(driver)
        if node.endswith('.exe'):
            filename = subprocess.check_output(['wslpath', '-w', filename], text=True).strip()
        process = subprocess.Popen([node, filename], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding='utf-8')
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        self.addCleanup(process.stdout.close);self.addCleanup(process.stderr.close)
        selector = selectors.DefaultSelector();self.addCleanup(selector.close)
        selector.register(process.stdout, selectors.EVENT_READ)
        deadline = time.monotonic()+30;done = None
        while time.monotonic()<deadline:
            self.assertTrue(selector.select(max(0, deadline-time.monotonic())), 'Node RPC timed out')
            line = process.stdout.readline()
            if not line:
                break
            request = json.loads(line)
            if request.get('done'):
                done = request;break
            try:
                reply = dict(ok=True, result=hosts[request['page']].call(request['kind'], request.get('payload')))
            except Exception:
                reply = dict(ok=False, error='fixture_refused')
            process.stdin.write(json.dumps(reply, ensure_ascii=False)+'\n');process.stdin.flush()
        process.stdin.close();process.wait(timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr.read())
        process.stdout.close();process.stderr.close()
        self.assertEqual(done, dict(done=True, loaded_owner='passed', runtime_authorized=False))
        self.assertEqual(sum(host.commits for host in hosts), 3)
        self.assertEqual(json.loads(self.record.read_bytes())['opaque'], 'fixture_private')
        self.assertEqual(self.lib.rec_test_calls(), 0)

    def test_plain_and_sanitized_native_cycles(self):
        for runner in self.runners:
            result = subprocess.run([str(runner), str(self.work)], capture_output=True,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((result.returncode, result.stderr), (0, b''), result.stdout.decode(errors='replace'))
            self.assertIn(b'40 recognition owner cycles', result.stdout)


if __name__ == '__main__':
    unittest.main()
