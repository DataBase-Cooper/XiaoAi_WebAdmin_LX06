"""Host-only complete audit within ORIGINAL recognition save/restore.

The original owner must invoke this inside its locked scoped audit, apply
save policy and retain its original gates/writer. Inspection is owned public
observation bytes, never a source lease, persistence or runtime permission.
"""
import ctypes as C

from declaration_snapshot_review_draft import SNAPSHOT_BYTES
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
_Session = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_char_p, C.POINTER(C.c_int), C.c_void_p)
_Consume = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_void_p, C.c_void_p,
                      C.c_void_p, C.c_size_t, C.c_void_p)
_Finish = C.CFUNCTYPE(C.c_int, C.c_void_p)


class _Summary(C.Structure):
    _fields_ = [(n, C.c_size_t) for n in ('scripts', 'apps', 'channel_only', 'projections')]


class RecognitionDeclarationReview:
    """Serialized request owner; fresh batch on EVERY preview/save attempt.

    current() must return literal True for external dependencies. session()
    supplies an explicit int 0/1/2; App names do not imply session permission.
    Native scope must be the original recognition transaction's current loan.
    """
    def __init__(self, library, snapshots, current, session, *, snapshot_budget=SNAPSHOT_BYTES):
        if not callable(current) or not callable(session):
            raise Invalid('recognition_review_input')
        self.lib = C.CDLL(str(library))
        self.lib.recognition_declaration_current.argtypes = []
        self.lib.recognition_declaration_review.argtypes = [C.c_void_p, C.c_char_p,
            _Session, _Consume, _Finish, C.c_void_p, C.POINTER(_Summary)]
        self.snapshots, self.external, self.session = snapshots, current, session
        self.budget = snapshot_budget
        self.busy = self.failed = self.closed = False

    def _available(self):
        if self.busy:
            self.failed = True
        if self.busy or self.failed or self.closed:
            raise Invalid('recognition_review_unavailable')

    def _current(self):
        try:
            return (not self.failed and self.external() is True and not self.failed
                    and self.lib.recognition_declaration_current() == 0)
        except BaseException:
            return False

    def review(self, scope, name, local_wakes=(), **budgets):
        self._available()
        self.busy = True
        try:
            if type(name) is not bytes or not name or len(name) > 64 or b'\0' in name:
                raise Invalid('recognition_review_input')
            results = []
            with self.snapshots.batch(self._current, snapshot_budget=self.budget) as batch:
                def session(script, app, kind, ctx):
                    try:
                        value = self.session(script.decode('utf-8'), app.decode('utf-8'))
                        if type(value) is not int or value not in (0, 1, 2) or not self._current():
                            raise Invalid('recognition_review_session')
                        kind[0] = value
                        return 0
                    except BaseException:
                        self.failed = True
                        return -1

                def consume(script, cfg, table, record, length, ctx):
                    try:
                        if length > 8192:
                            raise Invalid('recognition_review_record')
                        batch.add(script.decode('utf-8'), cfg, table, C.string_at(record, length))
                        return 0
                    except BaseException:
                        self.failed = True
                        return -1

                def finish(ctx):
                    try:
                        results.append(batch.finish(local_wakes, **budgets))
                        return 0
                    except BaseException:
                        self.failed = True
                        return -1

                callbacks = _Session(session), _Consume(consume), _Finish(finish)
                summary = _Summary()
                rc = self.lib.recognition_declaration_review(scope, name, *callbacks, None, C.byref(summary))
                if rc or self.failed or len(results) != 1:
                    raise Invalid('recognition_review_refused')
                return results[0]
        except BaseException:
            self.failed = True
            raise
        finally:
            self.busy = False

    def close(self):
        if self.busy:
            self.failed = True
            raise Invalid('recognition_review_unavailable')
        self.closed = True
        self.external = self.session = None

    def __enter__(self):
        self._available()
        return self

    def __exit__(self, *args):
        self.close()
