"""A07 original source -> defaults/one reply -> original scalar consumer.

Build entirely from repository source on Linux. No report fixture, prebuilt
binary, personal /var/tmp stage, mocked plan, or caller-provided reply rule is
an input to this registered command.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[5]


class PreparationChain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name != 'posix':
            raise AssertionError('A07 requires real Linux; NTFS simulation is not acceptance')
        cls.temp = tempfile.TemporaryDirectory(prefix='a07-preparation-', dir='/tmp')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        filesystem = subprocess.check_output(['stat', '-f', '-c', '%T', str(cls.work)], text=True).strip()
        if filesystem not in ('tmpfs', 'ext2/ext3', 'ext4'):
            raise AssertionError('A07 requires Linux ext4/tmpfs: ' + filesystem)
        generator = ROOT / 'kws/lx06-installer/scripts/bridge-generator/recognition_preparation_draft.py'
        spec = importlib.util.spec_from_file_location('a07_preparation_stage', generator)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.stage(cls, ROOT)
        cls.runners = []
        for name, flags in (('a07-preparation-native', []), ('a07-preparation-sanitized',
                            ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-no-pie'])):
            runner = cls.work / name
            command = [*cls.command, *flags, '-o', str(runner)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=180)
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            cls.runners.append(runner)
        print('A07 original source/caller built on ' + filesystem, flush=True)

    def run_case(self, family, case, message):
        for runner in self.runners:
            with self.subTest(binary=runner.name, case=case):
                result = subprocess.run([str(runner), family, str(case)], capture_output=True, text=True, timeout=30,
                                        env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=1:halt_on_error=1',
                                             'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1'})
                print('A07 consumer=' + json.dumps({'binary': runner.name, 'family': family, 'case': case,
                      'exit_code': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}), flush=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(message, result.stdout)

    def test_fixed_saved_default_reaches_original_consumer_once(self):
        self.run_case('default', 0, 'original matcher -> retained defaults/capture')

    def test_script_default_and_original_user_capture_priority(self):
        for case in (1, 2, 3):
            self.run_case('default', case, 'original matcher -> retained defaults/capture')

    def test_invalid_same_source_bindings_and_unproved_parser_refuse(self):
        for case in (5, 6, 7, 8, 9):
            self.run_case('default', case, 'PASS')

    def test_missing_default_retains_pending_and_never_dispatches(self):
        self.run_case('default', 4, 'pending request with zero delivery')

    def test_prepared_guard_requires_real_ready_request(self):
        self.run_case('default', 50, 'PP_EMPTY cannot reach a prepared sink')

    def test_one_declared_reply_preserves_original_hit_and_consumes_once(self):
        self.run_case('reply', 0, 'same PP hit -> one original caps-checked consumer')

    def test_different_operation_or_mapping_cannot_reroute_reply(self):
        for case in (1, 2):
            self.run_case('reply', case, 'zero delivery, no second allowance')

    def test_reply_timeout_mutation_and_cancel_never_dispatch(self):
        for case in (3, 4, 5, 6):
            self.run_case('reply', case, 'zero delivery, no second allowance')

    def test_prompt_reentry_cancel_and_close_keep_owner_alive(self):
        for case in (10, 11, 12):
            self.run_case('reply', case, 'PASS')

    def test_script_and_caps_required_union_use_one_original_question(self):
        for case in (0, 1):
            self.run_case('required', case, 'one original reply -> original caps-checked delivery')

    def test_optional_absence_and_saved_default_do_not_prompt(self):
        for case in (2, 10):
            self.run_case('required', case, 'no unnecessary question')

    def test_invalid_caps_mapping_snapshot_and_live_changes_refuse(self):
        for case in (3, 4, 5, 6, 7, 8):
            self.run_case('required', case, 'PASS')

    def test_multiple_default_bindings_preserve_user_capture_priority(self):
        for case in (0, 1, 2):
            self.run_case('multiple', case, 'consumer exactly once; user captures win')

    def test_multiple_default_missing_ambiguous_stale_or_cancelled_refuse(self):
        for case in (3, 4, 5, 6, 7, 8):
            self.run_case('multiple', case, 'PASS')

    def test_optional_absence_does_not_skip_later_required_default(self):
        for case in (0, 1):
            self.run_case('optional-order', case, 'independent of binding order')

    def test_legacy_fixed_capture_branch_and_defaults_use_original_consumer(self):
        for case in (0, 1, 2, 3, 5, 6, 7):
            self.run_case('legacy', case, 'without model declarations -> same preparation/reply')

    def test_legacy_missing_value_uses_one_original_reply_and_reentry_refuses(self):
        for case in (4, 14):
            self.run_case('legacy', case, 'original caps consumer once')

    def test_legacy_unproved_mapping_alternate_source_and_stale_values_refuse(self):
        for case in (8, 9, 10, 11, 12, 13, 15, 16):
            self.run_case('legacy', case, 'PASS legacy')

    def test_scalar_number_bool_enum_defaults_reach_real_typed_caps(self):
        for case in (0, 1, 2, 3, 4, 5, 6, 7, 16, 26):
            self.run_case('scalar', case, 'typed PP -> original caps consumer once')

    def test_scalar_invalid_defaults_unused_values_and_raw_types_refuse(self):
        for case in (8, 9, 10, 11, 12, 13, 14, 15, 23, 24, 25, 27, 28):
            self.run_case('scalar', case, 'PASS')

    def test_scalar_one_reply_preserves_original_hit_and_strict_type(self):
        for case in (17, 18):
            self.run_case('scalar', case, 'PASS')

    def test_scalar_source_settings_cancel_and_new_live_caps_revoke(self):
        for case in (19, 20, 21, 22, 29):
            self.run_case('scalar', case, 'stale/cancel/live authority refusal')

    def test_all_defaults_disabled_values_remain_checked_before_selection(self):
        for case in (31, 32, 33, 36, 40, 43):
            self.run_case('scalar', case, 'PASS')

    def test_all_defaults_script_values_shadowed_by_saved_values_remain_checked(self):
        for case in (34, 35, 39):
            self.run_case('scalar', case, 'PASS')

    def test_all_defaults_valid_disabled_values_omit_and_captures_win(self):
        for case in (30, 37, 38, 41, 42):
            self.run_case('scalar', case, 'original caps consumer once')

    def test_all_defaults_invalid_original_guarded_save_preserves_record(self):
        for case in (35, 36):
            self.run_case('all-default-save', case, 'exact record preserved')

    def test_all_defaults_valid_original_guarded_save_preserves_saved_value(self):
        self.run_case('all-default-save', 42, 'saved value preserved')

    def test_caps_types_legacy_captures_constants_and_string_identity(self):
        for case in (44,45,46,47,48,49,50,51,59,60,61,65):
            self.run_case('scalar', case, 'original caps consumer once')

    def test_caps_types_ambiguous_conflicting_and_invalid_raw_values_refuse(self):
        for case in (52,53,54,55,56,57,58,62,66,67,68):
            self.run_case('scalar', case, 'PASS')

    def test_caps_types_live_range_and_source_revalidation_remain_required(self):
        for case in (63,64):
            self.run_case('scalar', case, 'stale/cancel/live authority refusal')


def load_tests(loader, tests, pattern):
    # The exact A07 command includes its direct-argument consumers. Broad
    # discovery loads the companion itself and must not duplicate it.
    import fnmatch
    if pattern is None or not fnmatch.fnmatch('test_t283_direct_defaults.py', pattern):
        from test_t283_direct_defaults import DirectDefaults
        tests.addTests(loader.loadTestsFromTestCase(DirectDefaults))
    return tests


if __name__ == '__main__':
    unittest.main()
