"""HOST FIXTURE ONLY: both editors over one retained target and locked write.

The original target owner accepts the combined patch. The original CTL codec
only projects its complete public view; the bounded observer lends diagnostics.
No second parser, binding transaction, caps validator or product route.
"""
from form_codec_draft import prepare
from recognition_target_form_draft import TargetRecognitionFormService
from recognition_target_http_service_draft import TargetRecognitionHttpService
from recognition_target_ctl_form_draft import TargetCtlFormService
from recognition_target_ctl_review_draft import TargetCtlReviewAudit

LX06_TEST_FIXTURE_ONLY = True


class TargetSettingsFormService(TargetRecognitionFormService):
    def __init__(self, session, audit, *, fixture_only=False, gate=None):
        super().__init__(session, audit, fixture_only=fixture_only, gate=gate)
        self._review_audit = audit if isinstance(audit, TargetCtlReviewAudit) else None

    def _view(self, recognition, ctl):
        view = super()._view(recognition, ctl)
        view['ctl'] = prepare(ctl)
        return view

    # Exactly the same allowlisted observation as the standalone CTL adapter.
    _review_result = TargetCtlFormService._review_result

    def review(self, request):
        if self._review_audit:
            self._review_audit.begin()
        try:
            result = super().review(request)
            result.update(self._review_result(result['saveable']))
            # The original preview's public CTL bytes use the same codec as load.
            if 'ctl' in result:
                result['ctl'] = prepare(result['ctl'])
            return result
        finally:
            if self._review_audit:
                self._review_audit.end()

    def write_observed(self, request):
        if self._review_audit:
            self._review_audit.begin()
        try:
            result = super().write_observed(request)
            result['review'] = self._review_result(result['rc'] == 0)
            return result
        finally:
            if self._review_audit:
                self._review_audit.end()


class TargetSettingsHttpService(TargetRecognitionHttpService):
    _form_service = TargetSettingsFormService
