"""LX06_TEST_FIXTURE_ONLY: retained selection + original recognition writer.

No Python policy merge, second parser, settings store, fallback or retry. Root
and record lifetimes belong to the same native owner/selector. Product handler,
device policy placement, real model/caps/session and upload writers stay gated.
"""
import ctypes as C

from recognition_transaction_draft import RecognitionEdits
from selection_catalog_draft import SelectedTransaction, Root
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class SelectedRecognitionTransaction(RecognitionEdits, SelectedTransaction):
    def __init__(self, library, persistent, uploads, metadata, name, *, field, app, resolve, ready):
        super().__init__(library, persistent, uploads, metadata, name)
        self._configure_recognition(field=field, app=app, resolve=resolve, ready=ready)
        try:
            native = self.lib.rec_selection_apply_loaded
            native.argtypes = [*self.lib.rec_owner_apply_loaded.argtypes,
                               C.POINTER(Root), C.POINTER(C.c_void_p)]
            # Bind only the trusted roots; the existing method supplies every
            # edit/audit/gate/output argument unchanged to the original writer.
            def edit(*args):
                return native(*args, self.roots, self.ancestors)
            self._native_edit = edit
        except BaseException:
            self.close()
            raise Invalid('recognition_selection_unavailable') from None
