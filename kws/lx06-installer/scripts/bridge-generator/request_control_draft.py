"""Fixture-only HTTP request lifetime -> existing native transaction gates.

No handler, listener, worker, timeout policy or response protocol is installed.
The HTTP owner supplies one fully received request and its absolute monotonic
deadline, and calls cancel() on reset/disconnect. Sockets are only borrowed.
"""
import math
import os
import select
import socket
import time

from review_transaction_draft import OperationControl
from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class RequestSlot:
    """One synchronous HTTP connection slot; reuse invalidates the old request.

    Private object identity is deliberately independent of the fd number. The
    caller still owns socket close/reset and MUST call cancel() at that boundary.
    No cross-thread lifetime or forced interruption of callbacks is promised.
    """
    def __init__(self):
        self._active = None

    def begin(self, connection, *, deadline, now=time.monotonic):
        request = _Request(self, connection, deadline, now)
        self.cancel()
        self._active = request
        return request

    def cancel(self):
        if self._active is not None:
            self._active.cancel()
            self._active = None


class _Request:
    def __init__(self, slot, connection, deadline, now):
        if (not isinstance(connection, socket.socket) or not callable(now) or
                type(deadline) not in (int, float) or not math.isfinite(deadline)):
            raise Invalid("request_control")
        try:
            if connection.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) != socket.SOCK_STREAM:
                raise Invalid("request_control")
            fd = connection.fileno()
            identity = self._identity(fd)
            poller = select.poll()
            # ERR/HUP/NVAL are reported even with an empty requested event set.
            # Never read/peek or query SO_ERROR: request bytes/errors belong to
            # the HTTP owner. A readable FIN alone is not proof that the peer
            # stopped reading responses (a valid write-half-close).
            poller.register(fd, 0)
        except (OSError, ValueError):
            raise Invalid("request_control") from None
        self._slot, self._connection = slot, connection
        self._fd, self._expected, self._poller = fd, identity, poller
        self._cancelled = self._used = False
        self._control = OperationControl(cancelled=self._stopped, deadline=deadline, now=now)

    @staticmethod
    def _identity(fd):
        st = os.fstat(fd)
        return st.st_dev, st.st_ino, st.st_mode

    def cancel(self):
        self._cancelled = True

    def _stopped(self):
        if self._cancelled or self._slot._active is not self:
            return True
        try:
            if (self._connection.fileno() != self._fd or
                    self._identity(self._fd) != self._expected):
                self.cancel()
            elif any(flags & (select.POLLERR | select.POLLHUP | select.POLLNVAL)
                     for _, flags in self._poller.poll(0)):
                self.cancel()
        except (OSError, ValueError):
            self.cancel()
        return self._cancelled

    def write(self, reviewed, request, acquire):
        """One attempt, same lease/audit/rename path; no post-commit check/retry.

        Durable success, uncertain durability and cleanup failure retain the
        existing owner's meanings even if disconnect occurs during its return.
        Closing a response cannot roll back a record that was already renamed.
        """
        if self._used:
            raise Invalid("request_already_used")
        self._used = True
        try:
            # Reject a known closed/expired request before any native activity.
            try:
                self._control.check()
            except BaseException as error:
                public = (str(error) if type(error) is Invalid and str(error) in
                          ("operation_cancelled", "operation_deadline", "operation_control")
                          else "operation_control")
                raise Invalid(public) from None
            return reviewed.write(request, acquire, control=self._control)
        finally:
            self.cancel()
            # An old callback must not cancel a newer request in this slot.
            if self._slot._active is self:
                self._slot._active = None
