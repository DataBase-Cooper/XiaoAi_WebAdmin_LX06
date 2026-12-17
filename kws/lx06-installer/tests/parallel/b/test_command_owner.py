"""Original oneway session -> actual TASK delivery -> unique durable inbox receipt.

Offline decoder/owner composition; discovery authentication is a fixture seam.
No actual TLS, resource reaping, production registration or device acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]
INSTALLER = ROOT / 'kws/lx06-installer'
CONTRACT = INSTALLER / 'runtime/common/bridge-contract'
BRIDGE = INSTALLER / 'runtime/dialogue-core/bridge'


class CommandOwner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='lx06-command-owner-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work = Path(cls.temporary.name)
        cls.evidence = Path(os.environ.get('LX06_COMMAND_OWNER_EVIDENCE', cls.work / 'evidence'))
        cls.evidence.mkdir(parents=True, exist_ok=True)
        sources = [CONTRACT / name for name in ('caps.c', 'caps_json.c', 'describe.c')]
        sources += [BRIDGE / name for name in ('wire.c', 'discovery.c', 'operation.c', 'session.c',
                                               'inbox_store.c', 'result_inbox.c', 'result_delivery.c')]
        sources += [INSTALLER / 'runtime/dialogue-core/command_owner.c',
                    Path(__file__).parent / 'shared/command_owner_fixture.c']
        caps = json.loads((CONTRACT / 'caps.fixture.json').read_text())
        caps.setdefault('features', []).append('session.command_id')
        caps['apps'][0]['ops'][0]['oneway'] = True
        cls.caps = cls.work / 'caps.json'
        cls.caps.write_text(json.dumps(caps, separators=(',', ':')))
        shutil.copyfile(cls.caps, cls.evidence / 'caps.json')
        cls.runners = []
        dependencies = []
        for name, extra in (
                ('native', ['-O2']),
                ('sanitized', ['-O1', '-g', '-fsanitize=address,undefined',
                               '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            directory = cls.evidence / name
            directory.mkdir()
            objects = []
            flags = ['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-fstack-usage', *extra]
            for i, source in enumerate(sources):
                obj = directory / (str(i) + '.o')
                dep = directory / (str(i) + '.d')
                command = [*flags, '-MD', '-MF', str(dep), '-c', str(source), '-o', str(obj)]
                run = subprocess.run(command, capture_output=True, text=True, timeout=120)
                (directory / (str(i) + '-command.json')).write_text(json.dumps(command, indent=2) + '\n')
                (directory / (str(i) + '-build.log')).write_text(run.stdout + run.stderr)
                if run.returncode:
                    raise AssertionError(run.stdout + run.stderr)
                inputs = []
                members = dep.read_text().replace('\\\n', ' ').split(':', 1)[1].split()
                for item in members:
                    path = Path(item).resolve()
                    data = path.read_bytes()
                    digest = hashlib.sha256(data).hexdigest()
                    snapshot = cls.evidence / 'inputs' / digest
                    snapshot.parent.mkdir(exist_ok=True)
                    if not snapshot.exists():
                        snapshot.write_bytes(data)
                    inputs.append({'path': str(path), 'sha256': digest, 'frozen': str(snapshot)})
                dependencies.append({'mode': name, 'source': str(source), 'command': command,
                                     'object': str(obj), 'object_sha256': hashlib.sha256(obj.read_bytes()).hexdigest(),
                                     'inputs': inputs})
                objects.append(obj)
            runner = directory / 'command-owner'
            command = ['gcc', *extra, *map(str, objects), '-o', str(runner)]
            run = subprocess.run(command, capture_output=True, text=True, timeout=120)
            (directory / 'link-command.json').write_text(json.dumps(command, indent=2) + '\n')
            (directory / 'link.log').write_text(run.stdout + run.stderr)
            if run.returncode:
                raise AssertionError(run.stdout + run.stderr)
            (directory / 'binary.json').write_text(json.dumps({'path': str(runner),
                'sha256': hashlib.sha256(runner.read_bytes()).hexdigest()}, indent=2) + '\n')
            cls.runners.append(runner)
        (cls.evidence / 'dependencies.json').write_text(json.dumps(dependencies, indent=2) + '\n')

    def consume(self, *modes):
        for runner in self.runners:
            for mode in modes:
                with self.subTest(binary=runner.parent.name, mode=mode):
                    directory = self.work / (runner.parent.name + '-' + mode)
                    directory.mkdir(mode=0o700)
                    command = [str(runner), mode, str(directory), str(self.caps)]
                    run = subprocess.run(command, capture_output=True, text=True, timeout=60,
                        env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:abort_on_error=1',
                             'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1'})
                    label = runner.parent.name + '-' + mode
                    (self.evidence / (label + '.log')).write_text(run.stdout + run.stderr)
                    (self.evidence / (label + '.json')).write_text(json.dumps({
                        'command': command, 'exit_code': run.returncode,
                        'binary_sha256': hashlib.sha256(runner.read_bytes()).hexdigest()}, indent=2) + '\n')
                    self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                    self.assertIn('PASS original command-bound durable receipt consumer', run.stdout)
                    # Actual original private durable store survives consumer teardown.
                    self.assertTrue((directory / 'result-inbox.v1').exists())

    def test_actual_task_durable_receipt_uses_original_session_ledger_without_reap(self):
        self.consume('receipt', 'restore')

    def test_local_terminal_and_completed_timeout_speech_do_not_become_remote_ledger(self):
        self.consume('local', 'notice')

    def test_blocked_store_and_revoked_original_version_association_refuse(self):
        self.consume('blocked', 'revoked')

    def test_missing_grant_and_direct_callback_outside_original_proof_refuse(self):
        # No result file is expected here: not a single terminal was admitted.
        for runner in self.runners:
            directory = self.work / (runner.parent.name + '-unacked')
            directory.mkdir(mode=0o700)
            command = [str(runner), 'unacked', str(directory), str(self.caps)]
            run = subprocess.run(command, capture_output=True, text=True, timeout=60,
                env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:abort_on_error=1',
                     'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1'})
            (self.evidence / (runner.parent.name + '-unacked.log')).write_text(run.stdout + run.stderr)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertFalse((directory / 'result-inbox.v1').exists())

    def test_caps_epoch_generation_ticket_and_immutable_row_changes_during_proof_refuse(self):
        self.consume(*('fault-' + str(n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12)))

    def test_recursive_association_cannot_reenter_receipt_or_erase_borrowed_identity(self):
        self.consume('fault-9')

    def test_wrong_epoch_versions_duplicate_rows_and_oversize_original_queue_refuse(self):
        self.consume(*('identity-' + str(n) for n in (1, 2, 3, 4, 5)))


if __name__ == '__main__':
    unittest.main()
