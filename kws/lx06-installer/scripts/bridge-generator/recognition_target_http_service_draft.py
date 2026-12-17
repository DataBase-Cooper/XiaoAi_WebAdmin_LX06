"""HOST FIXTURE ONLY: original HTTP loan over the complete target form.

The inherited transport decodes JSON, never settings. Native request/session
gates, original locked save, response withholding and explicit read/adopt remain
the owners. No product route, binding observation or runtime authority is added.
"""
from recognition_joint_http_service_draft import JointRecognitionHttpService
from recognition_target_form_draft import TargetRecognitionFormService

LX06_TEST_FIXTURE_ONLY = True


class TargetRecognitionHttpService(JointRecognitionHttpService):
    _form_service = TargetRecognitionFormService
