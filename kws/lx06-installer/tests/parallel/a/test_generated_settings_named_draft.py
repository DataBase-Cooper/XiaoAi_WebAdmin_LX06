"""Full named source + dual-directory catalog around original generated saves."""
import ctypes as C
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import unittest

import test_generated_settings_draft as prior
import test_ctl_helper_draft as helper

DRAFT = prior.DRAFT
Event = prior.Event


class GeneratedSettingsNamed(unittest.TestCase):
    build = prior.GeneratedSettings.__dict__['build']
    run_patch = prior.GeneratedSettings.__dict__['run_patch']
    arguments = staticmethod(prior.GeneratedSettings.arguments)
    encoded = staticmethod(prior.GeneratedSettings.encoded)
    outer = prior.GeneratedSettings.outer

    @classmethod
    def setUpClass(cls):
        prior.GeneratedSettings.setUpClass.__func__(cls)
        old = cls.lib
        cls.inherited_commands = list(cls.commands)
        base = cls.work/'named-base'
        base.mkdir()
        (base/'script-settings.c').write_bytes(helper.ORIGINAL.read_bytes())
        result = subprocess.run(['patch', '--batch', '--fuzz=0', '-p1', '-i', str(DRAFT/'helper.patch')],
            cwd=base, capture_output=True)
        if result.returncode:
            raise AssertionError(result.stdout+result.stderr)
        spec = importlib.util.spec_from_file_location('named_settings_prepare', DRAFT/'prepare-generated-settings-named.py')
        cls.named_preparer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.named_preparer)
        cls.named_dir = base/'named'
        cls.named_composition = cls.named_preparer.prepare(base/'script-settings.c', cls.named_dir)
        (cls.work/'test-generated-settings-named.c').write_bytes((DRAFT/'test-generated-settings-named.c').read_bytes())
        cls.flags += [*cls.named_composition['flags'], '-I'+str(cls.named_dir), '-Wno-unused-function']
        cls.sources[1] = str(cls.work/'test-generated-settings-named.c')
        cls.commands, cls.runners, cls.outputs, cls.methods = [], [], [], []
        for name, extra in [('named.so', ['-shared', '-fPIC', '-Wl,-z,defs']),
                ('named-normal', ['-DGENERATED_NAMED_RUNNER']),
                ('named-sanitized', ['-DGENERATED_NAMED_RUNNER', '-O1', '-g',
                    '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
            command = [*cls.flags, *extra, *cls.sources, '-o', str(cls.work/name)]
            run = subprocess.run(command, capture_output=True, text=True)
            if run.returncode:
                raise AssertionError(run.stdout+run.stderr)
            cls.commands.append(command)
            if name.endswith('.so'):
                cls.lib = C.CDLL(str(cls.work/name))
            else:
                cls.runners.append(cls.work/name)
        for name in ('gs_test_config', 'gs_test_stat', 'gs_test_pending', 'gs_test_open',
                     'gs_test_close', 'gs_test_match', 'gs_test_view', 'gs_test_counts', 'gs_test_save', 'rr_stat'):
            a, b = getattr(old, name), getattr(cls.lib, name)
            b.argtypes, b.restype = a.argtypes, a.restype
        cls.lib.gsn_test_save.argtypes = [C.POINTER(C.c_char_p), C.c_int, C.c_char_p,
            C.POINTER(prior.generator._Field), C.c_size_t,
            C.POINTER(prior.generator._Candidate), C.c_size_t, C.c_int]
        cls.lib.gsn_test_after.argtypes = [C.c_int, C.c_int]

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('LX06_GENERATED_NAMED_REPORT')
        if report:
            dest = Path(report).parent/'generated'
            dest.mkdir(exist_ok=True)
            for parent in (cls.work/'gate', cls.named_dir):
                target = dest/parent.name
                target.mkdir(exist_ok=True)
                for p in parent.iterdir():
                    if p.is_file():
                        (target/p.name).write_bytes(p.read_bytes())
            for name in [*cls.composition['generated_sha256'], 'generated-settings-expected.generated.h', 'script-settings.c']:
                (dest/name).write_bytes((cls.work/name).read_bytes())
            Path(report).write_text(json.dumps(dict(methods=cls.methods, native=cls.outputs,
                composition=cls.composition, named_composition=cls.named_composition,
                commands=cls.commands, inherited_commands=cls.inherited_commands,
                artifacts={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [cls.work/'named.so', *cls.runners]},
                fixture_only=True, integrated=False), indent=2)+'\n')

    def setUp(self):
        prior.GeneratedSettings.setUp(self)
        self.lib.gsn_test_after(0, 0)
        self.case = self.work/'named-case'
        self.case.mkdir(mode=0o700, exist_ok=True)
        self.temporary, self.persistent, self.metadata, self.wake, self.locks = [
            self.case/n for n in ('temporary', 'persistent', 'metadata', 'wake', 'locks')]
        for root in (self.temporary, self.persistent, self.metadata, self.wake, self.locks):
            root.mkdir(mode=0o700, exist_ok=True)
            for p in root.iterdir():
                p.unlink()
        self.script = self.persistent/'demo.sh'
        self.body = self.declaration.header().encode()+b'#!/bin/sh\n# complete synthetic executable tail\nexit 0\n'
        self.put(self.script, self.body)
        self.put(self.temporary/'demo.sh', b'# synthetic shadow\n')
        self.put(self.persistent/'peer.sh', b'# synthetic persistent peer\n')
        self.put(self.temporary/'peer.sh', b'# synthetic temporary peer\n')
        self.put(self.metadata/'.appmeta', b'peer.sh|1\ndemo.sh|2\n')
        self.put(self.wake/'wakeword.conf', b'# synthetic wake\n')
        self.put(self.locks/'lx06-ww-mutate.lock', b'')
        self.put(self.store/'.lock', b'')
        self.put(self.store/'peer.sh.json', b'{"opaque":"peer_value"}')
        self.put(self.record, b'{"opaque":"kept"}')
        self.event = Event()
        self.callback_errors = []

    def tearDown(self):
        self.assertEqual(self.lib.gsn_test_idle(), 1)
        self.assertEqual(self.callback_errors, [])
        self.methods.append(self.id())

    @staticmethod
    def put(path, data):
        path.write_bytes(data)
        path.chmod(0o600)

    def paths(self, selected=None):
        selected = selected or self.script.parent
        return [str(p) for p in (self.temporary, self.persistent, self.metadata,
            self.wake, self.locks, selected, self.script)]

    def save(self, operation=0, payload=None, rc=0, paths=None, missing_owner=False):
        if payload is None:
            payload = [{}, {'version': 1, 'values': {'LX06-QISHUI-CTL-WINDOW-START-MS': '6500'}},
                {'version': 1, 'keys': ['LX06-QISHUI-CTL-WINDOW-START-MS']}, {}][operation]
        raw = payload if isinstance(payload, bytes) else self.encoded(payload)
        args = (C.c_char_p*7)(*(p.encode() for p in (paths or self.paths())))
        before = len(os.listdir('/proc/self/fd'))
        result = self.lib.gsn_test_save(args, operation, raw, self.fields, len(self.fields),
            self.candidates, len(self.candidates), missing_owner)
        self.assertEqual(result, rc)
        self.assertEqual(len(os.listdir('/proc/self/fd')), before)
        self.assertFalse(list(self.store.glob('.*.new')))
        return result

    def on_owner(self, action, at=1):
        def event(n):
            try:
                if n == at:
                    action()
            except BaseException as error:
                self.callback_errors.append(str(error))
                return 1
            return 0
        self.event = Event(event)
        self.lib.gs_test_config(0, 0, self.event)

    def test_four_operations_preserve_full_sources_and_retained_record(self):
        sources = {p: p.read_bytes() for root in (self.temporary, self.persistent, self.metadata, self.wake)
                   for p in root.iterdir()}
        for operation in range(4):
            self.lib.gs_test_config(0, 0, Event())
            self.save(operation)
            self.assertEqual(self.lib.gs_test_stat(0), 1)
            self.assertEqual(self.lib.gs_test_stat(1), 4)
            self.assertEqual(json.loads(self.record.read_bytes())['opaque'], 'kept')
        self.assertEqual(sources, {p: p.read_bytes() for p in sources})
        self.assertNotIn('lx06_ctl_v1', json.loads(self.record.read_bytes()))

    def test_selected_complete_body_changed_on_each_owner_check_refuses(self):
        for at in range(1, 5):
            self.put(self.script, self.body)
            before = self.record.read_bytes()
            self.on_owner(lambda: self.script.write_bytes(self.body+b'# changed tail\n'), at)
            self.save(1, rc=-1)
            self.assertEqual(self.record.read_bytes(), before)

    def test_peer_shadow_metadata_and_full_peer_record_changes_refuse(self):
        for path in (self.temporary/'peer.sh', self.persistent/'peer.sh',
                self.temporary/'demo.sh', self.metadata/'.appmeta', self.store/'peer.sh.json'):
            original = path.read_bytes()
            for at in (1, 4):
                self.put(path, original)
                before = self.record.read_bytes()
                self.on_owner(lambda: path.write_bytes(original+b' '), at)
                self.save(1, rc=-1)
                self.assertEqual(self.record.read_bytes(), before)
            self.put(path, original)

    def test_prior_header_fd_transaction_allows_peer_change_new_composition_refuses(self):
        peer = self.temporary/'peer.sh'
        original = peer.read_bytes()
        payload = self.encoded({'version': 1, 'values': {'LX06-QISHUI-CTL-WINDOW-START-MS': '6500'}})
        self.on_owner(lambda: peer.write_bytes(original+b'# changed\n'))
        with self.script.open('rb') as source:
            dirfd = os.open(self.store, os.O_DIRECTORY|os.O_RDONLY)
            lock = os.open(self.store/'.lock', os.O_WRONLY)
            try:
                self.assertEqual(self.lib.gs_test_save(dirfd, lock, source.fileno(), payload,
                    self.fields, len(self.fields), self.candidates, len(self.candidates), 0, 1), 0)
            finally:
                os.close(lock)
                os.close(dirfd)
        self.assertIn('6500', self.record.read_text())
        self.put(peer, original)
        self.put(self.record, b'{"opaque":"kept"}')
        before = self.record.read_bytes()
        self.on_owner(lambda: peer.write_bytes(original+b'# changed\n'))
        self.save(1, rc=-1)
        self.assertEqual(self.record.read_bytes(), before)

    def test_catalog_membership_capacity_and_stale_metadata_refuse(self):
        before = self.record.read_bytes()
        self.on_owner(lambda: self.put(self.temporary/'added.sh', b'# added\n'))
        self.save(1, rc=-1)
        self.lib.gs_test_config(0, 0, Event())
        self.put(self.metadata/'.appmeta', b'missing.sh|1\n')
        self.save(1, rc=-1)
        self.put(self.metadata/'.appmeta', b'peer.sh|1\ndemo.sh|2\n')
        for n in range(31):
            self.put(self.temporary/('extra%d.sh'%n), b'# extra\n')
        self.save(1, rc=-1)
        self.assertEqual(self.record.read_bytes(), before)

    def test_same_bytes_replacement_and_permission_change_refuse(self):
        for mode in ('replace', 'chmod', 'unlink'):
            self.put(self.script, self.body)
            def mutate():
                if mode == 'replace':
                    replacement = self.persistent/'replacement'
                    self.put(replacement, self.body)
                    replacement.replace(self.script)
                elif mode == 'chmod':
                    self.script.chmod(0o640)
                else:
                    self.script.unlink()
            self.on_owner(mutate)
            before = self.record.read_bytes()
            self.save(1, rc=-1)
            self.assertEqual(self.record.read_bytes(), before)

    def test_original_noop_reupload_retains_inode_and_user_bytes(self):
        raw = self.outer(overrides={'小爱通道唤醒词': '', 'LX06-QISHUI-BARGEIN': ''},
            opaque='user value')
        self.put(self.record, raw)
        before = self.record.stat().st_ino
        self.save(3)
        self.assertEqual((self.record.read_bytes(), self.record.stat().st_ino), (raw, before))

    def test_named_save_readback_uses_full_generated_defaults_and_original_matcher(self):
        self.save(1, {'version': 1, 'values': {'小爱通道唤醒词': '测试{query}',
            'LX06-LOCAL-CHANNEL': '', 'LX06-QISHUI-CTL': '测试{query} => play query={query}'}})
        raw = self.record.read_bytes()
        out = C.c_void_p()
        with self.script.open('rb') as f:
            self.assertEqual(self.lib.gs_test_open(f.fileno(), raw, len(raw), self.fields,
                len(self.fields), self.candidates, len(self.candidates), C.byref(out)), 0)
        try:
            counts, used = (C.c_size_t*4)(), C.c_size_t()
            self.assertEqual(self.lib.gs_test_counts(out, counts, C.byref(used)), 0)
            self.assertEqual(list(counts), [1, 0, 224, 1])
            for scope in (0, 3):
                result = prior.prior.Recognition()
                self.assertEqual(self.lib.gs_test_match(out, scope, '测试 A B，C！'.encode(), C.byref(result)), 0)
                self.assertEqual(result.status, 2)
                self.assertEqual(result.match.vars[0].value, 'A B，C'.encode())
        finally:
            self.lib.gs_test_close(out)

    def test_complete_record_8192_exact_and_overflow_preserves_old_bytes(self):
        raw = b'{"opaque":"'+b'x'*(8192-len(b'{"opaque":""}'))+b'"}'
        self.assertEqual(len(raw), 8192)
        self.put(self.record, raw)
        self.save(3)
        self.assertEqual(self.record.read_bytes(), raw)
        self.lib.gs_test_config(0, 0, Event())
        self.save(1, rc=-1)  # added key would exceed the WHOLE record budget
        self.assertEqual(self.record.read_bytes(), raw)

    def test_policy_model_callbacks_keep_containing_owner_context(self):
        self.save(0, {'model_understanding': {'enabled': True},
            'channels': {'official': {'mode': 'model', 'connection_id': 'example'}}})
        self.assertGreater(self.lib.rr_stat(0), 0)
        self.assertGreater(self.lib.rr_stat(1), 0)
        self.assertEqual(self.lib.gs_test_stat(0), 1)

    def test_reentry_revokes_outer_transaction(self):
        args = (C.c_char_p*7)(*(p.encode() for p in self.paths()))
        result = []
        self.on_owner(lambda: result.append(self.lib.gsn_test_save(args, 3, b'{}', self.fields,
            len(self.fields), self.candidates, len(self.candidates), 0)))
        before = self.record.read_bytes()
        self.save(1, rc=-1)
        self.assertEqual(result, [-1])
        self.assertEqual(self.record.read_bytes(), before)

    def test_unsafe_named_target_and_peer_nodes_refuse(self):
        for target in (self.script, self.temporary/'peer.sh'):
            data = target.read_bytes()
            target.unlink()
            target.symlink_to(self.temporary/'demo.sh')
            before = self.record.read_bytes()
            self.save(1, rc=-1)
            self.assertEqual(self.record.read_bytes(), before)
            target.unlink()
            self.put(target, data)

    def test_full_ancestor_replacement_refuses_even_with_open_descriptors(self):
        parked = self.case/'persistent-parked'
        def replace():
            self.persistent.rename(parked)
            self.persistent.mkdir(mode=0o700)
        self.on_owner(replace)
        before = self.record.read_bytes()
        try:
            self.save(1, rc=-1)
            self.assertEqual(self.record.read_bytes(), before)
        finally:
            self.persistent.rmdir()
            parked.rename(self.persistent)

    def test_pending_v1_v2_and_bad_envelopes_before_owner_and_parse(self):
        for version in (1, 2, 3):
            if version < 3:
                encoded = C.create_string_buffer(8193)
                self.assertEqual(self.lib.gs_test_pending(version, encoded), 0)
                raw = self.encoded({'lx06_extension_intent_v1': encoded.value.decode()})
            else:
                raw = b'{"lx06_extension_intent_v1":"bad"}'
            self.put(self.record, raw)
            for op in range(4):
                self.lib.gs_test_config(0, 0, Event())
                self.save(op, rc=-1)
                self.assertEqual(self.lib.gs_test_stat(0), 0)
                self.assertEqual(self.lib.gs_test_stat(1), 0)
                self.assertEqual(self.record.read_bytes(), raw)

    def test_missing_owner_lock_and_wake_lock_competition_refuse(self):
        before = self.record.read_bytes()
        self.save(missing_owner=True, rc=-1)
        for path in (self.store/'.lock', self.locks/'lx06-ww-mutate.lock'):
            with path.open('wb') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
                self.save(1, rc=-1)
        (self.store/'.lock').unlink()
        self.save(1, rc=-1)
        self.assertFalse((self.store/'.lock').exists())
        self.assertEqual(self.record.read_bytes(), before)

    def test_missing_new_and_changed_wake_dependencies_refuse(self):
        for name in ('wakeword.conf', 'official_xiaoai', 'official_bind'):
            path = self.wake/name
            self.on_owner(lambda: self.put(path, b'# changed wake\n'))
            self.save(1, rc=-1)

    def test_persistent_priority_and_temp_fallback(self):
        self.script = self.temporary/'demo.sh'
        self.put(self.script, self.body)
        self.save(1, rc=-1)  # existing persistent copy wins
        (self.persistent/'demo.sh').unlink()
        self.lib.gs_test_config(0, 0, Event())
        self.save(1)
        self.on_owner(lambda: self.put(self.persistent/'demo.sh', self.body))
        self.save(1, rc=-1)

    def test_source_changes_after_file_fsync_block_original_rename(self):
        before = self.record.read_bytes()
        self.on_owner(lambda: self.script.write_bytes(self.body+b'# changed after fsync\n'), at=101)
        self.lib.gsn_test_after(101, 0)
        self.save(1, rc=-1)
        self.assertEqual(self.record.read_bytes(), before)

    def test_postcommit_source_change_preserves_original_result(self):
        for fault in (0, 2):
            self.put(self.script, self.body)
            self.put(self.record, b'{"opaque":"kept"}')
            self.on_owner(lambda: self.script.write_bytes(self.body+b'# postcommit\n'), at=101)
            self.lib.gs_test_config(0, fault, self.event)
            self.lib.gsn_test_after(0, 101)
            self.save(1, rc=1 if fault else 0)
            self.assertIn('6500', self.record.read_text())

    def test_original_file_fsync_and_rename_failures_preserve_old_record(self):
        for fault in (1, 3):
            before = self.record.read_bytes()
            self.lib.gs_test_config(0, fault, Event())
            self.save(1, rc=-1)
            self.assertEqual(self.record.read_bytes(), before)

    def test_full_script_64k_exact_and_overflow_no_truncation(self):
        self.put(self.script, self.body+b'#'+b'x'*(65536-len(self.body)-2)+b'\n')
        self.assertEqual(self.script.stat().st_size, 65536)
        self.save(3)
        self.script.write_bytes(self.script.read_bytes()+b'\n')
        self.lib.gs_test_config(0, 0, Event())
        self.save(3, rc=-1)
        self.assertEqual(self.lib.gs_test_stat(0), 0)

    def test_native_repeated_success_and_owner_refusal_sanitized(self):
        for binary in self.runners:
            run = subprocess.run([str(binary), *self.paths()], capture_output=True, timeout=60,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual(run.returncode, 0, run.stdout+run.stderr)
            self.assertEqual(run.stderr, b'')
            self.outputs.append(dict(binary=binary.name, stdout=run.stdout.decode()))

    def test_preparer_refuses_existing_symlinked_and_non_tmp_destination(self):
        with self.assertRaises(ValueError):
            self.named_preparer.prepare(self.work/'named-base/script-settings.c', self.named_dir)
        link = self.work/'named-link'
        link.symlink_to(self.named_dir, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.named_preparer.prepare(self.work/'named-base/script-settings.c', link/'new')
        with self.assertRaises(ValueError):
            self.named_preparer.prepare(self.work/'named-base/script-settings.c', Path('/var/tmp/not-created'))

    def test_materializer_pin_drift_refuses_before_output_creation(self):
        name = next(iter(self.named_preparer.PINS))
        pin = self.named_preparer.PINS[name]
        destination = self.work/'named-base/rejected-pin'
        try:
            self.named_preparer.PINS[name] = '0'*64
            with self.assertRaises(ValueError):
                self.named_preparer.prepare(self.work/'named-base/script-settings.c', destination)
        finally:
            self.named_preparer.PINS[name] = pin
        self.assertFalse(destination.exists())

    def test_new_entry_refuses_compilation_without_fixture_macro(self):
        flags = [f for f in self.flags if f != '-DLX06_GENERATED_SETTINGS_NAMED_FIXTURE']
        run = subprocess.run([*flags, '-fsyntax-only', *self.sources], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b'named generated settings is fixture-only', run.stderr)


if __name__ == '__main__':
    unittest.main()
