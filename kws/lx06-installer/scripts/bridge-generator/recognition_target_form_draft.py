"""HOST FIXTURE ONLY: original recognition form over one complete target owner.

Readback is staged and explicitly adopted. Preview and save use that very
snapshot; no second load, policy parser, binding observation, runtime grant or
automatic retry. The caller exclusively lends a serialized native session.
"""
import ctypes as C
import json
from copy import deepcopy

from owner_transaction_draft import CAP
from recognition_form_service_draft import RecognitionFormService
from recognition_target_save_draft import RecognitionTargetSave
from recognition_transaction_draft import Resolve, Ready
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class TargetRecognitionFormService(RecognitionFormService):
    _editor_class = RecognitionTargetSave

    def __init__(self, session, audit, *, fixture_only=False, gate=None):
        if not callable(gate):
            raise Invalid('target_form_gate_required')
        super().__init__(session, audit, fixture_only=fixture_only, gate=gate)
        self._editor = self._staged = None
        self._candidate = None
        self._initialized = False

    def _available(self):
        super()._available()
        # Construction alone does not borrow the session (an unmounted HTTP
        # service may coexist with a direct consumer). First actual operation
        # acquires it; a live editor cannot be replaced by another form.
        owner = self._session._target_form
        if owner is not None and owner is not self and not owner._closed:
            raise Invalid('target_form_session_owned')
        self._session._target_form = self

    def _release(self):
        for name in ('_editor', '_staged'):
            editor = getattr(self, name)
            if editor is not None:
                editor.close()
                setattr(self, name, None)

    def _project_target(self, editor):
        # Existing recognition projection from the exact retained revision that
        # owns the complete public bytes. Never load the session's legacy view.
        project = self._session.lib.recognition_target_view_recognition
        project.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, Resolve, Ready,
                            C.c_void_p, C.c_void_p]
        out = C.create_string_buffer(CAP + 1)
        self._session.busy = True
        try:
            if project(editor.snapshot.handle, self._session._field, self._session._app,
                       self._session._resolve, self._session._ready, None, out):
                raise Invalid('target_form_projection_refused')
        finally:
            self._session.busy = False
        return self._view(json.loads(out.value), editor.snapshot.public)

    def _view(self, recognition, ctl):
        result = self._publish(recognition)  # original editable allowlist + opaque UI token
        result['ctl'] = deepcopy(ctl)
        return result

    def load(self):
        self._available()
        if self._initialized:
            raise Invalid('target_form_explicit_readback_required')
        result = self.readback()
        self.adopt_readback(dict(revision=result['view']['revision']))
        return result['view']

    def readback(self):
        self._available()
        self._busy = True
        self._revision = self._candidate = None
        try:
            self._release()
            self._staged = self._editor_class(self._session, gate=self._current)
            view = self._project_target(self._staged)
            if not self._current():
                raise Invalid('target_form_cancelled')
            self._candidate = view['revision']
            return deepcopy(dict(fixture_only=True, runtime_authorized=False, view=view))
        except BaseException:
            self._release()
            self._candidate = None
            raise
        finally:
            self._revision = None
            self._busy = False

    def adopt_readback(self, request):
        self._available()
        if (type(request) is not dict or set(request) != {'revision'} or not self._candidate
                or request['revision'] != self._candidate):
            raise Invalid('target_form_adopt_request')
        self._busy = True
        try:
            if not self._current():
                raise Invalid('target_form_cancelled')
            self._editor, self._staged = self._staged, None
            self._revision, self._candidate = self._candidate, None
            self._initialized = True
            return dict(fixture_only=True, runtime_authorized=False, revision=self._revision)
        finally:
            self._busy = False

    def _apply(self, request, preview):
        self._available()
        if (type(request) is not dict or not {'revision', 'changes'} <= set(request)
                or set(request) - {'revision', 'changes', 'restore', 'ctl'}
                or not self._revision or request['revision'] != self._revision
                or type(request['changes']) is not dict or '$restore' in request['changes']
                or ('restore' in request and type(request['restore']) is not list)):
            raise Invalid('target_form_request')
        body = deepcopy(request)
        self._busy = True
        if not preview:
            self._revision = None
        try:
            method = self._editor.review if preview else self._editor.save
            result = method(body['changes'], self._audit, ctl=body.get('ctl'),
                            restore=body.get('restore'), gate=self._current,
                            **({} if preview else dict(form_owner=self)))
            if not self._current():
                raise Invalid('target_form_cancelled')
            if preview:
                return dict(fixture_only=True, runtime_authorized=False, revision=body['revision'],
                    saveable=result['rc'] == 0, **(dict(ctl=deepcopy(result['ctl']),
                    effective=deepcopy(result['recognition']['effective'])) if result['rc'] == 0 else {}))
            receipt = dict(fixture_only=True, runtime_authorized=False, rc=result['rc'],
                           outcome=result['outcome'], needs_readback=True)
            if result['rc'] == 0:
                receipt['view'] = self._view(result['recognition'], result['ctl'])
                receipt['sync'] = result['sync']
            return receipt
        finally:
            if not preview or self._closed:
                self._revision = self._candidate = None
                self._release()
            self._busy = False

    def dispose(self):
        super().dispose()
        if self._session._target_form is self:
            self._session._target_form = None
            self._session._caps_active = None
        self._candidate = None
        # A callback can cancel its own borrowed native operation. Release only
        # after native returns, never while it is reading its snapshot.
        if not self._session.busy:
            self._release()
