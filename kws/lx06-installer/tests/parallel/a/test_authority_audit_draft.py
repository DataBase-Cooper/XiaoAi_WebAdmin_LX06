"""A-01: pin-only upgrades, same-count edits and stale receipts fail closed."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[5]
GEN = ROOT / "kws/lx06-installer/scripts/bridge-generator"
sys.path.insert(0, str(GEN))
import authority_audit_draft as audit
import template_table_draft as finite
from settings_draft import Invalid, parse_row


class AuthorityAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="lane-a-authority-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        paths = {audit.PLAN_PATH, *(f"{audit.GENERATOR_ROOT}/{name}" for name in
                                    ("template_table_draft.py", "generate_draft.py"))}
        for relative in audit.MANIFESTS:
            paths.add(relative)
            data = json.loads((ROOT / relative).read_bytes())
            paths.update(data.get("source_refs", {}))
            paths.update(str(Path(relative).parent / name) for name in data.get("files", {}))
        for relative in paths:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        self.plan = self.root / audit.PLAN_PATH

    def rewrite(self, relative, value):
        (self.root / relative).write_text(json.dumps(value), encoding="utf-8")

    def test_official_current_vs_historical_receipts_are_explicit(self):
        result = audit.reconcile(self.root)
        self.assertFalse(result["BASE_MISMATCH"])
        self.assertFalse(result["contracts_done"])
        self.assertFalse(result["production_link"])
        self.assertEqual(result["official_revision"],13)
        self.assertEqual(result["official_commit"],"18228d814707b913ae813707fdd9be4d5316e09d")
        self.assertEqual(result["official_raw_sha256"],
                         "be709e93b20fc58dc103db69f124aaaf3aa7f6014af7a84760f53a291a805461")
        self.assertEqual((result["template_rows"], result["exact_words"]), (224, 56))
        self.assertEqual(result["target_sha256"],
                         "b0fc7b1528041532a802331dad5d9bda82745adb4c26cfced9a0e7251a9cb7fd")
        self.assertEqual([c["matches_official"] for c in result["consumers"]], [True, False])
        members = [m for m in result["manifests"] if "/K" in m["path"]]
        self.assertEqual(sum(len(m["files"]) for m in members), 14)
        refs = [r for m in members for r in m["source_refs"]]
        self.assertEqual(len(refs), 22)
        self.assertEqual(len([r for r in refs if r["role"] == "authority"
                              and not r["matches_historical"]]), 3)
        drift = [r["path"] for r in refs if r["role"] == "source" and not r["matches_historical"]]
        self.assertEqual(drift, [])
        webd = next(r for r in refs if r["path"] == "kws/lx06-installer/hooks/webd/webd.c")
        self.assertEqual(webd["comparison"], "raw-bytes")
        self.assertEqual(webd["current_lf_sha256"],
                         "be37851e14a786aad9fec28bf68b33b421c751a49f8cd0d269bd468a5b5b8a0c")
        self.assertEqual(result["capacity"]["existing_host_parser_refusal"], "header")

    def test_g01_raw_bytes_mismatch_before_any_consumer(self):
        raw = self.plan.read_bytes()
        for modified in (raw + b"\n", b"\xef\xbb\xbf" + raw, raw.replace(b"\n", b"\r\n")):
            self.plan.write_bytes(modified)
            with patch.object(finite, "qishui", side_effect=AssertionError("must stop at G01")):
                with self.assertRaisesRegex(Invalid, "^BASE_MISMATCH$"):
                    audit.reconcile(self.root)

    def test_repin_document_only_cannot_accept_same_count_edits(self):
        raw = self.plan.read_text(encoding="utf-8")
        changes = (
            ("`我要听`、`我想听`", "`我想听`、`我要听`"),  # order, same 28/224/56
            ("`P{query}那首歌`", "`P{query}这一首`"),
            ("`{artist, song}` 一次搜索", "`{artist}` 一次搜索"),  # ignored column before this fix
            ("每个 P 分别接「歌」「歌曲」", "每个 P 分别接「曲」「歌曲」"),
            ("# LX06-QISHUI-CTL: 下一首", "# LX06-QISHUI-CTL: 后一首"),
        )
        for before, after in changes:
            with self.subTest(before=before):
                self.assertIn(before, raw)
                modified = raw.replace(before, after, 1).encode()
                self.plan.write_bytes(modified)
                with patch.object(finite, "AUTHORITY_LF", hashlib.sha256(modified).hexdigest()):
                    with self.assertRaisesRegex(Invalid, "authority_content_review"):
                        finite.qishui(self.plan)

    def test_full_ordered_output_rejects_mapping_and_alias_drift(self):
        master = finite.qishui()
        first = master.templates[0]
        changed = parse_row(first.raw.replace("play ", "search ", 1))
        variants = (
            replace(master, templates=(changed, *master.templates[1:])),
            replace(master, templates=tuple(reversed(master.templates))),
            replace(master, connections=tuple(reversed(master.connections))),
            replace(master, prefixes=tuple(reversed(master.prefixes))),
            replace(master, controls=tuple(reversed(master.controls))),
        )
        for value in variants:
            with self.assertRaisesRegex(Invalid, "authority_mapping_review"):
                finite.reviewed_table(value)

    def test_partial_contract_content_cannot_be_called_reconciled(self):
        relative = f"{audit.CONTRACT_ROOT}/K1/match_stub.c"
        with (self.root / relative).open("ab") as file:
            file.write(b"\n")
        with self.assertRaisesRegex(Invalid, "contract_content"):
            audit.reconcile(self.root)

    def test_consistently_changed_projection_cannot_self_approve(self):
        values = finite.qishui_targets(finite.qishui(), ctl=True)
        values["LX06-QISHUI-CTL"] = tuple(reversed(values["LX06-QISHUI-CTL"]))
        with patch.object(finite, "qishui_targets", return_value=values):
            # Even the emitter's own equality check sees the same altered
            # result. The independent full-output anchor must still reject it.
            with self.assertRaisesRegex(Invalid, "authority_projection_review"):
                audit.reconcile(self.root)

    def test_current_consumer_pin_checked_without_executing_source(self):
        path = self.root / audit.GENERATOR_ROOT / "template_table_draft.py"
        raw = path.read_text(encoding="utf-8").replace(audit.OFFICIAL_SHA, "0" * 64, 1)
        path.write_text(raw + "\nraise RuntimeError('source must never be executed')\n", encoding="utf-8")
        with self.assertRaisesRegex(Invalid, "current_consumer_pin"):
            audit.reconcile(self.root)

    def test_contract_wrong_base_and_missing_file_reject(self):
        relative = audit.MANIFESTS[0]
        value = json.loads((self.root / relative).read_bytes())
        value["base"] = "0" * 40
        self.rewrite(relative, value)
        with self.assertRaisesRegex(Invalid, "manifest_base"):
            audit.reconcile(self.root)
        shutil.copyfile(ROOT / relative, self.root / relative)
        (self.root / audit.CONTRACT_ROOT / "K1/match_stub.c").unlink()
        with self.assertRaises(FileNotFoundError):
            audit.reconcile(self.root)

    def test_manifest_traversal_and_symlink_escape_reject(self):
        relative = audit.MANIFESTS[0]
        value = json.loads((self.root / relative).read_bytes())
        for key in ("../../../../../outside", "/outside", "C:/outside", "..\\outside"):
            with self.subTest(path=key):
                value["files"] = {key: "0" * 64}
                self.rewrite(relative, value)
                with self.assertRaisesRegex(Invalid, "audit_path"):
                    audit.reconcile(self.root)
        shutil.copyfile(ROOT / relative, self.root / relative)
        node = self.root / audit.CONTRACT_ROOT / "K1/match_stub.c"
        node.unlink()
        node.symlink_to(ROOT / audit.CONTRACT_ROOT / "K1/match_stub.c")
        with self.assertRaisesRegex(Invalid, "audit_path"):
            audit.reconcile(self.root)

    def test_history_is_inventoried_without_repin_or_replaying_output(self):
        relative = f"{audit.EVIDENCE_ROOT}/batch-19990101-manifest.json"
        self.rewrite(relative, dict(authority_sha256="old", outputs={"/outside": "old"}))
        before = (self.root / relative).read_bytes()
        history = audit.reconcile(self.root)["historical_batches"]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["scope"], "historical-batch-receipt")
        self.assertEqual(history[0]["sha256"], audit.sha(before))
        self.assertEqual((self.root / relative).read_bytes(), before)

    def test_cli_requires_opt_in_and_reports_metadata_only(self):
        cmd = [sys.executable, str(GEN / "authority_audit_draft.py")]
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        result = subprocess.run([*cmd, "--fixture-only"], capture_output=True, check=True)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "offline-reconciled-not-runtime-authorized")
        self.assertNotIn("周杰伦", result.stdout.decode())
        self.assertNotIn("#!/bin/sh", result.stdout.decode())


if __name__ == "__main__":
    unittest.main()
