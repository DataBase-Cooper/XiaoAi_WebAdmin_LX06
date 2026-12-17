"""LX06_TEST_FIXTURE_ONLY: form callbacks over one borrowed retained session.

The native recognition owner remains the only policy editor, revision compare,
selector, validator and store. This is not an HTTP handler or runtime grant.
One service exclusively borrows one session; its owner closes it after dispose.
"""
from copy import deepcopy
import secrets

from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class RecognitionFormService:
    def __init__(self, session, audit, *, fixture_only=False, gate=None):
        if fixture_only is not True or not callable(audit) or (gate is not None and not callable(gate)):
            raise Invalid('recognition_form_fixture')
        self._session, self._audit, self._gate = session, audit, gate
        self._revision = None
        self._closed = self._busy = False

    def _available(self):
        if self._closed or self._busy:
            raise Invalid('recognition_form_unavailable')

    def _current(self):
        return not self._closed and (self._gate is None or self._gate() is True) and not self._closed

    def _publish(self, recognition):
        # Display projection only. No raw record, CTL, connections or credentials.
        settings = recognition['settings']
        public = {key: settings[key] for key in ('fixed_enabled', 'regex_enabled', 'model_enabled')}
        for scope in ('official', 'local'):
            public[scope] = {key: settings[scope][key] for key in ('mode', 'connection_id', 'prompt_override')}
        effective = {key: recognition['effective'][key] for key in ('local', 'official', 'dispatch')}
        # Opaque form-generation handle, NOT a disk revision or permission.
        # Full source/record comparison still happens inside the original lock.
        token = secrets.token_hex(32)
        result = deepcopy(dict(fixture_only=True, runtime_authorized=False,
                               revision=token, settings=public, effective=effective))
        self._revision = token
        return result

    def load(self):
        self._available()
        self._busy = True
        self._revision = None
        try:
            loaded = self._session.load(gate=self._current)
            if self._closed:
                raise Invalid('recognition_form_unavailable')
            return self._publish(loaded)
        finally:
            self._busy = False

    def _apply(self, request, preview):
        self._available()
        if (type(request) is not dict or set(request) not in
                ({'revision', 'changes'}, {'revision', 'changes', 'restore'}) or
                not self._revision or request['revision'] != self._revision or
                type(request['changes']) is not dict or '$restore' in request['changes'] or
                ('restore' in request and type(request['restore']) is not list)):
            raise Invalid('recognition_form_request')
        body = deepcopy(request)
        self._busy = True
        # Once a write is attempted, a refusal/exception requires explicit load.
        # A successful native commit publishes its exact output without re-read.
        if not preview:
            self._revision = None
        try:
            result = self._session.edit_recognition(body['changes'], self._audit,
                restore=body.get('restore'), preview=preview, gate=self._current)
            if self._closed:
                raise Invalid('recognition_form_unavailable')
            if preview:
                return dict(fixture_only=True, runtime_authorized=False,
                    revision=body['revision'], saveable=result['rc'] == 0,
                    **(dict(effective=deepcopy(result['recognition']['effective'])) if result['rc'] == 0 else {}))
            receipt = dict(fixture_only=True, rc=result['rc'])
            if result['rc'] == 0:
                receipt['view'] = self._publish(result['recognition'])
            return receipt
        finally:
            self._busy = False

    def review(self, request):
        return self._apply(request, True)

    def write_observed(self, request):
        return self._apply(request, False)

    def dispose(self):
        # May be called by the borrowed audit/gate to cancel before commit.
        # Closing the underlying native session remains the caller's job.
        self._closed = True
        self._revision = None
