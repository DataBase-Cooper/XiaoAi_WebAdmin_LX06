"""Fixture-only whole-record forget in the original selected native owner."""
import ctypes as C
import json

from recognition_selection_draft import SelectedRecognitionTransaction
from recognition_transaction_draft import Resolve, Ready
from owner_transaction_draft import ScopedAudit, Gate
from selection_catalog_draft import Root
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class Receipt(C.Structure):
    _fields_ = [('helper_result', C.c_int), ('unlinked', C.c_int), ('sync_failed', C.c_int)]


class ForgettableRecognitionTransaction(SelectedRecognitionTransaction):
    def forget_record(self, audit, *, gate):
        """Delete the ENTIRE record after reviewing the default candidate.

        Explicit read/rebuild follows success or uncertain synchronization.
        No Python merge, automatic retry, model/binding owner or run grant.
        """
        self._available()
        if not callable(audit) or not callable(gate):
            raise Invalid('recognition_forget_request')
        try:
            native = self.lib.rec_selection_forget_loaded
        except AttributeError:
            raise Invalid('recognition_forget_unavailable') from None
        native.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p,
            C.c_char_p, Resolve, Ready, C.c_void_p, ScopedAudit, C.c_void_p, Gate,
            C.c_void_p, C.POINTER(Root), C.POINTER(C.c_void_p), C.POINTER(Receipt)]

        @ScopedAudit
        def review(candidate, scope, _):
            try:
                # The selector is already retained by native code; do not
                # reacquire a catalog and omit its recognition policy audit.
                return 0 if audit(json.loads(candidate)) is True else -1
            except BaseException:
                return -1

        @Gate
        def current(_):
            try:
                return 0 if gate() is True else -1
            except BaseException:
                return -1

        receipt = Receipt()
        self.busy = True
        try:
            rc = native(self.dir, self.parent, self.entry, self.name, self.revision,
                self._field, self._resolve, self._ready, None, review, None, current, None,
                self.roots, self.ancestors, C.byref(receipt))
        finally:
            self.busy = False
        return dict(fixture_only=True, runtime_authorized=False, rc=rc,
            receipt={name: getattr(receipt, name) for name, _ in Receipt._fields_} if rc >= 0 else None)
