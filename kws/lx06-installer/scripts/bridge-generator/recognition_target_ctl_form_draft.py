"""HOST FIXTURE ONLY: original CTL form over the retained complete target.

The original codec projects rows; the original target owner loads, audits and
writes. Recognition settings remain in that same snapshot and transaction.
No settings parser, caps validator, second store or runtime grant is added.
"""
from copy import deepcopy

from form_codec_draft import prepare
from recognition_target_form_draft import TargetRecognitionFormService
from recognition_target_http_service_draft import TargetRecognitionHttpService
from recognition_target_ctl_review_draft import TargetCtlReviewAudit
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class TargetCtlFormService:
    def __init__(self, session, audit, *, fixture_only=False, gate=None):
        self.target = TargetRecognitionFormService(session, audit,
            fixture_only=fixture_only, gate=gate)
        self._revision = None
        self._review_audit = audit if isinstance(audit, TargetCtlReviewAudit) else None

    @staticmethod
    def _project(view):
        # No caps are invented. An offline display grants no execution rights.
        return prepare(view['ctl'])

    def load(self):
        view = self.target.load()
        try:
            projected = self._project(view)
        except BaseException:
            self.target.dispose()
            raise
        self._revision = view['revision']
        return projected

    def _request(self, request):
        if (type(request) is not dict or set(request) != {'action', 'body'}
                or request['action'] not in ('ctl-save', 'ctl-restore')
                or type(request['body']) is not dict or not self._revision):
            raise Invalid('target_ctl_form_request')
        return dict(revision=self._revision, changes={}, ctl=deepcopy(request))

    def review(self, request):
        body = self._request(request)
        if self._review_audit:
            self._review_audit.begin()
        try:
            result = self.target.review(body)
            # Native rc owns saveability, including failures AFTER the audit.
            return self._review_result(result['saveable'])
        finally:
            if self._review_audit:
                self._review_audit.end()

    def _review_result(self, saveable):
        observation = self._review_audit.projection() if self._review_audit else dict(
            review_status='unavailable', complete=False, issues=[])
        # Preview must never replace the current user's editing rows. A report
        # is an observation, not authority to bypass the next locked audit.
        return dict(saveable=saveable, fixture_only=True, runtime_authorized=False,
                    caps_status='unverified', **observation)

    def write_observed(self, request):
        body = self._request(request)
        if self._review_audit:
            self._review_audit.begin()
        try:
            self._revision = None  # crossing the write boundary always retires it
            result = self.target.write_observed(body)
            receipt = {k: deepcopy(result[k]) for k in
                       ('fixture_only', 'runtime_authorized', 'rc', 'outcome', 'needs_readback')}
            receipt['review'] = self._review_result(result['rc'] == 0)
            if result['rc'] == 0:
                # Projection failure after commit is an unknown result, never retry.
                receipt['view'] = self._project(result['view'])
            return receipt
        finally:
            if self._review_audit:
                self._review_audit.end()

    def readback(self):
        self._revision = None
        result = self.target.readback()
        try:
            projected = self._project(result['view'])
        except BaseException:
            self.target.dispose()
            raise
        return dict(fixture_only=True, runtime_authorized=False,
                    revision=result['view']['revision'], view=projected)

    def adopt_readback(self, request):
        result = self.target.adopt_readback(request)
        self._revision = result['revision']
        return result

    def dispose(self):
        self._revision = None
        self.target.dispose()


class TargetCtlHttpService(TargetRecognitionHttpService):
    _form_service = TargetCtlFormService
