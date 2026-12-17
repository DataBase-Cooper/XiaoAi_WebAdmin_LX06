"""Real source exporter keeps one exact phone template and original privacy gates.

The input is a sanitized source copy. Private templates below are synthetic
negative fixtures; no personal upload/release inputs are read or executed.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

INSTALLER = Path(__file__).resolve().parents[1]
TEMPLATE = "scripts/examples/user-scripts/phone-bridge-v1/doubao_phone.sh.tpl"


class PhoneTemplateExport(unittest.TestCase):
    def test_actual_export_exact_template_and_original_private_refusals(self):
        source = Path(os.environ.get("LX06_PHONE_EXPORT_SOURCE_ROOT", str(INSTALLER.parents[1])))
        with tempfile.TemporaryDirectory(prefix="phone-template-export-") as temporary:
            work = Path(temporary)
            repo = work / "repo"
            shutil.copytree(source, repo, ignore=shutil.ignore_patterns(".git", "build", "__pycache__"))
            root = repo / "kws/lx06-installer"
            exporter = root / "scripts/export_github.py"
            candidate = (INSTALLER / "scripts/export_github.py").read_bytes()
            template_bytes = (INSTALLER / TEMPLATE).read_bytes()
            target = root / TEMPLATE
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(template_bytes)
            # This sanitized input omits the historical deployment template.
            # Exercise its unchanged pre-existing exact rule with an explicitly
            # synthetic, credential-free fixture, not a private upload.
            legacy = root / "runtime/doubao/doubao_watch.sh.tpl"
            legacy.parent.mkdir(parents=True, exist_ok=True)
            if not legacy.exists():
                legacy.write_bytes(b"# synthetic original exact-template rule fixture\n")
            legacy_bytes = legacy.read_bytes()
            sentinel = b"lx06-export-" + b"negative-only-" + b"private-fixture"
            excluded = ["scripts/examples/user-scripts/phone-bridge-v1/personal.sh.tpl",
                        "scripts/examples/user-scripts/phone-bridge-v2/doubao_phone.sh.tpl",
                        "runtime/private-provider/account.sh.tpl",
                        "scripts/examples/user-scripts/private/doubao_phone.sh.tpl"]
            for name in excluded:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"# synthetic excluded template\n" + sentinel + b"\n")
            sys.path.insert(0, str(root / "scripts"))
            self.addCleanup(lambda: sys.path.remove(str(root / "scripts")))

            def load(tag, data):
                exporter.write_bytes(data)
                spec = importlib.util.spec_from_file_location("phone_export_" + tag, exporter)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                return module

            def perform(module, name):
                destination = work / name
                files = module.export_source(destination, {sentinel}, "phone-template-source-test")
                manifest = json.loads((destination / "source-manifest.json").read_text())
                self.assertEqual(files, manifest["files"])
                for private in excluded:
                    self.assertNotIn("kws/lx06-installer/" + private, files)
                    self.assertFalse((destination / "kws/lx06-installer" / private).exists())
                return destination, manifest

            baseline = os.environ.get("LX06_PHONE_EXPORT_BEFORE")
            if baseline:
                module = load("before", Path(baseline).read_bytes())
                destination, before = perform(module, "before")
                self.assertNotIn("kws/lx06-installer/" + TEMPLATE, before["files"])
            module = load("after", candidate)
            destination, after = perform(module, "after")
            key = "kws/lx06-installer/" + TEMPLATE
            self.assertIn(key, after["files"])
            self.assertEqual((destination / key).read_bytes(), template_bytes)
            self.assertEqual(after["files"][key]["sha256"], hashlib.sha256(template_bytes).hexdigest())
            self.assertEqual(after["files"][key]["original_sha256"], hashlib.sha256(template_bytes).hexdigest())
            legacy_key = "kws/lx06-installer/runtime/doubao/doubao_watch.sh.tpl"
            self.assertTrue(legacy_key in after["files"], "existing exact template rule must remain")
            self.assertEqual((destination / legacy_key).read_bytes(), legacy_bytes)
            self.assertTrue(any(x["schema"] == "lx06-oem-relink-source-closure-v1"
                                for x in after["source_collections"]))
            # Exact path allowlisting does not bypass either original secret gate.
            target.write_bytes(template_bytes + b"\n# " + sentinel + b"\n")
            with self.assertRaisesRegex(ValueError, "private value in source"):
                module.export_source(work / "known-secret-refused", {sentinel}, "phone-template-source-test")
            target.write_bytes(template_bytes + b"\n# " + b"ghp_" + b"x" * 32 + b"\n")
            with self.assertRaisesRegex(ValueError, "credential-shaped source content"):
                module.export_source(work / "credential-refused", {sentinel}, "phone-template-source-test")
            target.write_bytes(template_bytes)
            symlink_verified = False
            if os.name == "posix":
                backup = target.with_suffix(".saved")
                target.rename(backup)
                outside = work / "outside.tpl"
                outside.write_bytes(sentinel)
                target.symlink_to(outside)
                _, linked = perform(module, "symlink-refused")
                self.assertNotIn(key, linked["files"])
                target.unlink()
                backup.rename(target)
                symlink_verified = True
            report = dict(scope="actual original export_source, exact sanitized source exception only",
                          exporter_sha256=hashlib.sha256(candidate).hexdigest(),
                          template_sha256=hashlib.sha256(template_bytes).hexdigest(),
                          exact_template_exported_unchanged=True,
                          arbitrary_private_tpl_excluded=excluded,
                          original_known_secret_gate_refused=True,
                          original_credential_shape_gate_refused=True,
                          original_oem_source_closure_preserved=True,
                          original_doubao_exact_rule_preserved_with_explicit_synthetic_fixture=True,
                          exact_path_symlink_excluded=symlink_verified,
                          private_uploads_read=False, network_or_device=False)
            evidence = os.environ.get("LX06_PHONE_EXPORT_EVIDENCE")
            if evidence:
                evidence = Path(evidence)
                evidence.mkdir(parents=True, exist_ok=True)
                (evidence / "report.json").write_text(json.dumps(report, indent=2) + "\n")
                shutil.copyfile(destination / "source-manifest.json", evidence / "actual-source-manifest.json")
                shutil.copyfile(destination / key, evidence / "actual-doubao-phone.sh.tpl")
            print(json.dumps(report), flush=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
