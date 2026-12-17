"""HOST FIXTURE ONLY: owned complete target read, never an editor/run grant.

The original session supplies anchored native handles and the synchronous
owner gate. No path reopen, policy merge, serializer, store or automatic retry.
Legacy session load/edit APIs retain their original 8192B public-output limit.
"""
import ctypes as C
import json

from owner_transaction_draft import Gate
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
MAX_BYTES = 512 * 1024


class RecognitionTargetView:
    def __init__(self, session, *, budget=MAX_BYTES, gate):
        session._available()
        if type(budget) is not int or not 0 <= budget <= MAX_BYTES or not callable(gate):
            raise Invalid('target_view_request')
        root = getattr(session, '_script_root', None)
        if not root:
            raise Invalid('target_view_root_required')
        self.lib, self.handle = session.lib, C.c_void_p()
        load = self.lib.recognition_target_view_load
        load.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_char_p, C.c_void_p,
                         Gate, C.c_void_p, C.c_size_t, C.POINTER(C.c_void_p)]
        self.lib.recognition_target_view_close.argtypes = [C.c_void_p]
        self.lib.recognition_target_view_close.restype = None
        self.lib.recognition_target_view_data.argtypes = [C.c_void_p, C.POINTER(C.c_size_t)]
        self.lib.recognition_target_view_data.restype = C.c_void_p

        @Gate
        def check(_):
            try:
                return 0 if gate() is True else -1
            except BaseException:
                return -1

        session.busy = True
        try:
            rc = load(session.dir, session.parent, session.entry, session.name, root,
                      check, None, budget, C.byref(self.handle))
        finally:
            session.busy = False
        if rc:
            self.close()
            raise Invalid({-2: 'target_view_source_changed', -4: 'target_view_gate_refused'}
                          .get(rc, 'target_view_load_refused'))

    @property
    def data(self):
        if not self.handle:
            raise Invalid('target_view_closed')
        size = C.c_size_t()
        pointer = self.lib.recognition_target_view_data(self.handle, C.byref(size))
        if not pointer or size.value > MAX_BYTES:
            raise Invalid('target_view_unavailable')
        return C.string_at(pointer, size.value)

    @property
    def public(self):
        return json.loads(self.data)

    def close(self):
        self.lib.recognition_target_view_close(self.handle)
        self.handle = C.c_void_p()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
