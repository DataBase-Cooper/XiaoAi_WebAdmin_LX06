"""Host-only collector for the ORIGINAL upload bundle consume/finish hooks.

No new writer, parser, lease provider or save decision. The original upload
owner must wire EVERY consume, call finish once and apply its save policy,
while retaining all original header/plan/recognition and dependency gates.
"""
import ctypes as C

from declaration_snapshot_review_draft import SNAPSHOT_BYTES
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
_Copy = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_void_p, C.c_void_p,
                   C.c_void_p, C.c_size_t, C.c_void_p)


class UploadDeclarationCollector:
    """One serialized original transaction; owned Inspection is no receipt.

    Use with. current() must return literal True for all external dependencies;
    it must not recurse into native current. Never use during lease.current or
    release. The original owner supplies real callbacks and lifetime/coverage.
    """
    def __init__(self, library, snapshots, current, *, snapshot_budget=SNAPSHOT_BYTES):
        if not callable(current):
            raise Invalid('upload_collector_input')
        self.lib = C.CDLL(str(library))
        self.lib.upload_declaration_current.argtypes = []
        self.lib.upload_declaration_collect.argtypes = [C.c_char_p, C.c_void_p,
            C.c_void_p, _Copy, C.c_void_p]
        self.external = current
        self.busy = self.failed = self.finished = self.closed = False
        self.batch = snapshots.batch(self._current, snapshot_budget=snapshot_budget)

    def _available(self):
        if self.busy:
            self.failed = True
        if self.busy or self.closed or self.failed or self.finished:
            raise Invalid('upload_collector_unavailable')

    def _current(self):
        try:
            if self.failed or self.external() is not True or self.failed:
                return False
            return self.lib.upload_declaration_current() == 0
        except BaseException:
            return False

    def __enter__(self):
        self._available()
        return self

    def consume(self, name, cfg, table):
        """Use only inside the original bundle.consume loan callback."""
        self._available()
        self.busy = True
        try:
            if (type(name) is not bytes or not name or len(name) > 64 or b'\0' in name
                    or not self._current()):
                raise Invalid('upload_collector_input')
            copied = []

            def copy(script, effective, declaration, record, length, ctx):
                try:
                    if length > 8192 or script != name:
                        raise Invalid('upload_collector_record')
                    self.batch.add(script.decode('utf-8'), effective, declaration,
                                   C.string_at(record, length))
                    copied.append(True)
                    return 0
                except BaseException:
                    self.failed = True
                    return -1

            callback = _Copy(copy)
            if (self.lib.upload_declaration_collect(name, cfg, table, callback, None)
                    or self.failed or copied != [True] or not self._current()):
                raise Invalid('upload_collector_refused')
        except BaseException:
            self.failed = True
            raise
        finally:
            self.busy = False

    def finish(self, local_wakes=(), **budgets):
        """Use only in original aggregate finish; caller retains save policy."""
        self._available()
        self.busy = True
        try:
            result = self.batch.finish(local_wakes, **budgets)
            if not self._current():
                raise Invalid('upload_collector_changed')
            self.finished = True
            return result
        except BaseException:
            self.failed = True
            raise
        finally:
            self.busy = False

    def close(self):
        if self.busy:
            self.failed = True
            raise Invalid('upload_collector_unavailable')
        if not self.closed:
            self.batch.close()
            self.closed = True
            self.external = None

    def __exit__(self, *args):
        self.close()
