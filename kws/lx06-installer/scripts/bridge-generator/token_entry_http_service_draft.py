"""HOST ONLY original extension action -> original complete joint form.

Native original route/auth/ext_request precede this bounded transport decoder.
No settings merge, TLS, save retry, listener or production registration here.
"""
import ctypes as C
import json
import fcntl
import os
import stat

from recognition_joint_http_service_draft import _pairs, _constant
from target_settings_joint_draft import JointTargetSettingsHttpService
from form_codec_draft import encode_row


class TokenEntryHttpService(JointTargetSettingsHttpService):
    def __init__(self, *args, error_stream=None, flow_consumer=None, **kwargs):
        # Borrow the already running adapter's bounded NDJSON pipe. The existing
        # model-voice stream parser/TTS owns consumption, limits and playback.
        # Never create a player, process, socket, retry queue or broadcaster.
        self._error_stream = None
        self._flow_consumer = flow_consumer
        if error_stream is not None:
            flags = fcntl.fcntl(error_stream, fcntl.F_GETFL)
            if (not stat.S_ISFIFO(os.fstat(error_stream).st_mode)
                    or not flags & os.O_NONBLOCK or flags & os.O_ACCMODE != os.O_WRONLY):
                raise ValueError('existing nonblocking error stream required')
            self._error_stream = fcntl.fcntl(error_stream, fcntl.F_DUPFD_CLOEXEC, 3)
        try:
            super().__init__(*args, **kwargs)
        except BaseException:
            if self._error_stream is not None:
                os.close(self._error_stream)
                self._error_stream = None
            raise

    def dispose(self):
        super().dispose()
        if self._error_stream is not None:
            os.close(self._error_stream)
            self._error_stream = None

    def consume(self, operation, body, length, output, capacity, context):
        try:
            if operation != 2 or context or not body or length > 8192 or self._current() is not True:
                return -1
            envelope = json.loads(C.string_at(body, length).decode('utf-8'),
                                  object_pairs_hook=_pairs, parse_constant=_constant)
            if (type(envelope) is not dict or set(envelope) != {'name', 'action', 'values'}
                    or envelope['name'] != self.form._session.name.decode()
                    or type(envelope['values']) is not dict or set(envelope['values']) != {'edit'}
                    or type(envelope['values']['edit']) is not str):
                return -1
            if envelope['action'].startswith('flow_'):
                # Original route/action declaration and same-call gate already
                # ran. No browser origin, run, epoch or release proof is used.
                # The original native saved-source/session owner is mandatory.
                if self._flow_consumer is None:
                    return -1
                request = json.loads(envelope['values']['edit'], object_pairs_hook=_pairs,
                                     parse_constant=_constant)
                if type(request) is not dict:
                    return -1
                action = envelope['action']
                if action == 'flow_describe' and not request:
                    result = self._flow_consumer(action, '', None)
                elif (set(request) == {'flow', 'inputs'} and action in ('flow_run', 'flow_new')
                      and type(request['flow']) is str):
                    # Transport only: A's ORIGINAL native parser validates the
                    # declarations/values and owns the immutable RAM snapshot.
                    # Preserve encoded scalar types; never save inputs here.
                    result = self._flow_consumer(action, request['flow'],
                        json.dumps(request['inputs'], ensure_ascii=False, separators=(',', ':')).encode())
                elif set(request) == {'flow'} and type(request['flow']) is str:
                    result = self._flow_consumer(action, request['flow'])
                else:
                    return -1
                public = json.dumps(result, ensure_ascii=False).encode()
                if len(public) >= capacity or self._current() is not True:
                    return -1
                C.memmove(output, public+b'\0', len(public)+1)
                return 0
            if envelope['action'] == 'entry_encode':
                # Reuse the complete form's original codec. This action only
                # encodes a row; final native review still owns acceptance.
                self.form._available()
                row = json.loads(envelope['values']['edit'],object_pairs_hook=_pairs,parse_constant=_constant)
                public = json.dumps(dict(ok=True,fixture_only=True,runtime_authorized=False,
                                         row=encode_row(row)),ensure_ascii=False).encode()
                if len(public) >= capacity:
                    return -1
                C.memmove(output,public+b'\0',len(public)+1)
                return 0
            op = {'entry_load': 0, 'entry_review': 1, 'save': 2,
                  'entry_readback': 3, 'entry_adopt': 4}.get(envelope['action'])
            if op is None:
                return -1
            raw = envelope['values']['edit'].encode('utf-8')
            held = C.create_string_buffer(raw)
            # Original modal consumes the extension API's explicit ok flag.
            # Keep the complete form result otherwise unchanged.
            temporary = C.create_string_buffer(capacity + 1)
            rc = super().consume(op, held, len(raw), temporary, capacity, None)
            if rc:
                return rc
            result = json.loads(temporary.value)
            if (op == 2 and result.get('rc') == 0 and result.get('sync') == 'token_invalid'
                    and self._current() is True and self._error_stream is not None):
                # This write attempt/identity has already been consumed. An
                # unavailable stream must never cause another save or dial.
                event = b'{"error":"' + '桥接失败，请检查'.encode() + b'"}\n'
                try:
                    os.write(self._error_stream, event)  # <= PIPE_BUF; no partial/retry
                except OSError:
                    pass
            public = b'{"ok":true,' + temporary.value[1:]
            if len(public) >= capacity:
                return -1
            C.memmove(output, public+b'\0', len(public)+1)
            return 0
        except BaseException:
            return -1
