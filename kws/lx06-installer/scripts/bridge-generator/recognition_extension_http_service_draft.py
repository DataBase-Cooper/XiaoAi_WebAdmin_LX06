"""LX06_TEST_FIXTURE_ONLY: original extension envelope -> existing form write.

The fixture's declared textarea carries the SAME form request, with its opaque
editor handle. No new settings parser, merge, helper process or auto retry.
"""
import ctypes as C
import json

from recognition_joint_http_service_draft import JointRecognitionHttpService, _pairs, _constant

LX06_TEST_FIXTURE_ONLY = True


class ExtensionRecognitionHttpService(JointRecognitionHttpService):
    def consume(self, operation, body, length, output, capacity, context):
        if operation != 2:
            return super().consume(operation, body, length, output, capacity, context)
        try:
            if (context or not body or not output or length > 8192 or capacity < 1
                    or self._current() is not True):
                return -1
            envelope = json.loads(C.string_at(body, length).decode('utf-8'),
                object_pairs_hook=_pairs, parse_constant=_constant)
            if (type(envelope) is not dict or set(envelope) != {'name', 'action', 'values'}
                    or envelope['name'] != self.form._session.name.decode('utf-8')
                    or envelope['action'] != 'fixture_save'
                    or type(envelope['values']) is not dict or set(envelope['values']) != {'edit'}
                    or type(envelope['values']['edit']) is not str):
                return -1
            # The original ext_request has checked textarea size/type/action
            # membership. Decode transport JSON; semantic validation remains
            # exclusively in the retained form/native owner.
            request = json.loads(envelope['values']['edit'], object_pairs_hook=_pairs,
                                 parse_constant=_constant)
            result = self.form.write_observed(request)
            raw = json.dumps(result, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
            if len(raw) > capacity or b'\0' in raw:
                return -1
            C.memmove(output, raw+b'\0', len(raw)+1)
            return 0
        except BaseException:
            return -1
