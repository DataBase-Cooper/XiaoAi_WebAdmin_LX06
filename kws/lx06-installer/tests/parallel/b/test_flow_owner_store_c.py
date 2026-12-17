"""LX06_TEST_FIXTURE_ONLY: real private owner store, borrowed original wire, K6."""
import json
from pathlib import Path
import subprocess
import unittest
import test_flow_session_log_c as prior

CASES = [
    'missing_owner_never_guesses_association', 'absent_previous_zero',
    'absent_previous_two', 'absent_previous_negative', 'new_current_zero',
    'new_current_two', 'new_current_negative', 'missing_previous_callback',
    'initial_file_fsync_failure', 'initial_directory_fsync_ambiguity',
    'invalid_arguments_and_namespace', 'unknown_to_known_explicit_owner_publish',
    'single_writer_and_other_namespaces', 'empty_prepared_prefix', 'maximum_7388_bytes',
    'actual_owner_and_k6_reopen_and_every_query', 'reentry_previous_current_and_k6',
    'query_current_zero', 'query_current_two', 'query_current_negative',
    'old_previous_zero', 'old_previous_two', 'old_previous_negative',
    'independent_k6_current_refused', 'original_k6_version_conflict', 'k6_absent_unresolved',
    'original_log_missing_blocks', 'owner_removed_never_implicit_recreate',
    'all_canonical_truncations_rechecksummed', 'every_byte_damage_rechecksummed',
    'trailing_bytes', 'outer_crc_damage', 'public_file_mode_refused', 'symlink_refused',
    'hardlink_refused', 'replace_file_fsync_preserves_original',
    'replace_directory_fsync_requires_real_reopen', 'different_original_binding',
    'invalid_new_identity_preserves_original', 'corrupt_old_never_overwritten',
    'busy_rejected', 'directory_as_file_refused', 'unsafe_directory', 'lock_replaced',
    'different_old_bytes_cannot_be_replaced', 'foreign_namespace_envelope',
    'stale_private_temp_cleanup', 'unsafe_temp_refused',
]

class FlowOwnerStoreC(unittest.TestCase):
    compile = classmethod(prior.FlowSessionLogC.compile.__func__)
    @classmethod
    def setUpClass(cls):
        cls.tmp = prior.tempfile.TemporaryDirectory(dir='/tmp')
        cls.binary = Path(cls.tmp.name)/'owner-store'
        cls.sources = prior.SOURCES + [prior.BRIDGE/n for n in
            ('inbox_store.c', 'flow_session_log.c', 'result_inbox.c',
             'flow_session_ledger.c', 'flow_owner_handoff.c', 'flow_owner_store.c')] + [
            Path(__file__).parent/'shared/flow_owner_store_fixture.c']
        cls.compile(cls.binary)
        d = json.loads((prior.ROOT/'caps.fixture.json').read_bytes())
        d['features'].append('session.command_id')
        d['apps'][0]['session'] = {'cancel': 'pause_hold', 'end_op': 'choose'}
        d['apps'][0]['ops'][0]['returns'] = {'json_fields': ['index']}
        cls.caps = Path(cls.tmp.name)/'caps.json'
        cls.caps.write_text(json.dumps(d))
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def case(self, mode, binary=None):
        with prior.tempfile.TemporaryDirectory(dir='/tmp') as directory:
            r = subprocess.run([str(binary or self.binary), directory, str(mode), str(self.caps)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('original owner private store: pass', r.stdout)
    def test_asan_ubsan_all_modes(self):
        binary = Path(self.tmp.name)/'sanitize'
        self.compile(binary, True)
        for mode in range(len(CASES)): self.case(mode, binary)

for index, name in enumerate(CASES):
    setattr(FlowOwnerStoreC, 'test_'+name, lambda self, index=index: self.case(index))
if __name__ == '__main__': unittest.main()
