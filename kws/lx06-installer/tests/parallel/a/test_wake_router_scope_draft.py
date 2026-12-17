"""Candidate scope patch over the pinned router; no production integration."""
import hashlib
from pathlib import Path
import subprocess
from unittest import mock
import unittest

import test_wake_router_coordination_draft as original


class ScopedWakeRouter(original.WakeRouter):
    CANDIDATE_SCOPE = True

    def assert_hit(self, text='hello'):
        self.assertEqual(self.run_router(text=text), (0, (1, 0, 0)))
        self.assertEqual(self.counts(), (1, 1, 1, 0, 1))
        self.assertEqual(self.lib.rr_text(2), b'demo.sh')
        self.assertEqual(self.lib.rr_dialog_state(b'one'), 3)
        self.assertTrue(self.canceled.exists())

    def assert_no_effect(self, text='hello'):
        self.assertEqual(self.run_router(text=text), (0, (1, 0, 0)))
        self.assertEqual(self.counts(), (1, 0, 0, 0, 0))
        self.assertEqual(self.lib.rr_dialog_state(b'one'), 0)
        self.assertFalse(self.canceled.exists())

    def test_original_conflict_precedes_binding_scope_and_is_a_recorded_gap(self):
        # Override the historical baseline observation ONLY for this explicit
        # patch variant. The original test continues to reproduce the gap.
        self.script('demo.sh', 'different')
        self.script('peer.sh', '播放{query}')
        self.script('other.sh', '播放{query}')
        self.assert_no_effect('播放歌曲')

    def test_bound_exact_is_not_poisoned_by_other_scripts_in_either_creation_order(self):
        for first in (True, False):
            self.setUp()
            (self.persistent/'demo.sh').unlink()
            rows = [('demo.sh', 'hello'), ('peer.sh', 'hello'), ('other.sh', 'hello')]
            if not first:
                rows.reverse()
            for name, aliases in rows:
                self.script(name, aliases)
            self.assert_hit()
            self.assertEqual(self.lib.rr_value(5), 1)

    def test_unrelated_exact_does_not_shadow_the_bound_template(self):
        self.script('demo.sh', '播放{query}')
        self.script('peer.sh', '播放歌曲')
        self.assert_hit('播放歌曲')
        self.assertEqual((self.lib.rr_value(5), self.lib.rr_value(6)), (0, 1))

    def test_unrelated_longer_template_does_not_steal_the_bound_result(self):
        self.script('demo.sh', '播放{query}')
        self.script('peer.sh', '播放歌曲{song}')
        self.assert_hit('播放歌曲晴天')

    def test_bound_template_ignores_cross_script_equal_length_conflict(self):
        self.script('demo.sh', '播放{query}')
        self.script('peer.sh', '播放{song}')
        self.script('other.sh', '播放{query}')
        self.assert_hit('播放歌曲')
        self.assertEqual(self.lib.rr_value(6), 1)

    def test_unrelated_exact_conflict_does_not_suppress_bound_template(self):
        self.script('demo.sh', '播放{query}')
        self.script('peer.sh', '播放歌曲')
        self.script('other.sh', '播放歌曲')
        self.assert_hit('播放歌曲')

    def test_bound_passthrough_does_not_prompt_for_other_template_conflicts(self):
        self.script('demo.sh', 'hello', channel='')
        self.script('peer.sh', '播放{query}')
        self.script('other.sh', '播放{query}')
        self.assert_no_effect('播放歌曲')

    def test_unbound_exact_conflicts_still_reject_without_routing_or_prompt(self):
        self.put(self.binding, b'')
        self.script('peer.sh', 'hello')
        self.assert_no_effect()

    def test_unbound_exact_priority_still_wins_over_other_templates(self):
        self.put(self.binding, b'')
        self.script('demo.sh', '播放歌曲')
        self.script('peer.sh', '播放{query}')
        self.assert_hit('播放歌曲')

    def test_scoped_exact_priority_and_same_script_action_ambiguity_are_preserved(self):
        self.script('demo.sh', 'hello,{query}')
        self.script('peer.sh', 'hello')
        self.assert_hit()
        self.setUp()
        self.put(self.persistent/'demo.sh', (self.persistent/'demo.sh').read_bytes()+
                 '# 小爱通道指令=hello\n'.encode())
        self.assert_no_effect()

    def test_unrelated_routes_cannot_exhaust_the_bound_registry_capacity(self):
        self.script('peer.sh', ','.join('word'+str(i) for i in range(80)))
        self.assert_hit()
        self.assertEqual((self.lib.rr_value(5), self.lib.rr_value(6)), (1, 0))

    def test_binding_changes_are_consumed_per_new_final_without_stale_scope(self):
        self.script('peer.sh', 'hello')
        self.assert_hit()
        self.put(self.binding, b'peer.sh\n')
        self.run_router(id='two')
        self.assertEqual(self.lib.rr_text(2), b'peer.sh')
        self.assertEqual(self.lib.rr_value(2), 2)
        self.put(self.binding, b'')
        self.run_router(id='three')
        self.assertEqual(self.lib.rr_value(2), 2)
        self.assertEqual(self.lib.rr_dialog_state(b'three'), 0)

    def test_scope_retains_original_per_script_settings_override(self):
        self.script('peer.sh', 'hello,different')
        self.put(self.persistent/'demo.sh',
                 (self.persistent/'demo.sh').read_bytes()+b'# LX06-SETTINGS: official_wake\n')
        record = self.hcls.store/'demo.sh.json'
        self.addCleanup(record.unlink, missing_ok=True)
        self.put(record, b'{"official_wake":"different"}')
        self.assert_no_effect('hello')
        self.run_router(id='two', text='different')
        self.assertEqual(self.lib.rr_value(2), 1)
        self.assertEqual(self.lib.rr_text(2), b'demo.sh')

    def test_unmatched_final_preserves_original_stale_binding_cleanup_timing(self):
        for state in ('stale-marker', 'malformed'):
            self.setUp()
            if state == 'stale-marker':
                self.script('demo.sh', 'hello', marker=False)
            else:
                self.put(self.binding, b'../invalid\n')
            prior = self.binding.read_bytes(), self.binding.stat().st_ino
            self.assert_no_effect('unmatched')
            self.assertEqual((self.binding.read_bytes(), self.binding.stat().st_ino), prior)
            self.assertEqual(self.lib.wm_value(3), 0)
            self.run_router(id='two', text='hello')
            self.assertEqual(self.lib.rr_value(2), 1)
            self.assertEqual(self.binding.read_bytes(), b'')

    def test_local_channel_delivery_is_explicitly_still_a_separate_gap(self):
        self.script('demo.sh', 'legacy-alias', channel='local-only')
        self.assert_no_effect('local-only')
        self.run_router(id='two', text='legacy-alias')
        self.assertEqual(self.lib.rr_value(2), 1)
        # This patch fixes SCRIPT scope only. It must not be represented as
        # acceptance of the canonical local channel/structured params path.

    def test_scoped_extraction_pins_patch_output_and_requires_scope_fixture_macro(self):
        module = self.router_extractor
        raw = self.router.read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(hashlib.sha256(raw).hexdigest(), module.PINS['official-router.c'])
        patched = module.scoped_source(raw.decode())
        self.assertEqual(hashlib.sha256(patched.encode()).hexdigest(), module.SCOPE_SOURCE_PIN)
        with mock.patch.object(Path, 'read_bytes', return_value=b'bad-patch'):
            with self.assertRaisesRegex(ValueError, 'patch drift'):
                module.scoped_source(raw.decode())
        for result in (subprocess.CompletedProcess([], 1, b'', b''),
                       subprocess.CompletedProcess([], 0, b'', b'')):
            with mock.patch.object(module.subprocess, 'run', return_value=result):
                with self.assertRaises(ValueError):
                    module.scoped_source(raw.decode())
        source = self.work/'scope-guard.c'
        source.write_text('#define LX06_WAKE_ROUTER_FIXTURE\n#include "wake-router.generated.h"\n')
        p = subprocess.run(['gcc', '-x', 'c', '-fsyntax-only', '-I', str(self.work), str(source)],
                           capture_output=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(b'scoped router is fixture-only', p.stderr)
        self.assertEqual(self.router.read_bytes().replace(b'\r\n', b'\n'), raw)


if __name__ == '__main__':
    unittest.main()
