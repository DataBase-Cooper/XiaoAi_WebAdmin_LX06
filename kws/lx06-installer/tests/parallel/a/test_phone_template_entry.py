"""Generated reusable phone upload -> normal T22 get/joint save -> saved caps.

Reuse the unchanged original normal-handler, real keeper and TLS consumer.
Only the original test's private filesystem paths are substituted.
"""
import fcntl
import hashlib
import os
import json
import subprocess
import sys
import unittest
from pathlib import Path
import test_native_token_entry as normal


class PhoneTemplateEntry(normal.NativeTokenEntry):
    def test_original_builder_template_get_joint_save_and_same_saved_caps(self):
        generated = self.base / "generated" / "target.sh"
        builder = normal.INSTALLER / "runtime/model-adapter/build_phone.py"
        self.compile([sys.executable, str(builder), str(generated)])
        subprocess.run(["sh", "-n", str(generated)], check=True)
        generated_bytes = generated.read_bytes()
        # The original normal-handler fixture publishes a root-owned app file.
        # Deploy exactly the builder output; no hand-written test declaration.
        self.write(self.script, generated_bytes)
        self.source = self.script.read_text()
        for case, phone, speaker in (("nonempty", "phone-one", "speaker-one"),
                                     ("empty", "", "")):
            if os.environ.get("LX06_PHONE_TEMPLATE_ALLOWLIST_CASE", "all") not in ("all", case):
                continue
            with self.subTest(allowlists=case):
                self.values = dict(host="127.0.0.1", port="18765", ca_file=str(self.cert),
                                   spki=self.pin, token=self.token,
                                   phone_allowlist=phone, speaker_allowlist=speaker)
                peer = self.peer()
                status, response = self.call()
                self.assertEqual(status, 200, response)
                self.assertIn("native_token", response)
                fields = {f["name"]: f for f in response["schema"]["fields"]}
                self.assertEqual(set(fields), set(self.values))
                self.assertEqual(fields["token"]["type"], "password")
                self.assertEqual(fields["token"]["maxBytes"], 128)
                self.assertEqual(set(response["schema"]["actions"][0]["fields"]), set(self.values))
                self.assertNotIn("token", response["native_token"]["values"])
                ticket = response["native_token"]["ticket"]
                status, saved = self.post(ticket)
                self.assertEqual(status, 200, saved)
                self.assertTrue(saved["saved"], saved)
                observed = dict(case=self.id(), allowlist_case=case,
                                saved=bool(saved.get("saved")), ready=bool(saved.get("ready")),
                                tls_requests=len(peer.requests), response=saved,
                                stored_empty_allowlists=bool(self.record.exists() and
                                    json.loads(self.record.read_bytes()).get("phone_allowlist") == "" and
                                    json.loads(self.record.read_bytes()).get("speaker_allowlist") == ""))
                (self.base / ("generated-"+case+"-observation.json")).write_text(json.dumps(observed, indent=2))
                self.assertTrue(saved.get("ready"), observed)
                self.assertEqual(len(peer.requests), 1)
                self.assertEqual(peer.frames.qsize(), 1)
                stored = self.record.read_bytes()
                self.assertEqual(json.loads(stored), self.values)
                self.assertEqual(json.loads(stored)["phone_allowlist"], phone)
                self.assertEqual(json.loads(stored)["speaker_allowlist"], speaker)
                inode = self.record.stat().st_ino
                # The same original entry ticket cannot save or dial a second time.
                self.assertEqual(self.post(ticket)[0], 409)
                self.assertEqual(self.record.read_bytes(), stored)
                self.assertEqual(self.record.stat().st_ino, inode)
                self.assertEqual(len(peer.requests), 1)
                status, loaded = self.call()
                self.assertEqual(status, 200, loaded)
                public = loaded["native_token"]["values"]
                self.assertEqual(public, {k: v for k, v in self.values.items() if k != "token"})
                self.assertNotIn("token", public)
                self.assertEqual(self.script.read_bytes(), generated_bytes)
                self.results.append(dict(case=self.id(),
                    consumer="original builder -> normal h_extension get/joint save -> same saved B16 TLS caps",
                    generated_source_sha256=hashlib.sha256(generated_bytes).hexdigest(),
                    template_sha256=hashlib.sha256((normal.INSTALLER / "scripts/examples/user-scripts/phone-bridge-v1/doubao_phone.sh.tpl").read_bytes()).hexdigest(),
                    saved_record_sha256=hashlib.sha256(stored).hexdigest(),
                    allowlist_case=case, native_entry=True, saved_once=True,
                    original_allowlists_retained=True,
                    original_caps_requests=1, replay_http=409,
                    source_unchanged=True, password_hidden=True,
                    real_keeper=True, fixture_permission_macros=False,
                    microphone_or_device_acceptance=False))



    def test_empty_lists_do_not_fill_missing_partial_wrong_type_or_current_lock(self):
        generated = self.base / "negative-generated" / "target.sh"
        self.compile([sys.executable, str(normal.INSTALLER / "runtime/model-adapter/build_phone.py"), str(generated)])
        self.write(self.script, generated.read_bytes())
        self.source = self.script.read_text()
        self.values = dict(host="127.0.0.1", port="18765", ca_file=str(self.cert),
                           spki=self.pin, token=self.token,
                           phone_allowlist="", speaker_allowlist="")
        refused = []
        cases = [("missing-phone", "phone_allowlist", "missing"),
                 ("missing-speaker", "speaker_allowlist", "missing"),
                 ("partial", None, "partial"),
                 ("wrong-list-type", "phone_allowlist", []),
                 ("wrong-null-type", "speaker_allowlist", None),
                 ("blank-host", "host", ""), ("blank-ca", "ca_file", ""),
                 ("blank-spki", "spki", ""), ("blank-port", "port", ""),
                 ("blank-token", "token", ""), ("long-token", "token", "x" * 129)]
        for case, key, value in cases:
            with self.subTest(case=case):
                self.record.unlink(missing_ok=True)
                peer = self.peer()
                ticket = self.load()
                values = dict(self.values)
                if value == "missing":
                    del values[key]
                elif value == "partial":
                    values = {"host": values["host"], "port": values["port"]}
                else:
                    values[key] = value
                status, result = self.post(ticket, values)
                self.assertFalse(result.get("ready"), (case, status, result))
                self.assertEqual(peer.requests, [], (case, status, result))
                if self.record.exists():
                    stored = json.loads(self.record.read_bytes())
                    if value == "missing":
                        self.assertNotIn(key, stored)
                    if value == "partial":
                        self.assertNotIn("phone_allowlist", stored)
                        self.assertNotIn("speaker_allowlist", stored)
                refused.append(dict(case=case, http=status, tls_requests=0,
                                    saved=result.get("saved"), ready=False))
        self.record.unlink(missing_ok=True)
        # Explicit empty-list record is complete and otherwise valid. Holding
        # the ORIGINAL settings lock still excludes its actual normal save.
        self.write(self.record, json.dumps(self.values))
        before = self.record.read_bytes()
        peer = self.peer()
        ticket = self.load()
        with (self.settings / ".lock").open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            status, result = self.post(ticket)
            self.assertFalse(result.get("ready"), result)
            self.assertEqual(peer.requests, [])
            self.assertEqual(self.record.read_bytes(), before)
        refused.append(dict(case="original-current-lock", http=status,
                            tls_requests=0, record_unchanged=True))
        self.results.append(dict(case=self.id(), guards=refused,
                                 source_unchanged=self.script.read_bytes() == generated.read_bytes(),
                                 filled_missing_values=False, permissions_changed=False))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(PhoneTemplateEntry(name)
        for name in PhoneTemplateEntry.__dict__ if name.startswith("test_"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
