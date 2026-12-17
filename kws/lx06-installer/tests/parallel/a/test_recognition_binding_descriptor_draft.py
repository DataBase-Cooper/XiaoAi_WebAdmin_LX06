"""Descriptor acquisition failure cleans only the original live binding inode."""
import ctypes as C
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import unittest

import test_recognition_unbind_draft as save
import test_recognition_uninstall_binding_draft as uninstall

DRAFT = save.DRAFT
Event = C.CFUNCTYPE(None, C.c_int)


def descriptor_build(cls, kind):
    raw = cls.wrapper.read_text()
    if kind == 'uninstall':
        marker = '#include "test-recognition-uninstall.c"'
        if raw.count(marker) != 1:
            raise AssertionError('uninstall unlink wrapper drift')
        raw = raw.replace(marker, '#define __wrap_unlinkat bd_prior_unlinkat\n' + marker +
                          '\n#undef __wrap_unlinkat')
        raw += '\n#define BD_UNINSTALL\n'
    raw += '#include "test-binding-descriptor.c"\n#include "test-binding-descriptor-native.c"\n'
    cls.wrapper = cls.work / ('descriptor-' + kind + '.c')
    cls.wrapper.write_text(raw)
    cls.sources[1] = str(cls.wrapper)
    cls.flags += ['-Wl,--wrap=fcntl,--wrap=close,--wrap=unlinkat']
    cls.build('descriptor-' + kind + '.so', ['-shared', '-fPIC', '-Wl,-z,defs'])
    cls.descriptor_library = cls.work / ('descriptor-' + kind + '.so')
    cls.descriptor_runners = []
    cls.descriptor_outputs = []
    for name, flags in [('descriptor-' + kind + '-runner', []),
                        ('descriptor-' + kind + '-sanitized', ['-O1', '-g',
                         '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])]:
        cls.build(name, ['-DBD_' + ('SAVE' if kind == 'save' else 'UNINSTALL') + '_RUNNER', *flags])
        cls.descriptor_runners.append(cls.work / name)
    report = os.environ.get('LX06_BINDING_DESCRIPTOR_' + kind.upper() + '_REPORT')
    if report:
        def publish():
            artifacts = [cls.wrapper, cls.descriptor_library, *cls.descriptor_runners]
            artifacts += [cls.work / n for n in (('unbind-original.generated.h', 'wake-readers.generated.h')
                         if kind == 'save' else ('ub-original.generated.h', 'ub-readers.generated.h',
                                                 'web-uninstall.generated.h'))]
            Path(report).write_text(json.dumps(dict(
                kind=kind, original_binding_sha256=cls.pins if kind == 'save' else cls.binding_pins,
                build_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts},
                actually_executed_runners=cls.descriptor_outputs), indent=2) + '\n')
        cls.addClassCleanup(publish)


class DescriptorChecks:
    def configure_descriptor(self, mode=1, remove_fault=False):
        self.lib.bd_config.argtypes = [C.c_char_p, C.c_int, C.c_int]
        self.lib.bd_callback.argtypes = [Event]
        self.lib.bd_value.argtypes = [C.c_int]
        self.lib.bd_config(os.fsencode(self.wake), mode, remove_fault)

    def descriptor_values(self):
        return [self.lib.bd_value(i) for i in range(8)]

    def check_locks(self):
        for p in (self.lock, self.store / '.lock'):
            with p.open('rb') as f:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def fail_descriptor(self, mode=1, replacement=None, remove_fault=False):
        self.configure_descriptor(mode, remove_fault)
        errors = []
        foreign = []
        temp, held = self.wake / 'official_bind.tmp', self.wake / 'displaced.tmp'

        @Event
        def event(stage):
            try:
                self.assertEqual(stage, 3000)
                self.check_locks()
                if replacement in ('empty', 'text', 'symlink', 'hardlink', 'fifo', 'directory'):
                    temp.rename(held)
                    if replacement in ('empty', 'text'):
                        temp.write_bytes(b'' if replacement == 'empty' else b'foreign')
                        temp.chmod(0o600)
                    elif replacement == 'symlink':
                        temp.symlink_to(self.binding)
                    elif replacement == 'hardlink':
                        os.link(self.binding, temp)
                    elif replacement == 'fifo':
                        os.mkfifo(temp, 0o600)
                    else:
                        temp.mkdir(mode=0o700)
                    foreign.append(temp.lstat())
                elif replacement == 'missing':
                    temp.unlink()
                elif replacement == 'mutated':
                    temp.write_bytes(b'changed own inode')
                elif replacement == 'cancel':
                    self.cancel_during_descriptor()
            except BaseException as e:
                errors.append(e)

        self.lib.bd_callback(event)
        try:
            limit = resource.getrlimit(resource.RLIMIT_NOFILE)
            before = self.binding.read_bytes(), self.binding.stat().st_ino
            self.perform_descriptor()
            self.assertEqual(resource.getrlimit(resource.RLIMIT_NOFILE), limit)
            if errors:
                raise errors[0]
            expected = errno.ENFILE if mode == 2 else errno.EMFILE
            values = self.descriptor_values()
            self.assertEqual(values[:3], [1, expected, expected])
            self.assertEqual(values[3:], [int(remove_fault), int(bool(foreign)), int(mode == 3),
                             int(not foreign and replacement != 'missing'), 0])
            self.assertEqual((self.binding.read_bytes(), self.binding.stat().st_ino), before)
            if foreign:
                self.assertEqual(temp.lstat(), foreign[0])
            elif remove_fault:
                self.assertTrue(temp.is_file())
            else:
                self.assertFalse(temp.exists())
            self.assertEqual(self.lib.rec_test_calls(), 0)
            self.assert_descriptor_released()
        finally:
            self.lib.bd_callback(Event())

    def test_emfile_cleans_created_temp_and_new_explicit_request_can_reconcile(self):
        self.fail_descriptor()
        self.reconcile_descriptor()

    def test_enfile_cleans_created_temp_and_preserves_failure_errno(self):
        self.fail_descriptor(mode=2)

    def test_kernel_fd_exhaustion_cleans_without_allocating_and_restores_limit(self):
        self.fail_descriptor(mode=3)
        self.reconcile_descriptor()

    def test_empty_and_text_replacements_survive(self):
        for kind in ('empty', 'text'):
            with self.subTest(kind=kind):
                self.reset_descriptor_case()
                self.fail_descriptor(replacement=kind)

    def test_symlink_hardlink_fifo_directory_replacements_survive(self):
        for kind in ('symlink', 'hardlink', 'fifo', 'directory'):
            with self.subTest(kind=kind):
                self.reset_descriptor_case()
                self.fail_descriptor(replacement=kind)

    def test_missing_temp_is_not_recreated(self):
        self.fail_descriptor(replacement='missing')

    def test_modified_original_inode_is_still_owned_for_cleanup(self):
        self.fail_descriptor(replacement='mutated')

    def test_failed_cleanup_keeps_partial_outcome_and_original_errno(self):
        self.fail_descriptor(remove_fault=True)

    def test_cancelled_request_still_cleans_only_its_created_temp(self):
        self.fail_descriptor(replacement='cancel')

    def test_plain_and_sanitized_descriptor_cycles(self):
        for runner in self.descriptor_runners:
            self.prepare_descriptor_runner()
            result = subprocess.run([str(runner), *self.descriptor_runner_args()],
                capture_output=True, text=True, timeout=90,
                env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1:halt_on_error=1',
                         UBSAN_OPTIONS='halt_on_error=1'))
            self.assertEqual((result.returncode, result.stderr), (0, ''), result.stdout + result.stderr)
            self.assertIn('cases=240 kernel_EMFILE=20 foreign_preserved=1', result.stdout)
            self.descriptor_outputs.append(dict(name=runner.name, stdout=result.stdout.strip(), stderr=''))
            print(runner.name + ': ' + result.stdout.strip(), flush=True)


class BindingDescriptorSave(DescriptorChecks, unittest.TestCase):
    build = save.RecognitionUnbind.__dict__['build']
    run_patch = save.RecognitionUnbind.__dict__['run_patch']
    for _name in ('peer', 'policy', 'audit', 'meta_write', 'new_session', 'apply', 'reload', 'assert_free'):
        locals()[_name] = getattr(save.RecognitionUnbind, _name)

    @classmethod
    def setUpClass(cls):
        save.RecognitionUnbind.setUpClass.__func__(cls)
        args = cls.lib.ru_fixture_apply.argtypes
        descriptor_build(cls, 'save')
        cls.library = cls.descriptor_library
        cls.lib = C.CDLL(str(cls.library))
        cls.lib.ru_fixture_apply.argtypes = args
        cls.lib.rr_config.argtypes = [C.c_int] * 3
        cls.lib.rc_io_fault.argtypes = [C.c_char_p, C.c_int]
        cls.lib.ru_io_config.argtypes = [C.c_char_p, C.c_int]

    def setUp(self):
        save.RecognitionUnbind.setUp(self)
        self.configure_descriptor()
        self.descriptor_cancelled = False

    def reset_descriptor_case(self):
        self.setUp()

    def cancel_during_descriptor(self):
        self.descriptor_cancelled = True

    def perform_descriptor(self):
        result, receipt, _ = self.apply({'official.mode': 'off'}, gate=lambda: not self.descriptor_cancelled)
        self.assertEqual((result, receipt['settings_result'], receipt['required'], receipt['attempted'],
                          receipt['binding_result']), (2, 0, 1, 1, -1))
        self.assertIn(b'off', self.record.read_bytes())
        self.assertLess(self.apply()[0], 0)  # loaded session invalidated, never retry it

    def assert_descriptor_released(self):
        self.assert_free()
        self.assertEqual((self.lib.ro_memory(1), self.lib.ro_memory(2)), (0, 0))

    def reconcile_descriptor(self):
        self.configure_descriptor(mode=0)
        self.reload()
        self.assertEqual(self.apply()[0], 0)
        self.assertEqual(self.binding.read_bytes(), b'')

    def prepare_descriptor_runner(self):
        self.configure_descriptor(mode=0)

    def descriptor_runner_args(self):
        return [str(self.work)]


class BindingDescriptorUninstall(DescriptorChecks, unittest.TestCase):
    build = uninstall.RecognitionUninstallBinding.__dict__['build']
    run_patch = uninstall.RecognitionUninstallBinding.__dict__['run_patch']
    for _name in ('seed', 'configure', 'callbacks', 'begin', 'attempt', 'run_owner', 'response',
                  'state', 'peer', 'policy', 'receipt', 'assert_released'):
        locals()[_name] = getattr(uninstall.RecognitionUninstallBinding, _name)

    @classmethod
    def setUpClass(cls):
        uninstall.RecognitionUninstallBinding.setUpClass.__func__(cls)
        descriptor_build(cls, 'uninstall')
        cls.uninstall_library = cls.descriptor_library

    def setUp(self):
        uninstall.RecognitionUninstallBinding.setUp(self)
        self.configure_descriptor()

    def reset_descriptor_case(self):
        self.setUp()

    def cancel_during_descriptor(self):
        self.lib.uninst_cancel()

    def perform_descriptor(self):
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(self.lib.uninst_status(), 503)
        self.assertEqual(self.state(), (False, False, False, True))
        self.assertEqual(self.receipt()[1:6], [1, 1, 0, -1, -1])
        self.assertEqual(self.attempt(), (4, 777, 888))  # a used request cannot retry

    def assert_descriptor_released(self):
        self.assert_released()

    def reconcile_descriptor(self):
        self.configure_descriptor(mode=0)
        self.assertEqual(self.run_owner(), (0, 1, 0))
        self.assertEqual(self.binding.read_bytes(), b'')
        self.assertEqual(self.lib.uninst_status(), 200)

    def prepare_descriptor_runner(self):
        self.configure_descriptor(mode=0)
        for root in (self.uploads, self.persistent, self.metadata, self.logs, self.oldlogs, self.backup):
            shutil.rmtree(root)  # class-owned private TMP, never product paths

    def descriptor_runner_args(self):
        return []


if __name__ == '__main__':
    unittest.main()
