"""HOST ONLY: explicit binding review/confirmation over the retained editor.

The editor and session are exclusively borrowed until close. No HTTP/product
route, implicit settings save, automatic repair/retry or runtime permission.
"""
import ctypes as C
import json
import os

from owner_transaction_draft import ScopedAudit, Gate
from recognition_transaction_draft import Resolve, Ready
from selection_catalog_draft import Root
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class BindingReceipt(C.Structure):
    _fields_ = [(name, C.c_int) for name in ('attempted', 'renamed', 'uncertain')]


class TargetOfficialBinding:
    def __init__(self, editor, *, fixture_only=False):
        if fixture_only is not True:
            raise Invalid('official_binding_fixture')
        editor._available()
        self.editor = editor
        self.session = editor.session
        self.handle = C.c_void_p()
        self.spent = self.closed = self.busy = False
        self.lib = self.session.lib
        self.native = self.lib.target_official_binding
        self.native.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p,
            C.c_char_p, Resolve, Ready, C.c_void_p, ScopedAudit, C.c_void_p, Gate, C.c_void_p,
            C.POINTER(Root), C.POINTER(C.c_void_p), C.c_char_p, C.c_char_p, C.c_size_t,
            C.POINTER(C.c_void_p), C.c_int, C.POINTER(BindingReceipt)]
        self.lib.target_official_binding_close.argtypes = [C.c_void_p]
        self.lib.target_official_binding_close.restype = None
        self.lib.target_official_binding_observation.argtypes = [C.c_void_p, C.c_int]

    def _call(self, audit, gate, confirm):
        if self.closed or self.busy or self.spent or not callable(audit) or not callable(gate):
            raise Invalid('official_binding_unavailable')
        self.editor._available()
        session = self.session

        @ScopedAudit
        def review(raw, scope, _):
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

        if confirm:
            if not self.handle:
                raise Invalid('official_binding_review_required')
            self.spent = self.editor.spent = True
        self.busy = session.busy = True
        receipt = BindingReceipt()
        try:
            rc = self.native(session.dir, session.parent, session.entry, session.name,
                self.editor.snapshot.handle, session._field, session._resolve, session._ready, None,
                review, None, current, None, session.roots, session.ancestors,
                os.fsencode(session._joint_wake), os.fsencode(session._joint_locks), self.editor.budget,
                C.byref(self.handle), confirm, C.byref(receipt))
            result = dict(fixture_only=True, runtime_authorized=False, rc=rc,
                outcome={0:'confirmed' if confirm else 'reviewed', 1:'uncertain'}.get(rc, 'refused'), needs_readback=bool(confirm),
                receipt={name:getattr(receipt, name) for name, _ in receipt._fields_})
            if not confirm and rc == 0:
                result['observation'] = dict(binding=self.lib.target_official_binding_observation(self.handle, 0),
                    official_kws_enabled=self.lib.target_official_binding_observation(self.handle, 1))
            return result
        finally:
            self.busy = session.busy = False
            if confirm:
                self.close()  # retire approval before closing its borrowed snapshot
                self.editor.snapshot.close()

    def review(self, audit, *, gate):
        if self.handle:
            raise Invalid('official_binding_already_reviewed')
        return self._call(audit, gate, False)

    def confirm(self, audit, *, confirmed, gate):
        if confirmed is not True:
            raise Invalid('official_binding_confirmation_required')
        return self._call(audit, gate, True)

    def close(self):
        if self.busy or self.session.busy:
            raise Invalid('official_binding_busy')
        self.lib.target_official_binding_close(self.handle)
        self.handle = C.c_void_p()
        self.closed = True
