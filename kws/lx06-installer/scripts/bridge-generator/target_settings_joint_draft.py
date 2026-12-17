"""HOST FIXTURE ONLY: complete editors borrow the existing joint owner.

Same snapshot, selection, full audit, settings -> wake locks and binding writer.
No new binding parser/store, automatic retry/repair, runtime grant or route.
"""
import ctypes as C
import os
import json

from owner_transaction_draft import Gate, ScopedAudit
from recognition_joint_service_draft import Observation, Receipt
from recognition_target_save_draft import RecognitionTargetSave
from recognition_target_settings_form_draft import TargetSettingsFormService, TargetSettingsHttpService
from recognition_target_view_draft import RecognitionTargetView, MAX_BYTES
from recognition_transaction_draft import Resolve, Ready
from selection_catalog_draft import Root
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class JointTargetSave(RecognitionTargetSave):
    def __init__(self, session, *, gate, budget=MAX_BYTES):
        if not getattr(session, '_joint_wake', None) or not getattr(session, '_joint_locks', None):
            raise Invalid('target_joint_roots_required')
        native = getattr(session.lib, 'recognition_target_joint_apply', None)
        if native is None:
            raise Invalid('target_joint_entry_required')
        self.receipt = None
        super().__init__(session, gate=gate, budget=budget)
        native.argtypes = [*session.lib.recognition_target_preview.argtypes,
                           C.c_char_p, C.c_char_p, C.POINTER(Receipt)]

        def edit(*args):
            preview = self._reviewing
            if not preview:
                self.spent = True
            receipt = Receipt(-1, 0, 0, -1, 0)
            self.receipt = None
            connection = getattr(self, '_connection', None)
            selected = native
            extra = []
            if connection is not None:
                selected = session.lib.recognition_target_joint_apply_values
                selected.argtypes = [*native.argtypes, C.c_char_p]
                extra = [json.dumps(connection, ensure_ascii=False, allow_nan=False).encode()]
            rc = selected(*args, session.roots, session.ancestors, self.budget,
                        C.byref(self._result), os.fsencode(session._joint_wake),
                        os.fsencode(session._joint_locks), C.byref(receipt), *extra)
            self.receipt = {key: getattr(receipt, key) for key, _ in Receipt._fields_}
            return rc
        self._native_edit = edit

    def _load_snapshot(self, session, *, gate, budget):
        if type(budget) is not int or not 0 <= budget <= MAX_BYTES or not callable(gate):
            raise Invalid('target_joint_read_request')
        # Configure the original immutable snapshot owner, without loading a
        # second revision. Only the existing joint reader supplies its handle.
        view = object.__new__(RecognitionTargetView)
        view.lib, view.handle = session.lib, C.c_void_p()
        view.lib.recognition_target_view_close.argtypes = [C.c_void_p]
        view.lib.recognition_target_view_close.restype = None
        view.lib.recognition_target_view_data.argtypes = [C.c_void_p, C.POINTER(C.c_size_t)]
        view.lib.recognition_target_view_data.restype = C.c_void_p
        native = session.lib.recognition_target_joint_read_selected
        native.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p,
            C.c_char_p, Resolve, Ready, ScopedAudit, Gate, C.c_char_p, C.c_char_p,
            C.POINTER(Root), C.POINTER(C.c_void_p), C.POINTER(C.c_void_p),
            C.POINTER(Observation), C.c_size_t]
        # Use the same scoped original audit as saves. The form lends it before
        # constructing an editor; it must not be a permissive replacement.
        audit = getattr(session, '_joint_read_audit', None)
        if not callable(audit):
            raise Invalid('target_joint_read_audit_required')

        @ScopedAudit
        def review(raw, scope, _):
            import json
            try:
                session._scope = C.c_void_p(scope)
                return 0 if audit(json.loads(raw)) is True else -1
            except BaseException:
                return -1
            finally:
                session._scope = None

        @Gate
        def current(_):
            try:
                return 0 if gate() is True else -1
            except BaseException:
                return -1

        observation = Observation()
        session.busy = True
        try:
            rc = native(session.dir, session.parent, session.entry, session.name,
                session._script_root, session._field, session._resolve, session._ready,
                review, current, os.fsencode(session._joint_wake), os.fsencode(session._joint_locks),
                session.roots, session.ancestors, C.byref(view.handle), C.byref(observation), budget)
            if rc:
                view.close()
                raise Invalid('target_joint_read_refused')
            self.observation = {key: getattr(observation, key) for key, _ in Observation._fields_}
            return view
        except BaseException:
            view.close()
            raise
        finally:
            session.busy = False

    def save(self, *args, **kwargs):
        result = super().save(*args, **kwargs)
        if result['rc'] == 2:
            result['outcome'] = 'unbind_failed'
        return result


class JointTargetSettingsFormService(TargetSettingsFormService):
    _editor_class = JointTargetSave

    def readback(self):
        self._available()
        # The bounded observer is per native operation, including load/read.
        if self._review_audit:
            self._review_audit.begin()
        self._session._joint_read_audit = self._audit
        try:
            result = super().readback()
            result['observation'] = dict(self._staged.observation)
            return result
        except BaseException:
            self._release()
            self._candidate = self._revision = None
            raise
        finally:
            self._session._joint_read_audit = None
            if self._review_audit:
                self._review_audit.end()

    def _apply(self, request, preview):
        editor = self._editor
        # A30 original extension entry supplies only dirty ordinary fields.
        # Native schema/merge remains the sole validator and saving owner.
        connection = None
        if type(request) is dict and 'connection' in request:
            request = dict(request)
            connection = request.pop('connection')
            if type(connection) is not dict or editor is None:
                raise Invalid('target_connection_request')
        if editor is not None:
            editor._connection = connection
        try:
            result = super()._apply(request, preview)
        finally:
            if editor is not None:
                editor._connection = None
        if editor and editor.receipt is not None:
            result['joint'] = dict(editor.receipt)
        if not preview and result['rc'] == 2:
            result['outcome'] = 'unbind_failed'
        return result


class JointTargetSettingsHttpService(TargetSettingsHttpService):
    _form_service = JointTargetSettingsFormService
