"""LX06_TEST_FIXTURE_ONLY: bounded HTTP loan -> existing joint form service.

No product route, settings parser, store, session DB or runtime permission.
The native HTTP owner supplies the operation and synchronous current gate.
One instance exclusively borrows one joint session and one editor login.
"""
import ctypes as C
import json

from recognition_joint_service_draft import JointRecognitionFormService
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
HttpService = C.CFUNCTYPE(C.c_int, C.c_int, C.c_void_p, C.c_size_t,
                         C.c_void_p, C.c_size_t, C.c_void_p)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid('recognition_http_json')
        result[key] = value
    return result


def _constant(_):
    raise Invalid('recognition_http_json')


class JointRecognitionHttpService:
    _form_service = JointRecognitionFormService

    def __init__(self, session, audit, current, *, fixture_only=False):
        if fixture_only is not True or not callable(current):
            raise Invalid('recognition_http_fixture')
        self.form = self._form_service(session, audit, fixture_only=True, gate=current)
        self._current = current
        # Keep this callback alive until the borrowed native transport is ended.
        self.callback = HttpService(self.consume)

    def consume(self, operation, body, length, output, capacity, context):
        """Zero only after transferring one complete JSON projection.

        A nonzero return is not proof of no writes: allocation/serialization or
        response delivery can fail after a commit. Never replay or repair here.
        All native pointer loans expire on return, including on exceptions.
        """
        try:
            if (context or not body or not output or length > 8192 or capacity < 1
                    or self._current() is not True):
                return -1
            request = json.loads(C.string_at(body, length).decode('utf-8'),
                                 object_pairs_hook=_pairs, parse_constant=_constant)
            if operation in (0, 3):
                if type(request) is not dict or request:
                    return -1
                result = self.form.load() if operation == 0 else self.form.readback()
            elif operation == 1:
                result = self.form.review(request)
            elif operation == 2:
                result = self.form.write_observed(request)
            elif operation == 4:
                result = self.form.adopt_readback(request)
            else:
                return -1
            raw = json.dumps(result, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
            if len(raw) + 1 > capacity or b'\0' in raw:
                return -1
            C.memmove(output, raw + b'\0', len(raw) + 1)
            return 0
        except BaseException:
            # Do not disclose errors, native/private paths, original records,
            # cookies or credentials. C separately decides disclosure/delivery.
            return -1

    def dispose(self):
        self.form.dispose()
