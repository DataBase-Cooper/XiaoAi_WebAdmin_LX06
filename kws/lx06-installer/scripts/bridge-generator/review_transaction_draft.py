"""Fixture-only T24 dependency lease and cooperative pre-commit cancellation.

The dependency owner supplies ONE consistent lease under the native settings
lock. No files, services, locks, revisions, caps validators or clocks are built
here. Writers must obey the owner's lease/lock discipline through rename.
"""
from copy import deepcopy
import math
import time

from settings_draft import Invalid
from owner_transaction_draft import candidate_views
from form_codec_draft import review

LX06_TEST_FIXTURE_ONLY = True


class OperationControl:
    """Caller cancellation/absolute monotonic deadline, no background worker.

    A slow callback is not forcibly interrupted. The final native gate still
    refuses its result if cancellation/deadline occurred before rename.
    """
    def __init__(self, *, cancelled=lambda: False, deadline=None, now=time.monotonic):
        if (not callable(cancelled) or not callable(now) or
                (deadline is not None and (type(deadline) not in (int, float) or not math.isfinite(deadline)))):
            raise Invalid("operation_control")
        self.cancelled, self.deadline, self.now = cancelled, deadline, now

    def check(self):
        stopped = self.cancelled()
        if type(stopped) is not bool:
            raise Invalid("operation_control")
        if stopped:
            raise Invalid("operation_cancelled")
        if self.deadline is not None:
            now = self.now()
            if type(now) not in (int, float) or not math.isfinite(now):
                raise Invalid("operation_control")
            if now >= self.deadline:
                raise Invalid("operation_deadline")


class ReviewedTransaction:
    """Wrap an already loaded NativeTransaction, reusing the existing audit.

    acquire() runs INSIDE the original settings lock and returns an owner lease
    with data/current()/release(). data has exactly modes, other_views,
    local_wakes, caps, source; current() must return literal True until release.
    The owner retains revision/locking details; only audit data is copied here.
    No lease, report or authorization survives a request. No retries.
    """
    def __init__(self, native, script_id, k4, matcher, *, k3=None, declarations=None):
        if not isinstance(script_id, str) or native.name.decode("ascii") != script_id:
            raise Invalid("review_target")
        self.native, self.script_id, self.k4 = native, script_id, k4
        self.matcher, self.k3 = matcher, k3
        if declarations is not None and not callable(declarations):
            raise Invalid("declaration_owner")
        self.declarations = declarations
        self.cleanup_failed = False
        self.busy = False

    def write(self, request, acquire, *, control=None):
        if self.busy or self.cleanup_failed or not callable(acquire):
            raise Invalid("review_session_unavailable")
        if control is None:
            control = OperationControl()
        if not isinstance(control, OperationControl):
            raise Invalid("operation_control")
        lease, snapshot, refusal, committed = None, None, None, False

        def check():
            nonlocal refusal
            try:
                control.check()
                if lease is not None and lease.current() is not True:
                    raise Invalid("review_dependencies_changed")
                # Owner revision validation itself may take time or observe a
                # cancellation. Recheck at its completion, especially at the
                # final native gate immediately before rename/no-op success.
                control.check()
                return True
            except BaseException as error:
                # Never forward an owner's private exception message.
                refusal = (str(error) if type(error) is Invalid and str(error) in
                           ("operation_cancelled", "operation_deadline", "operation_control",
                            "review_dependencies_changed") else "review_dependency_refused")
                return False

        def audit(candidate):
            nonlocal lease, snapshot
            if not check():
                return False
            lease = acquire()
            if lease is None or not callable(getattr(lease, "release", None)):
                raise Invalid("review_lease")
            snapshot = deepcopy(lease.data)
            if (not isinstance(snapshot, dict) or set(snapshot) !=
                    {"modes", "other_views", "local_wakes", "caps", "source"} or
                    snapshot["source"] not in ("none", "snapshot", "online")):
                raise Invalid("review_snapshot")
            if (snapshot["source"] == "none") != (snapshot["caps"] is None):
                raise Invalid("review_snapshot")
            # Target views always come from CURRENT native candidate. A stale
            # global list must not add an old version of this same target.
            if any(v[0] == self.script_id for v in snapshot["other_views"]):
                raise Invalid("review_target_duplicate")
            if not check():
                return False
            views = candidate_views(candidate, self.script_id, self.k4, snapshot["modes"])
            report = review([*views, *snapshot["other_views"]], snapshot["local_wakes"], self.matcher,
                            caps=snapshot["caps"], k3=self.k3, source=snapshot["source"])
            return report["saveable"] is True and check()

        def audit_declarations(candidate):
            # Uses the SAME acquired lease and current native candidate. The
            # callback may copy per-App views, but must never retain pointers.
            return (check() and self.declarations(candidate, snapshot) is True and check())

        self.busy = True
        try:
            try:
                result = self.native.write(request, audit, gate=check,
                                           declarations=audit_declarations if self.declarations is not None else None)
                committed = True  # Includes a durable no-op; no post-commit cancellation check.
                return result
            except Invalid:
                if refusal:
                    raise Invalid(refusal) from None
                raise
        finally:
            snapshot = None
            if lease is not None:
                try:
                    lease.release()
                except BaseException:
                    # Cleanup cannot turn a known commit into a rejection.
                    # Block reuse and require reload/recovery, without retry.
                    self.cleanup_failed = True
                    if committed:
                        self.busy = False
                        raise Invalid("owner_committed_cleanup_failed") from None
            self.busy = False
