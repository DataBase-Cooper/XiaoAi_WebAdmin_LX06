"""Exact argument defaults through original retained source/preparation/caps."""
import unittest
import test_t283_preparation_chain as preparation

class DirectDefaults(unittest.TestCase):
    setUpClass=classmethod(preparation.PreparationChain.setUpClass.__func__)
    run_case=preparation.PreparationChain.run_case

    def test_direct_defaults_preserve_argument_identity_and_priority(self):
        for case in (0,1,2,3,4,5,6,10,25,26,29):
            self.run_case('direct',case,'original caps consumer once')

    def test_direct_optional_omission_and_one_original_reply(self):
        for case in (8,9,16,27):
            self.run_case('direct',case,'original caps consumer once')

    def test_direct_all_invalid_and_overlapping_sources_refuse(self):
        for case in (7,11,12,13,14,15,21,22,23,24,30,31,35):
            self.run_case('direct',case,'PASS')

    def test_direct_defaults_never_relax_script_required_variables(self):
        for case in (28,33):
            self.run_case('direct',case,'original caps consumer once')
        self.run_case('direct',34,'original reply producer refuses absent mapping')

    def test_unused_defaults_never_supply_constant_types(self):
        for case in (36,37,38,41,44):
            self.run_case('direct',case,'PASS')
        for case in (39,40,42,43):
            self.run_case('direct',case,'original caps consumer once')

    def test_direct_source_settings_cancel_and_live_caps_revoke(self):
        for case in (17,18,19,20):
            self.run_case('direct',case,'stale/cancel/live authority refusal')

    def test_direct_invalid_or_overlapping_default_save_preserves_record(self):
        for case in (30,31):
            self.run_case('direct-save',case,'exact record preserved')

    def test_direct_valid_guarded_save_preserves_saved_value(self):
        self.run_case('direct-save',32,'saved value preserved')

if __name__=='__main__':unittest.main()
