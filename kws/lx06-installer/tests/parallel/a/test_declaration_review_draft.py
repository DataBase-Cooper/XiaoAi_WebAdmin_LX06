"""T21 actual native candidate -> pinned B K3, synthetic owner callbacks only."""
from copy import deepcopy
import ctypes as C
from dataclasses import replace
import fcntl
import json
import unittest

import test_ctl_owner_draft as native_tests
import declaration_review_draft as api
import review_transaction_draft as reviewed
from settings_draft import Invalid


class DeclarationReview(unittest.TestCase):
    setUpClass = classmethod(native_tests.CtlOwner.setUpClass.__func__)
    request = staticmethod(native_tests.CtlOwner.request)

    def setUp(self):
        native_tests.CtlOwner.setUp(self)
        self.header = native_tests.generator_tests.generator.render_qishui()
        self.reports = []
        self.steps = [{"op": "play", "params": {"query": "曲目"}}]
        self.settings = {"volume": 70}
        self.rings = []

    def load(self, extra=""):
        self.h.write_script(self.header.split("\nexit 2", 1)[0] + "\n" + extra + "\n")
        self.session.load()

    def declaration(self, pointer=None, app="qishui", session="command"):
        if pointer is not None:
            return api.native_declaration(self.session.lib, pointer, app, session)
        captured = []
        self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "resume"}), lambda _: True,
                           declarations=lambda p: captured.append(self.declaration(p, app, session)) is None)
        return captured[0]

    def audit(self, declaration, **kwargs):
        return api.audit_declaration(declaration, kwargs.pop("caps", self.caps), self.k3,
                                     source=kwargs.pop("source", "snapshot"),
                                     resolve_steps=kwargs.pop("resolve_steps", lambda app, raw: deepcopy(self.steps)),
                                     resolve_settings=kwargs.pop("resolve_settings", lambda app, raw: deepcopy(self.settings)),
                                     ring_owner=kwargs.pop("ring_owner", lambda app, raw: self.rings.append((app, raw)) is None),
                                     **kwargs)

    def test_native_view_copies_borrowed_strings_and_keeps_partial_audio(self):
        self.load("# LX06-QISHUI-SET: volume=70\n# LX06-WORKFLOW-QISHUI: owner expression")
        value = self.declaration()
        self.assertEqual(value.audio, (("mic", "close"), ("speaker", "open"), ("ring", "close")))
        self.assertEqual((value.workflow, value.settings), ("owner expression", "volume=70"))
        self.load("# LX06-WORKFLOW-QISHUI: replacement")
        self.assertEqual(value.workflow, "owner expression")
        self.assertNotIn("@@TOKEN@@", repr(value))

    def test_all_current_apps_are_audited_in_native_order_and_missing_mode_refuses(self):
        self.header = self.header.replace("# LX06-PHONE-APPS: qishui", "# LX06-PHONE-APPS: qishui,doubao")
        self.load("# LX06-HANGUP-DOUBAO: 挂断\n# LX06-DOUBAO-AUDIO: mic=open,speaker=open,ring=open")
        def audit(pointer):
            result = api.audit_native_declarations(
                self.session.lib, pointer, {"doubao": "voice", "qishui": "command"},
                self.caps, self.k3, source="snapshot",
                resolve_steps=lambda app, raw: [{"op": "state" if app == "qishui" else "call.start", "params": {}}])
            self.reports.append(result)
            return True
        self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"}), lambda _: True,
                           declarations=audit)
        self.assertEqual([r["app"] for r in self.reports[0]], ["qishui", "doubao"])
        self.assertEqual([r["cancel"] for r in self.reports[0]], ["pause_hold", "freeze_only"])
        before = self.h.path.read_bytes()
        def missing(pointer):
            api.audit_native_declarations(self.session.lib, pointer, {"qishui": "command"}, None, None)
            return True
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "resume"}), lambda _: True,
                               declarations=missing)
        self.assertEqual(self.h.path.read_bytes(), before)

    def test_later_app_failure_rejects_entire_native_candidate(self):
        self.header = self.header.replace("# LX06-PHONE-APPS: qishui", "# LX06-PHONE-APPS: qishui,doubao")
        self.load("# LX06-HANGUP-DOUBAO: 挂断")
        seen = []
        def resolve(app, raw):
            seen.append(app)
            return [{"op": "state" if app == "qishui" else "unknown", "params": {}}]
        def audit(pointer):
            api.audit_native_declarations(self.session.lib, pointer,
                                         {"qishui": "command", "doubao": "voice"}, self.caps, self.k3,
                                         source="snapshot", resolve_steps=resolve)
            return True
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"}), lambda _: True,
                               declarations=audit)
        self.assertEqual(seen, ["qishui", "doubao"])
        self.assertFalse(self.h.path.exists())

    def test_native_session_owner_enforces_exit_instead_of_guessing_from_app_audio(self):
        self.load()
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.declaration(session="voice")
        with self.assertRaisesRegex(Invalid, "session_owner"):
            api.native_declaration(self.session.lib, C.c_void_p(), "qishui", "guess")
        self.assertEqual(self.declaration().app, "qishui")

    def test_offline_without_caps_keeps_references_unverified_without_resolving(self):
        self.load("# LX06-WORKFLOW-QISHUI: flow:unapproved")
        out = api.audit_declaration(self.declaration(), None, None)
        self.assertEqual(out, dict(status="unverified", runtime_authorized=False,
                                   ring_checked=True, operations=[], pending=[]))

    def test_source_pairing_and_caps_owner_missing_are_explicit(self):
        self.load()
        declaration = self.declaration()
        for caps, source in ((self.caps, "none"), (None, "snapshot"), (None, "online"), (None, "bad")):
            with self.subTest(source=source), self.assertRaisesRegex(Invalid, "caps_source"):
                api.audit_declaration(declaration, caps, self.k3, source=source)
        with self.assertRaisesRegex(Invalid, "caps_owner_missing"):
            api.audit_declaration(declaration, self.caps, None, source="snapshot")

    def test_pinned_owner_supplies_each_session_timeout_end_and_cancel(self):
        self.load()
        self.steps = [{"op": "play", "params": {"query": "曲目"}}, {"op": "stop", "params": {}}]
        for source in ("online", "snapshot"):
            out = self.audit(self.declaration(), source=source)
            self.assertEqual([v["session"] for v in out["operations"]], ["keep", "end"])
            self.assertEqual([v["timeout_ms"] for v in out["operations"]], [20000, 6000])
            self.assertEqual((out["cancel"], out["connect_timeout_ms"]), ("pause_hold", 15000))
            self.assertTrue(all(v["end_op"] == "stop" for v in out["operations"]))
            self.assertFalse(out["runtime_authorized"])
        caps = deepcopy(self.caps)
        for op in caps["apps"][0]["ops"]:
            op.pop("session", None)
        out = self.audit(self.declaration(), caps=caps)
        self.assertEqual([v["session"] for v in out["operations"]], ["keep", "keep"])

    def test_set_keys_and_audio_are_checked_by_same_owner_for_every_step(self):
        self.load("# LX06-QISHUI-SET: owner literal")
        value = self.declaration()
        self.assertEqual(self.audit(value)["status"], "snapshot-unverified-online")
        self.settings = {"undeclared": 70}
        with self.assertRaisesRegex(Invalid, "declaration_owner_refused"):
            self.audit(value)
        self.settings = {"volume": 70}
        with self.assertRaisesRegex(Invalid, "declaration_owner_refused"):
            self.audit(replace(value, audio=(("mic", "open"),)))
        self.steps = [{"op": "play", "params": {}}, {"op": "unknown", "params": {}}]
        with self.assertRaisesRegex(Invalid, "declaration_owner_refused"):
            self.audit(value)

    def test_parameter_types_and_second_step_ranges_use_b_not_new_validator(self):
        self.load()
        for bad in ({"op": "control", "params": {"op": "loop", "mode": "2"}},
                    {"op": "control", "params": {"op": "loop", "mode": 7}},
                    {"op": "play", "params": {"query": "x" * 65}}):
            self.steps = [{"op": "state", "params": {}}, bad]
            with self.subTest(bad=bad), self.assertRaisesRegex(Invalid, "declaration_owner_refused"):
                self.audit(self.declaration())

    def test_owner_typed_values_are_not_coerced_through_json(self):
        self.load("# LX06-QISHUI-SET: owner expression")
        caps = deepcopy(self.caps)
        caps["parameter_keys"].append("1")
        self.settings = {1: 70}
        with self.assertRaisesRegex(Invalid, "declaration_owner_refused"):
            self.audit(self.declaration(), caps=caps)
        self.settings = {"volume": 70}
        self.steps = tuple(self.steps)
        with self.assertRaisesRegex(Invalid, "resolved_workflow"):
            self.audit(self.declaration())

    def test_resolver_is_opaque_including_flow_and_no_default_op_is_invented(self):
        self.load("# LX06-WORKFLOW-QISHUI: flow:pending_owner")
        value = self.declaration()
        seen = []
        def resolve(app, raw):
            seen.append((app, raw))
            return [{"op": "state", "params": {}}]
        self.assertEqual(self.audit(value, resolve_steps=resolve)["operations"][0]["op"], "state")
        self.assertEqual(seen, [("qishui", "flow:pending_owner")])
        with self.assertRaisesRegex(Invalid, "workflow_owner_missing"):
            self.audit(value, resolve_steps=None)
        with self.assertRaisesRegex(Invalid, "declaration_owner_refused"):
            self.audit(value, resolve_steps=lambda *args: [{"op": "flow:pending_owner", "params": {}}])
        self.load()
        self.audit(self.declaration(), resolve_steps=resolve)
        self.assertEqual(seen[-1], ("qishui", ""))

    def test_nonempty_set_needs_owner_empty_set_never_calls_resolver(self):
        self.load()
        self.audit(self.declaration(), resolve_settings=None)
        self.load("# LX06-QISHUI-SET: volume=70")
        with self.assertRaisesRegex(Invalid, "set_owner_missing"):
            self.audit(self.declaration(), resolve_settings=None)

    def test_bad_resolver_outputs_refuse_without_private_text(self):
        self.load("# LX06-QISHUI-SET: private fixture expression")
        value = self.declaration()
        for bad in (None, {}, [], [{"op": "play"}], [{"op": "play", "params": {}, "extra": 1}],
                    [{"op": "play", "params": {}}] * 129, [{"op": "play", "params": {"query": "x" * 8193}}]):
            with self.subTest(kind=type(bad)), self.assertRaises(Invalid) as cm:
                self.audit(value, resolve_steps=lambda *args: bad)
            self.assertNotIn("private fixture expression", str(cm.exception))
        for bad in (None, [], {"volume": float("nan")}, {"volume": object()}):
            with self.subTest(kind=type(bad)), self.assertRaises(Invalid):
                self.audit(value, resolve_settings=lambda *args: bad)

    def test_owner_exceptions_and_interrupts_do_not_escape_private_details(self):
        self.load("# LX06-QISHUI-SET: private fixture expression")
        for error in (RuntimeError("private fixture expression"), KeyboardInterrupt()):
            def fail(*args): raise error
            for field in ("resolve_settings", "resolve_steps"):
                with self.subTest(field=field), self.assertRaises(Invalid) as cm:
                    self.audit(self.declaration(), **{field: fail})
                self.assertNotIn("private fixture expression", str(cm.exception))

    def test_ring_is_local_owner_checked_even_without_caps_no_path_opened(self):
        self.load("# LX06-QISHUI-RING-TONE: $(fixture-do-not-execute)")
        value = self.declaration()
        for accepted in (False, 1, None):
            with self.subTest(accepted=accepted), self.assertRaisesRegex(Invalid, "ring_owner_refused"):
                api.audit_declaration(value, None, None, ring_owner=lambda *args: accepted)
        with self.assertRaisesRegex(Invalid, "ring_owner_missing"):
            api.audit_declaration(value, None, None)
        out = api.audit_declaration(value, None, None, ring_owner=lambda *args: True)
        self.assertTrue(out["ring_checked"])
        self.assertEqual(out["status"], "unverified")

    def test_connection_override_does_not_inherit_window_or_invent_app_default(self):
        self.load("# LX06-QISHUI-CONNECT-TIMEOUT: 30000")
        result = self.audit(self.declaration())
        self.assertEqual(result["connect_timeout_ms"], 30000)
        self.assertEqual(result["pending"], ["connection_timeout_policy"])
        self.load()
        caps = deepcopy(self.caps)
        caps["apps"][0].pop("connection")
        self.assertIsNone(self.audit(self.declaration(), caps=caps)["connect_timeout_ms"])

    def test_end_op_is_checked_with_empty_params_and_absent_end_has_no_fallback(self):
        self.load()
        caps = deepcopy(self.caps)
        caps["apps"][0]["session"].pop("end_op")
        self.assertIsNone(self.audit(self.declaration(), caps=caps)["operations"][0]["end_op"])
        caps["apps"][0]["session"]["end_op"] = "control"  # required op param missing
        with self.assertRaisesRegex(Invalid, "declaration_owner_refused"):
            self.audit(self.declaration(), caps=caps)

    def test_native_effective_overrides_beat_defaults_during_locked_review(self):
        self.load()
        # HANGUP is an existing editable CTL key; AUDIO stays outside that
        # allowlist. Supply the missing voice exit through a current override.
        self.h.save({"LX06-HANGUP-QISHUI": "用户挂断"})
        seen = []
        def audit(pointer):
            value = self.declaration(pointer, session="voice")
            seen.append(value)
            self.audit(value)
            return True
        self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"}), lambda _: True,
                           declarations=audit)
        self.assertEqual(len(seen), 1)
        before = self.h.path.read_bytes()
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.session.write(self.request(keys=["LX06-HANGUP-QISHUI"]), lambda _: True,
                               declarations=audit)
        self.assertEqual(self.h.path.read_bytes(), before)
        self.assertFalse(list(self.h.store.glob("*.new")))

    def test_reviewed_transaction_uses_same_lease_current_native_view_and_cancellation(self):
        self.load("# LX06-QISHUI-SET: volume=70\n# LX06-QISHUI-RING-TONE: default")
        data = dict(modes={"qishui": "command"}, other_views=[], local_wakes=[],
                    caps=self.caps, source="snapshot")
        class Lease:
            def __init__(self): self.data, self.released = data, 0
            def current(self): return True
            def release(self): self.released += 1
        leases, stopped = [], [False]
        def acquire():
            with (self.h.store / ".lock").open("rb") as fd:
                with self.assertRaises(BlockingIOError): fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            lease = Lease(); leases.append(lease); return lease
        def declarations(pointer, snapshot):
            self.reports.append(self.audit(self.declaration(pointer), caps=snapshot["caps"], source=snapshot["source"]))
            stopped[0] = True
            return True
        editor = reviewed.ReviewedTransaction(self.session, self.h.script.name, self.k4, self.owner,
                                              k3=self.k3, declarations=declarations)
        with self.assertRaisesRegex(Invalid, "operation_cancelled"):
            editor.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"}), acquire,
                         control=reviewed.OperationControl(cancelled=lambda: stopped[0]))
        self.assertFalse(self.h.path.exists())
        self.assertEqual(leases[0].released, 1)
        self.assertEqual(self.rings, [("qishui", "default")])

    def test_success_and_noop_restore_all_audit_and_keep_private_fields_out(self):
        self.load("# LX06-QISHUI-SET: volume=70")
        self.h.invoke("save", dict(action="save", values=dict(model="user", opaque="fixture_private")))
        def audit(pointer):
            self.reports.append(self.audit(self.declaration(pointer)))
            return True
        request = self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"})
        for req in (request, request, self.request(keys=["LX06-QISHUI-CTL-TIMEOUT"])):
            shown = self.session.write(req, lambda _: True, declarations=audit)
            self.assertEqual(shown["status"], "offline_unverified")
        self.assertEqual(len(self.reports), 3)
        self.assertEqual(self.h.stored()["opaque"], "fixture_private")
        self.assertNotIn("fixture_private", json.dumps(self.reports))
        self.assertNotIn("曲目", json.dumps(self.reports, ensure_ascii=False))

    def test_native_callback_refuses_nonbooleans_exceptions_reentry_and_stale_script(self):
        self.load()
        for decision in (False, 1, None):
            with self.subTest(decision=decision), self.assertRaisesRegex(Invalid, "owner_audit_refused"):
                self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"}), lambda _: True,
                                   declarations=lambda p: decision)
        def reentry(pointer):
            self.session.close()
            return True
        with self.assertRaisesRegex(Invalid, "owner_audit_refused"):
            self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"}), lambda _: True,
                               declarations=reentry)
        def stale(pointer):
            with self.h.script.open("a") as f: f.write("# body changed\n")
            return True
        with self.assertRaisesRegex(Invalid, "script_or_dependency_changed"):
            self.session.write(self.request({"LX06-QISHUI-CTL-TIMEOUT": "end"}), lambda _: True,
                               declarations=stale)
        self.assertFalse(self.h.path.exists())


if __name__ == "__main__":
    unittest.main()
