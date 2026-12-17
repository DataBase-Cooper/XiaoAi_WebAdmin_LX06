"""T24 actual two-root candidates + original appmeta under native lock."""
import ctypes as C
import json
import os
import subprocess
import unittest
from unittest.mock import patch

import test_ctl_owner_draft as native_tests
import test_catalog_review_draft as catalog_tests
import test_ctl_helper_draft as helper_tests
import catalog_review_draft as provider_api
import review_transaction_draft as review_api
import selection_catalog_draft as api
from settings_draft import Invalid


class SelectionCatalog(unittest.TestCase):
    request = staticmethod(native_tests.CtlOwner.request)

    @classmethod
    def setUpClass(cls):
        native_tests.CtlOwner.setUpClass.__func__(cls)
        api.write_appmeta_adapter(helper_tests.ROOT / "kws/lx06-installer/hooks/webd/webd.c",
                                  cls.hcls.work / "selection-appmeta.generated.h")
        cls.wrapper.write_text(cls.wrapper.read_text() + '#include "ctl-selection.inc"\n')
        cls.hcls.flags += ["-I" + str(cls.hcls.work)]
        result = subprocess.run([*cls.hcls.flags, "-fPIC", "-shared", *cls.sources,
                                 "-o", str(cls.library)], capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)

    def setUp(self):
        native_tests.CtlOwner.setUp(self)
        self.session.close()
        self.base = self.h.work / (self.h.script.name + ".roots")
        self.base.mkdir(mode=0o700)
        self.persistent, self.uploads, self.metadata = [self.base / n for n in ("persistent", "uploads", "metadata")]
        for path in (self.persistent, self.uploads, self.metadata):
            path.mkdir(mode=0o700)
        self.h.script.rename(self.uploads / self.h.script.name)
        self.h.script = self.uploads / self.h.script.name
        self.meta = self.metadata / ".appmeta"
        self.data = dict(modes_by_script={self.h.script.name: {"demo": "command", "other": "command"}},
                         local_wakes=[], caps=None, source="none")
        self.external = []
        self.new_session()

    def new_session(self):
        if self.session.dir >= 0:
            self.session.close()
        self.session = api.SelectedTransaction(self.library, self.persistent, self.uploads,
                                               self.metadata, self.h.script.name)
        self.addCleanup(self.session.close)
        shown = self.session.load()
        self.provider = provider_api.CatalogReviewProvider(self.session, self.k4, self.acquire_external)
        self.reviewed = review_api.ReviewedTransaction(self.session, self.h.script.name, self.k4, self.owner, k3=self.k3)
        return shown

    def acquire_external(self):
        catalog_tests.CatalogReview.assert_locked(self)
        lease = catalog_tests.ExternalLease(self.data)
        self.external.append(lease)
        return lease

    def meta_write(self, text):
        self.meta.write_text(text)
        self.meta.chmod(0o600)

    def peer(self, root, name, phrase):
        file = root / name
        file.write_text("#!/bin/sh\n# LX06-LOCAL-CHANNEL: " + phrase + "\nexit 2\n")
        file.chmod(0o600)
        self.addCleanup((self.h.store / (name + ".json")).unlink, missing_ok=True)
        return file

    def save(self, values=None, keys=None):
        return self.reviewed.write(self.request(values or {"LX06-DEMO-CTL": "用户说法 => stop"}, keys), self.provider)

    def observe(self):
        seen, original = [], review_api.review
        def observe(views, *args, **kwargs):
            seen.extend(views)
            return original(views, *args, **kwargs)
        with patch.object(review_api, "review", side_effect=observe):
            self.save()
        return seen

    def test_appmeta_order_duplicates_ghosts_invalid_names_and_unregistered_supplement(self):
        self.peer(self.uploads, "z.sh", "末尾入口")
        self.peer(self.persistent, "b.sh", "持久入口")
        self.peer(self.uploads, "a.sh", "临时入口")
        self.peer(self.uploads, "a..b.sh", "无效名字入口")
        self.meta_write("z.sh|9\nmissing.sh|8\nz.sh|7\n../bad|5\n\nb.sh|2\n")
        seen = self.observe()
        peers = [(s, v["channel"]["local"]) for s, _, v in seen if s != self.h.script.name]
        self.assertEqual(peers, [("z.sh", "末尾入口"), ("b.sh", "持久入口"), ("a.sh", "临时入口")])
        self.assertEqual(len(self.external), 1)
        self.assertEqual(self.external[0].releases, 1)

    def test_persistent_winner_only_is_audited_and_uses_existing_settings_overlay(self):
        self.peer(self.uploads, "peer.sh", "被覆盖入口")
        self.peer(self.persistent, "peer.sh", "持久默认入口")
        self.data["local_wakes"] = ["被覆盖入口"]  # shadow must not create a false conflict
        record = self.h.store / "peer.sh.json"
        record.write_text(json.dumps({helper_tests.RESERVED: json.dumps({"LX06-LOCAL-CHANNEL": "用户覆盖入口"}),
                                      "opaque": "fixture_private_field"}))
        record.chmod(0o600)
        seen = self.observe()
        peers = [v for s, _, v in seen if s == "peer.sh"]
        self.assertEqual([v["channel"]["local"] for v in peers], ["用户覆盖入口"])
        self.assertNotIn("fixture_private_field", json.dumps(seen))
        self.data["local_wakes"] = ["用户覆盖入口"]
        before = self.h.path.read_bytes()
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertEqual(self.h.path.read_bytes(), before)

    def test_target_uses_persistent_source_and_new_priority_requires_new_session(self):
        old = self.h.script.read_bytes()
        winner = self.persistent / self.h.script.name
        winner.write_bytes(old.replace("默认后行".encode(), "持久后行".encode()))
        winner.chmod(0o600)
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()  # loaded upload fd is now shadowed
        self.assertFalse(self.h.path.exists())
        shown = self.new_session()
        self.assertEqual(shown["apps"][0]["rows"][0], "持久后行 => stop  ")
        self.save()

    def test_metadata_absence_and_same_byte_replacement_are_dependencies(self):
        original = review_api.review
        for action in ("create", "replace", "rewrite"):
            with self.subTest(action=action):
                if self.meta.exists(): self.meta.unlink()
                if action != "create": self.meta_write("ghost.sh|1\n")
                def change(*args, **kwargs):
                    report = original(*args, **kwargs)
                    if action == "replace":
                        replacement = self.metadata / ".replacement"
                        replacement.write_bytes(self.meta.read_bytes()); replacement.chmod(0o600)
                        replacement.replace(self.meta)
                    else: self.meta_write("ghost.sh|2\n")
                    return report
                with patch.object(review_api, "review", side_effect=change), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                    self.save()
                self.assertFalse(self.h.path.exists())
                self.assertEqual(self.external[-1].releases, 1)

    def test_new_higher_priority_peer_and_tail_or_record_changes_refuse(self):
        peer = self.peer(self.uploads, "peer.sh", "对端入口")
        original = review_api.review
        for action in ("priority", "tail", "record"):
            with self.subTest(action=action):
                def change(*args, **kwargs):
                    report = original(*args, **kwargs)
                    if action == "priority": self.peer(self.persistent, "peer.sh", "新优先入口")
                    elif action == "tail": peer.write_bytes(peer.read_bytes() + b"# changed body\n")
                    else:
                        record = self.h.store / "peer.sh.json"
                        record.write_text('{"opaque":"fixture_changed"}'); record.chmod(0o600)
                    return report
                with patch.object(review_api, "review", side_effect=change), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                    self.save()
                self.assertFalse(self.h.path.exists())
                (self.persistent / "peer.sh").unlink(missing_ok=True)

    def test_absent_upload_or_persistent_directory_is_pinned_until_next_session(self):
        self.persistent.rmdir()
        self.new_session()
        self.save()
        before = self.h.path.read_bytes()
        original = review_api.review
        def create(*args, **kwargs):
            report = original(*args, **kwargs)
            self.persistent.mkdir(mode=0o700)
            return report
        with patch.object(review_api, "review", side_effect=create), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
            self.save({"LX06-DEMO-CTL-TIMEOUT": "end"})
        self.assertEqual(self.h.path.read_bytes(), before)
        self.new_session()
        self.h.script.rename(self.persistent / self.h.script.name)
        self.h.script = self.persistent / self.h.script.name
        self.uploads.rmdir()
        self.new_session()
        self.save()

    def test_unsafe_meta_and_priority_nodes_refuse_without_output_or_write(self):
        peer = self.peer(self.uploads, "peer.sh", "对端入口")
        for action in ("symlink", "hardlink", "writable", "large"):
            with self.subTest(action=action):
                if action == "symlink": self.meta.symlink_to(peer)
                elif action == "hardlink": os.link(peer, self.meta)
                elif action == "writable": self.meta_write("peer.sh|1\n"); self.meta.chmod(0o666)
                else: self.meta_write("x" * 16383)
                with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                    self.save()
                self.assertFalse(self.h.path.exists())
                self.meta.unlink()
        winner = self.persistent / "peer.sh"
        winner.symlink_to(peer)
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()

    def test_both_root_memberships_are_guarded_even_for_shadowed_names(self):
        self.peer(self.persistent, "peer.sh", "持久入口")
        shadow = self.peer(self.uploads, "peer.sh", "影子入口")
        original = review_api.review
        def remove(*args, **kwargs):
            report = original(*args, **kwargs); shadow.unlink(); return report
        with patch.object(review_api, "review", side_effect=remove), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
            self.save()
        self.assertFalse(self.h.path.exists())

    def test_directory_replacement_rejects_and_retained_lease_holds_original_lock(self):
        leases = []
        def audit(candidate):
            lease = self.session.acquire_catalog(); leases.append(lease)
            self.metadata.rename(self.metadata.with_name("old-metadata"))
            self.metadata.mkdir(mode=0o700)
            return lease.current()
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.session.write(self.request({"LX06-DEMO-CTL-TIMEOUT": "end"}), audit)
        self.session.close()
        catalog_tests.CatalogReview.assert_locked(self)
        self.assertFalse(leases[0].current())
        leases[0].release(); leases[0].release()
        self.assertFalse(self.h.path.exists())

    def test_twenty_success_and_failed_constructor_cycles_leave_no_fds(self):
        self.peer(self.persistent, "peer.sh", "持久入口")
        start = len(os.listdir("/proc/self/fd"))
        for index in range(20): self.save({"LX06-DEMO-CTL": f"说法{index} => stop"})
        self.assertEqual(len(os.listdir("/proc/self/fd")), start)
        self.assertTrue(all(lease.releases == 1 for lease in self.external))
        for _ in range(20):
            with self.assertRaisesRegex(Invalid, "selection_open_refused"):
                api.SelectedTransaction(self.library, self.persistent, self.uploads, self.metadata, "missing.sh")
        self.assertEqual(len(os.listdir("/proc/self/fd")), start)

    def test_source_extraction_refuses_changed_production_bytes(self):
        source, output = self.base / "source.c", self.base / "generated.h"
        source.write_text("synthetic changed source")
        with self.assertRaisesRegex(Invalid, "selection_source_changed"):
            api.write_appmeta_adapter(source, output)
        self.assertFalse(output.exists())

    def test_noop_and_restore_still_recheck_metadata_and_release(self):
        self.save()
        before = self.h.path.read_bytes()
        original = review_api.review
        for restoring in (False, True):
            self.meta_write("ghost.sh|1\n")
            def change(*args, **kwargs):
                report = original(*args, **kwargs)
                self.meta_write("ghost.sh|2\n")
                return report
            with patch.object(review_api, "review", side_effect=change), self.assertRaisesRegex(Invalid, "review_dependencies_changed"):
                self.save(keys=["LX06-DEMO-CTL"] if restoring else None)
            self.assertEqual(self.h.path.read_bytes(), before)
            self.assertEqual(self.external[-1].releases, 1)

    def test_union_capacity_refuses_instead_of_truncating(self):
        for index in range(17):
            self.peer(self.persistent, f"p{index}.sh", f"持久{index}")
            self.peer(self.uploads, f"u{index}.sh", f"临时{index}")
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.save()
        self.assertFalse(self.h.path.exists())
        self.assertEqual(self.external[-1].releases, 1)

    def test_sanitizer_lifecycle_and_final_gate_after_temp_fsync(self):
        runner = self.base / "selection-sanitized"
        flags = [*self.h.flags, "-O1", "-g", "-fsanitize=address,undefined", "-fno-omit-frame-pointer",
                 "-fno-pie", "-no-pie"]
        subprocess.run([*flags, *self.sources, str(helper_tests.DRAFT / "test-ctl-selection.c"),
                        "-Wl,--wrap=fsync", "-o", str(runner)], check=True, capture_output=True)
        self.peer(self.uploads, "peer.sh", "对端入口")
        for mode in range(1, 5):
            self.meta_write("peer.sh|1\n")
            result = subprocess.run([str(runner), str(self.base), self.h.script.name, str(mode)],
                                    capture_output=True, text=True,
                                    env=dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=1",
                                             UBSAN_OPTIONS="halt_on_error=1"))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout + result.stderr, "")
            self.assertEqual(self.h.app(self.h.invoke("ctl-show"))["rows"], ["go19 => stop"])
            self.h.path.unlink()
            (self.persistent / "peer.sh").unlink(missing_ok=True)
            if mode == 3:
                self.metadata.rmdir()
                self.metadata.with_name("retired-meta").rename(self.metadata)


if __name__ == "__main__":
    unittest.main()
