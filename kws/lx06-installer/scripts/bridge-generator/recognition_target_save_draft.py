"""HOST ONLY: one native save/restore attempt, then explicit complete reread.

Reuses original dirty patch, scoped audit, gate and commit result. No retry,
fallback, binding update, runtime permission or product endpoint.
"""
import ctypes as C
import json

from recognition_target_preview_draft import RecognitionTargetPreview
from recognition_transaction_draft import RecognitionEdits
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class RecognitionTargetSave(RecognitionTargetPreview):
    def __init__(self, session, *, gate, **kwargs):
        session._available()
        native = getattr(session.lib, 'recognition_target_save', None)
        if native is None:
            raise Invalid('target_save_entry_unavailable')
        super().__init__(session, gate=gate, **kwargs)
        self.spent = False
        self._reviewing = False
        native.argtypes = session.lib.recognition_target_preview.argtypes

        def edit(*args):
            if self._reviewing:
                return session.lib.recognition_target_preview(
                    *args, session.roots, session.ancestors, self.budget, C.byref(self._result))
            self.spent = True  # before crossing native, including a lost response
            return native(*args, session.roots, session.ancestors, self.budget, C.byref(self._result))
        self._native_edit = edit

    def _available(self):
        super()._available()
        if self.spent:
            raise Invalid('target_save_reread_required')

    def preview(self, *args, **kwargs):
        raise Invalid('target_save_entry_required')

    def review(self, changes, audit, *, ctl=None, gate, restore=None):
        """Preview the SAME retained snapshot without spending its write attempt."""
        self._available()
        self._reviewing = True
        try:
            return RecognitionTargetPreview.preview(self, changes, audit, ctl=ctl,
                                                     gate=gate, restore=restore)
        finally:
            self._reviewing = False

    def save(self, changes, audit, *, ctl=None, gate, restore=None, form_owner=None):
        self._available()
        if not callable(gate):
            raise Invalid('target_save_gate_required')
        try:
            result = RecognitionEdits.edit_recognition(self, changes, audit, ctl=ctl,
                                                       preview=False, gate=gate, restore=restore)
            if result['rc'] == 0:
                size = C.c_size_t()
                data = self.lib.recognition_target_preview_data(self._result, C.byref(size))
                if not data or size.value > self.budget:
                    raise Invalid('target_save_output_requires_readback')
                result['ctl'] = json.loads(C.string_at(data, size.value))
                if form_owner is not None:
                    result['sync'] = self.session.sync_saved_target(self.snapshot, form_owner, gate)
            result['outcome'] = {0: 'confirmed', 1: 'uncertain'}.get(result['rc'], 'refused')
            result['needs_readback'] = True
            return result
        finally:
            self.lib.recognition_target_view_close(self._result)
            self._result = C.c_void_p()
            if self.spent:
                self.snapshot.close()
