"""LX06_TEST_FIXTURE_ONLY: recognition edits in the original loaded owner.

No product placement of device-wide settings, binding writer, route or model
connector. The host supplies the explicit native field/App and model owners.
"""
import ctypes as C
import json

from owner_transaction_draft import NativeTransaction, ScopedAudit, Gate, CAP
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
Resolve = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p)
Ready = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_int, C.c_void_p)


class RecognitionEdits:
    """Shared native edit projection for flat and selected fixture sessions."""
    def _configure_recognition(self, *, field, app, resolve, ready):
        try:
            self._field = field.encode('ascii')
            # Explicit None selects the original script-wide channel projection.
            # Empty/invalid App names still go to native rejection, never an
            # implicit first-App choice or fallback from a misspelled App.
            self._app = None if app is None else app.encode('ascii')
            self._resolve, self._ready = resolve, ready
            self.lib.rec_owner_loaded_view.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p,
                Resolve, Ready, C.c_void_p, C.c_void_p]
            self.lib.rec_owner_apply_loaded.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
                C.c_void_p, C.c_char_p, C.c_char_p, C.c_char_p, C.c_size_t, C.c_char_p,
                C.c_size_t, C.c_int, C.c_int, Resolve, Ready, C.c_void_p,
                ScopedAudit, C.c_void_p, Gate, C.c_void_p, C.c_void_p, C.c_void_p]
            self._native_edit = self.lib.rec_owner_apply_loaded
        except BaseException:
            self.close()
            raise Invalid('recognition_owner_unavailable') from None

    def _project(self):
        out = C.create_string_buffer(CAP + 1)
        if self.lib.rec_owner_loaded_view(self.revision, self._field, self._app,
                                         self._resolve, self._ready, None, out):
            raise Invalid('recognition_view_refused')
        return json.loads(out.value)

    def load(self, *, gate=None):
        self._available()
        # Keep the old private revision if recognition projection is refused.
        old, self.revision = self.revision, C.c_void_p()
        try:
            ctl = super().load(gate=gate)
            self.busy = True
            try:
                recognition = self._project()
            finally:
                self.busy = False
        except BaseException:
            self.lib.ctl_owner_release(self.revision)
            self.revision = old
            raise
        self.lib.ctl_owner_release(old)
        return dict(fixture_only=True, runtime_authorized=False, ctl=ctl, **recognition)

    def write_observed(self, *args, **kwargs):
        # This new session must not accidentally use the inherited legacy CTL
        # writer and skip recognition validation. The old class keeps its ABI.
        raise Invalid('recognition_composed_entry_required')

    def edit_recognition(self, changes, audit, *, ctl=None, preview=False, gate=None, restore=None):
        """One native locked preview/save; no Python policy merging or retry.

        changes is ONLY the browser's dirty projection. The native owner reads
        its complete loaded record, applies the optional CTL edit and validates
        the complete candidate. An rc=1 returns no views and invalidates native
        revision readiness; explicit load is required. Every UI blocks its own
        repeated write after refusal/lost response through the existing controller.
        restore selects native override units, never replacement default values;
        both independent channels are restored as whole configuration items.
        """
        self._available()
        if (not isinstance(changes, dict) or not callable(audit) or type(preview) is not bool
                or (gate is not None and not callable(gate))):
            raise Invalid('recognition_owner_request')
        if ctl is not None and (not isinstance(ctl, dict) or set(ctl) != {'action', 'body'}
                or ctl['action'] not in ('ctl-save', 'ctl-restore')):
            raise Invalid('recognition_owner_request')
        # Projection only: native code owns unit/conflict/schema validation and
        # removal under the same lock. Never merge a policy or fill defaults.
        envelope = changes
        if restore is not None:
            if not isinstance(restore, list) or '$restore' in changes:
                raise Invalid('recognition_owner_request')
            envelope = dict(changes, **{'$restore': restore})
        raw = json.dumps(envelope, ensure_ascii=False, allow_nan=False).encode()
        ctl_raw = None if ctl is None else json.dumps(ctl['body'], ensure_ascii=False, allow_nan=False).encode()
        ctl_size = len(ctl_raw) if ctl_raw is not None else 0
        if max(len(raw), ctl_size) > CAP:
            raise Invalid('recognition_owner_capacity')

        @ScopedAudit
        def review(candidate, scope, _):
            try:
                self._scope = C.c_void_p(scope)
                return 0 if audit(json.loads(candidate)) is True else -1
            except BaseException:
                return -1
            finally:
                self._scope = None

        @Gate
        def check(_):
            try:
                return 0 if gate() is True else -1
            except BaseException:
                return -1

        ctl_out, rec_out = C.create_string_buffer(CAP + 1), C.create_string_buffer(CAP + 1)
        self.busy = True
        try:
            rc = self._native_edit(self.dir, self.parent, self.entry, self.name,
                self.revision, self._field, self._app, raw, len(raw), ctl_raw, ctl_size,
                ctl is not None and ctl['action'] == 'ctl-restore', preview, self._resolve, self._ready, None,
                review, None, check if gate is not None else Gate(), None, ctl_out, rec_out)
        finally:
            self.busy = False
        return dict(fixture_only=True, runtime_authorized=False, preview=preview, rc=rc,
                    ctl=json.loads(ctl_out.value) if rc == 0 else None,
                    recognition=json.loads(rec_out.value) if rc == 0 else None)


class NativeRecognitionTransaction(RecognitionEdits, NativeTransaction):
    def __init__(self, library, scripts, name, *, field, app, resolve, ready):
        super().__init__(library, scripts, name)
        self._configure_recognition(field=field, app=app, resolve=resolve, ready=ready)
