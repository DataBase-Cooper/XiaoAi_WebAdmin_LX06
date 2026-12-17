"""Host-only preparation through the ORIGINAL locked directory visitor.

Native preparation stops before managed mutation. Results are owned review
bytes, never permission, a retained source lease, or an uninstall/save receipt.
The original owner must supply session kinds and all external dependencies.
"""
import ctypes as C

from declaration_snapshot_review_draft import SNAPSHOT_BYTES
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
_Session = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_char_p, C.POINTER(C.c_int), C.c_void_p)
_Consume = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_void_p, C.c_void_p,
                      C.c_void_p, C.c_size_t, C.c_void_p)
_Finish = C.CFUNCTYPE(C.c_int, C.c_void_p)
_Gate = C.CFUNCTYPE(C.c_int, C.c_void_p)


class _Peers(C.Structure):
    _fields_ = [('scripts', C.c_size_t), ('apps', C.c_size_t), ('channels', C.c_size_t)]


class _Target(C.Structure):
    _fields_ = [('header', C.c_size_t), ('apps', C.c_size_t), ('counts', C.c_size_t * 4)]


class _Summary(C.Structure):
    _fields_ = [('peers', _Peers), ('target', _Target), ('projections', C.c_size_t)]


class DirectoryDeclarationReviewOwner:
    def __init__(self, library, snapshots):
        self.lib = C.CDLL(str(library))
        self.snapshots = snapshots
        self.busy = self.failed = False
        self.lib.directory_declaration_prepare.argtypes = [C.c_int, C.c_char_p,
            C.c_void_p, C.c_size_t, _Session, _Consume, _Finish, C.c_void_p,
            _Gate, C.c_void_p, C.POINTER(_Summary)]
        self.lib.directory_declaration_current.argtypes = []

    def prepare(self, operation, script, content, *, session, current,
                local_wakes=(), snapshot_budget=SNAPSHOT_BYTES, **budgets):
        """operation upload/remove; remove content MUST be None.

        session(script, app) returns the original owner's enum 0/1/2, never
        inferred from an app name. current() must return literal True while
        ALL external owner dependencies remain valid. Synchronous/serialized;
        arbitrary external callbacks must not mutate inputs or recurse.
        """
        if self.busy:
            self.failed = True
            raise Invalid('directory_review_unavailable')
        if (operation not in ('upload', 'remove') or not callable(session) or
                not callable(current) or not isinstance(script, str) or not script or
                len(script.encode('utf-8')) > 64 or '\0' in script or
                (operation == 'upload' and (type(content) is not bytes or not content)) or
                (operation == 'remove' and content is not None)):
            raise Invalid('directory_review_input')
        self.busy, self.failed = True, False
        staged = []

        def valid():
            return not self.failed and self.lib.directory_declaration_current() == 0

        def guard(ctx):
            try:
                if self.failed or current() is not True or self.failed:
                    raise Invalid('directory_review_changed')
                return 0
            except BaseException:
                self.failed = True
                return -1

        try:
            with self.snapshots.batch(valid, snapshot_budget=snapshot_budget) as batch:
                def kind(name, app, out, ctx):
                    try:
                        value = session(name.decode('utf-8'), app.decode('utf-8'))
                        if type(value) is not int or value not in (0, 1, 2) or self.failed:
                            raise Invalid('directory_review_session')
                        out[0] = value
                        return 0
                    except BaseException:
                        self.failed = True
                        return -1

                def consume(name, cfg, table, record, length, ctx):
                    try:
                        if length > 8192:
                            raise Invalid('directory_review_record')
                        batch.add(name.decode('utf-8'), cfg, table, C.string_at(record, length))
                        return 0
                    except BaseException:
                        self.failed = True
                        return -1

                def finish(ctx):
                    try:
                        staged.append(batch.finish(local_wakes, **budgets))
                        return 0
                    except BaseException:
                        self.failed = True
                        return -1

                callbacks = _Session(kind), _Consume(consume), _Finish(finish), _Gate(guard)
                summary = _Summary()
                rc = self.lib.directory_declaration_prepare(1 if operation == 'upload' else 2,
                    script.encode('utf-8'), content, len(content) if content else 0,
                    *callbacks[:3], None, callbacks[3], None, C.byref(summary))
                if rc or self.failed or len(staged) != 1:
                    raise Invalid('directory_review_refused')
                result = staged.pop()
            return result
        finally:
            staged.clear()
            self.busy = False
