"""LX06_TEST_FIXTURE_ONLY: form -> existing joint save/readback primitives.

Uses the retained TMP adapters ru_fixture_apply/rb_fixture_read (fixture_rec,
script-wide projection and injected model stubs). No HTTP registration, parser,
store, repair, retry or runtime grant. One serialized service exclusively borrows
one session; dispose the service before closing the session.
"""
import ctypes as C
import json
import os
from copy import deepcopy

from owner_transaction_draft import CAP, Gate, ScopedAudit
from recognition_form_service_draft import RecognitionFormService
from recognition_selection_draft import SelectedRecognitionTransaction
from recognition_transaction_draft import Resolve, Ready
from selection_catalog_draft import Root
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class Receipt(C.Structure):
    _fields_ = [(key, C.c_int) for key in
               ('settings_result', 'required', 'attempted', 'binding_result', 'release_failed')]


class Observation(C.Structure):
    _fields_ = [(key, C.c_int) for key in
               ('binding', 'official_mode', 'official_kws_enabled', 'unbind_required')]


class JointRecognitionTransaction(SelectedRecognitionTransaction):
    def __init__(self, library, persistent, uploads, metadata, name, *, wake, locks, fixture_only=False):
        if fixture_only is not True:
            raise Invalid('recognition_joint_fixture')
        self._pending = C.c_void_p()
        model = C.CDLL(str(library))
        super().__init__(library, persistent, uploads, metadata, name, field='fixture_rec', app=None,
                         resolve=Resolve(('ro_resolve', model)), ready=Ready(('ro_ready', model)))
        try:
            self._wake, self._locks = os.fsencode(wake), os.fsencode(locks)
            self.lib.ru_fixture_apply.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
                C.c_void_p, C.c_char_p, C.c_char_p, C.c_int, C.c_int, ScopedAudit, Gate,
                C.c_char_p, C.c_char_p, C.POINTER(Root), C.POINTER(C.c_void_p),
                C.c_void_p, C.c_void_p, C.POINTER(Receipt)]
            self.lib.rb_fixture_read.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p,
                C.POINTER(Root), C.POINTER(C.c_void_p), ScopedAudit, Gate, C.c_char_p, C.c_char_p,
                C.POINTER(C.c_void_p), C.c_void_p, C.c_void_p, C.POINTER(Observation)]

            def coordinated(scripts, parent, entry, name, revision, field, app, raw, length,
                            ctl, ctl_size, restoring, preview, resolve, ready, model_ctx,
                            audit, audit_ctx, gate, gate_ctx, a, b):
                # The existing RecognitionEdits owns request encoding, restore,
                # callbacks and candidate projection. Only replace its native
                # entry with the already implemented coordinated operation.
                if (field != b'fixture_rec' or app is not None or model_ctx or audit_ctx or gate_ctx
                        or length != len(raw) or ctl_size != (len(ctl) if ctl else 0)
                        or self._pending.value):
                    return -1
                receipt = Receipt(-1, 0, 0, -1, 0)
                return self.lib.ru_fixture_apply(scripts, parent, entry, name, revision, raw, ctl,
                    restoring, preview, audit, gate, self._wake, self._locks,
                    self.roots, self.ancestors, a, b, C.byref(receipt))
            self._native_edit = coordinated
        except BaseException:
            self.close()
            raise Invalid('recognition_joint_unavailable') from None

    def discard_readback(self):
        self._available()
        self.lib.ctl_owner_release(self._pending)
        self._pending = C.c_void_p()

    def stage_readback(self, audit, gate):
        self._available()
        if not callable(audit) or not callable(gate):
            raise Invalid('recognition_joint_callbacks')
        self.discard_readback()
        revision = C.c_void_p()

        @ScopedAudit
        def review(raw, scope, _):
            try:
                self._scope = C.c_void_p(scope)
                return 0 if audit(json.loads(raw)) is True else -1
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

        a, b, observation = C.create_string_buffer(CAP + 1), C.create_string_buffer(CAP + 1), Observation()
        self.busy = True
        try:
            rc = self.lib.rb_fixture_read(self.dir, self.parent, self.entry, self.name,
                self.roots, self.ancestors, review, check, self._wake, self._locks,
                C.byref(revision), a, b, C.byref(observation))
            if rc:
                raise Invalid('recognition_joint_readback_refused')
            result = dict(recognition=json.loads(b.value), observation={
                key: getattr(observation, key) for key, _ in Observation._fields_})
            self._pending, revision = revision, C.c_void_p()
            return result
        finally:
            self.lib.ctl_owner_release(revision)
            self.busy = False

    def adopt_readback(self):
        self._available()
        if not self._pending.value:
            raise Invalid('recognition_joint_no_readback')
        self.lib.ctl_owner_release(self.revision)
        self.revision, self._pending = self._pending, C.c_void_p()

    def close(self):
        if getattr(self, 'busy', False):
            raise Invalid('owner_session_unavailable')
        self.lib.ctl_owner_release(self._pending)
        self._pending = C.c_void_p()
        super().close()


class JointRecognitionFormService(RecognitionFormService):
    """Opaque UI generation -> one retained native revision; no disk SHA CAS.

    A read invalidates the old form token immediately. A successful read stages
    ONE private revision; only explicit adopt installs it. Failure/replacement/
    dispose releases the staged revision. No automatic write, even with a
    residual TARGET binding. A later write still revalidates under both locks.
    """
    def __init__(self, session, audit, *, fixture_only=False, gate=None):
        if not isinstance(session, JointRecognitionTransaction):
            raise Invalid('recognition_joint_session_required')
        super().__init__(session, audit, fixture_only=fixture_only, gate=gate)
        self._initialized = False
        self._candidate = None

    def load(self):
        self._available()
        if self._initialized:
            raise Invalid('recognition_joint_explicit_readback_required')
        response = self.readback()
        self.adopt_readback(dict(revision=response['view']['revision']))
        self._initialized = True
        return response['view']

    def readback(self):
        self._available()
        self._busy = True
        self._revision = self._candidate = None
        try:
            result = self._session.stage_readback(self._audit, self._current)
            if not self._current():
                raise Invalid('recognition_joint_cancelled')
            projected = self._publish(result['recognition'])
            self._candidate = projected['revision']
            return deepcopy(dict(fixture_only=True, runtime_authorized=False,
                                 view=projected, observation=result['observation']))
        except BaseException:
            self._session.discard_readback()
            self._candidate = None
            raise
        finally:
            self._revision = None
            self._busy = False

    def adopt_readback(self, request):
        self._available()
        if (type(request) is not dict or set(request) != {'revision'} or not self._candidate
                or request['revision'] != self._candidate):
            raise Invalid('recognition_joint_adopt_request')
        self._busy = True
        try:
            if not self._current():
                raise Invalid('recognition_joint_cancelled')
            self._session.adopt_readback()
            self._revision, self._candidate = self._candidate, None
            self._initialized = True
            return dict(fixture_only=True, runtime_authorized=False, revision=self._revision)
        finally:
            self._busy = False

    def dispose(self):
        super().dispose()
        self._candidate = None
        # dispose may run inside a borrowed native callback. The native gate
        # then refuses publication; its synchronous caller releases afterward.
        if not self._session.busy:
            self._session.discard_readback()
