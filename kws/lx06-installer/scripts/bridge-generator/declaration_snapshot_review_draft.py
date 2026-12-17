"""Host-only bounded copies of original upload/uninstall visitor loans.

The original writer supplies the complete selected catalog (replacement target
for upload, remaining peers for uninstall) under its original lock and lease.
This adapter neither enumerates files nor grants mutation/runtime authority.
"""
import ctypes as C

from expression_pronunciation_review_draft import ExpressionPronunciationReviewOwner
from generated_review_draft import _Json
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True
SNAPSHOT_BYTES = 8 * 1024 * 1024  # host native-copy ceiling, not a product budget


class _Source(C.Structure):
    _fields_ = [('cfg', C.c_void_p), ('table', C.c_void_p)]


class DeclarationSnapshotReviewOwner(ExpressionPronunciationReviewOwner):
    def __init__(self, library):
        super().__init__(library)
        self.lib.gdr_size.argtypes = []
        self.lib.gdr_size.restype = C.c_size_t
        self.lib.gdr_copy.argtypes = [C.c_void_p, C.c_void_p, C.c_char_p, C.c_size_t,
                                      C.POINTER(C.c_void_p)]
        self.lib.gdr_close.argtypes = [C.c_void_p]
        self.lib.gdr_source.argtypes = [C.c_void_p, C.POINTER(_Source)]
        self.lib.gdr_render.argtypes = [C.c_void_p, C.c_size_t, C.POINTER(_Json)]

    def capture_snapshot(self, snapshot, script):
        source = _Source()
        if self.lib.gdr_source(snapshot, C.byref(source)):
            raise Invalid('analysis_source')
        # Original accessor copies ALL rows/aliases and verifies source ownership.
        projection = self.capture(source.table, source.cfg, script)
        # The visitor exposes declarations, not rec_effective. Do not invent
        # off/direct modes or readiness from a zero-filled recognition object.
        return projection, dict(policy_projected=False)

    def render_snapshot(self, snapshot, budget):
        output = _Json()
        try:
            rc = self.lib.gdr_render(snapshot, budget, C.byref(output))
            if rc:
                raise Invalid('analysis_output_capacity' if rc == -2 else 'analysis_output')
            return C.string_at(output.data, output.bytes)
        finally:
            self.lib.gsr_json_close(C.byref(output))

    def batch(self, current, *, snapshot_budget=SNAPSHOT_BYTES):
        return DeclarationReviewBatch(self, current, snapshot_budget)


class DeclarationReviewBatch:
    """One synchronous collection; current() is the ORIGINAL owner gate.

    No native loan survives add(). Copies remain private until close(), which
    is required on every exit (use with). A refusal poisons this batch; no retry
    or partial Inspection. finish() is one audit observation, never a receipt.
    Call the original gate again before mutations through the original writer.
    The owner must serialize this batch, its inputs and all source mutations.
    """
    def __init__(self, owner, current, budget):
        if (not callable(current) or type(budget) is not int or
                not 0 <= budget <= SNAPSHOT_BYTES):
            raise Invalid('declaration_snapshot_budget')
        self.owner, self.current, self.budget = owner, current, budget
        self.entries, self.used = [], 0
        self.busy = self.failed = self.finished = self.closed = False

    def __enter__(self):
        self._available()
        return self

    def __exit__(self, *args):
        self.close()

    def _available(self):
        if self.busy:
            self.failed = True
        if self.closed or self.failed or self.finished or self.busy:
            raise Invalid('declaration_snapshot_unavailable')

    def _check(self):
        try:
            if self.current() is not True or self.failed:
                raise Invalid('declaration_snapshot_changed')
        except BaseException:
            # Never forward private owner error text.
            raise Invalid('declaration_snapshot_changed') from None

    def add(self, script, cfg, table, record):
        self._available()
        self.busy = True
        out = C.c_void_p()
        try:
            self._check()
            if (not isinstance(script, str) or not script or len(script.encode('utf-8')) > 256
                    or '\0' in script or type(record) is not bytes or len(record) > 8192):
                raise Invalid('declaration_snapshot_input')
            size = self.owner.lib.gdr_size()
            if len(self.entries) == 128 or size > self.budget - self.used:
                raise Invalid('declaration_snapshot_capacity')
            rc = self.owner.lib.gdr_copy(cfg, table, record, len(record), C.byref(out))
            if rc:
                raise Invalid('declaration_snapshot_copy')
            self._check()
            self.entries.append((script, out))
            self.used += size
            out = C.c_void_p()  # transfer native ownership only after both checks
        except BaseException:
            self.failed = True
            raise
        finally:
            self.owner.lib.gdr_close(out)
            self.busy = False

    def finish(self, local_wakes=(), **budgets):
        self._available()
        self.busy = True
        try:
            self._check()
            result = self.owner.inspect(self.entries, local_wakes, **budgets)
            self._check()
            self.finished = True
            return result
        except BaseException:
            self.failed = True
            raise
        finally:
            self.busy = False

    def close(self):
        if self.busy:
            # A reentrant callback cannot invalidate pointers in active analysis.
            self.failed = True
            raise Invalid('declaration_snapshot_unavailable')
        if self.closed:
            return
        self.closed = True
        for _, snapshot in self.entries:
            self.owner.lib.gdr_close(snapshot)
        self.entries.clear()
        self.used = 0
        self.current = None
