"""HOST ONLY: complete locked preview, using the original dirty-edit adapter.

One borrowed synchronous session. No save/retry/fallback or new policy merge.
The view has its own revision; session load/revision and disk remain unchanged.
"""
import ctypes as C
import json

from recognition_target_view_draft import RecognitionTargetView, MAX_BYTES
from recognition_transaction_draft import RecognitionEdits
from selection_catalog_draft import Root
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class RecognitionTargetPreview(RecognitionEdits):
    def __init__(self, session, *, gate, budget=MAX_BYTES):
        session._available()
        self.session = session
        self.budget = budget
        self._result = C.c_void_p()
        native = session.lib.recognition_target_preview
        native.argtypes = [*session.lib.rec_owner_apply_loaded.argtypes,
                           C.POINTER(Root), C.POINTER(C.c_void_p), C.c_size_t,
                           C.POINTER(C.c_void_p)]
        session.lib.recognition_target_preview_data.argtypes = [C.c_void_p, C.POINTER(C.c_size_t)]
        session.lib.recognition_target_preview_data.restype = C.c_void_p

        def edit(*args):
            return native(*args, session.roots, session.ancestors, self.budget, C.byref(self._result))
        self._native_edit = edit
        self.snapshot = self._load_snapshot(session, gate=gate, budget=budget)

    def _load_snapshot(self, session, *, gate, budget):
        return RecognitionTargetView(session, gate=gate, budget=budget)

    def __getattr__(self, name):
        return getattr(self.session, name)

    @property
    def revision(self):
        return self.snapshot.handle  # native boundary takes a snapshot, not a revision alias

    @property
    def busy(self):
        return self.session.busy

    @busy.setter
    def busy(self, value):
        self.session.busy = value

    @property
    def _scope(self):
        return self.session._scope

    @_scope.setter
    def _scope(self, value):
        self.session._scope = value

    def _available(self):
        self.session._available()
        if not self.snapshot.handle:
            raise Invalid('target_preview_closed')

    def preview(self, changes, audit, *, ctl=None, gate, restore=None):
        self._available()
        if not callable(gate):
            raise Invalid('target_preview_gate_required')
        try:
            result = RecognitionEdits.edit_recognition(self, changes, audit, ctl=ctl,
                                                       preview=True, gate=gate, restore=restore)
            if result['rc'] == 0:
                size = C.c_size_t()
                data = self.lib.recognition_target_preview_data(self._result, C.byref(size))
                if not data or size.value > self.budget:
                    raise Invalid('target_preview_output_refused')
                result['ctl'] = json.loads(C.string_at(data, size.value))
            return result
        finally:
            self.lib.recognition_target_view_close(self._result)
            self._result = C.c_void_p()

    def edit_recognition(self, changes, audit, *, ctl=None, preview=False, gate=None, restore=None):
        raise Invalid('target_preview_entry_required')

    def close(self):
        if self.session.busy:
            raise Invalid('owner_session_unavailable')
        self.snapshot.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
