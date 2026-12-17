"""LX06_TEST_FIXTURE_ONLY. I0 deterministic dependencies, never production."""
from collections import deque, OrderedDict
from copy import deepcopy

FIXTURE_MARKER = 'LX06_TEST_FIXTURE_ONLY'


class Clock:
    def __init__(self):
        self.ms = 0
    def advance(self, ms):
        assert ms >= 0
        self.ms += ms


class Transport:
    def __init__(self):
        self.sent = []
        self.incoming = deque()
        self.online = True
    def send(self, frame):
        if not self.online:
            raise ConnectionError('offline')
        self.sent.append(deepcopy(frame))
    def receive(self):
        return self.incoming.popleft() if self.incoming else None


class CapsStub:
    """Each dial re-fetches. Snapshot is only available to save-time validation."""
    def __init__(self, fixture):
        self.fixture = deepcopy(fixture)
        self.fetches = 0
    def dial(self, transport):
        transport.send({'action':'caps.request'})
        self.fetches += 1
        return deepcopy(self.fixture)


class LedgerStub:
    """Read-only result fixture, deliberately has no admission or phone storage."""
    def __init__(self, records):
        self.records = deepcopy(records)
        self.read = set()
    def list(self):
        self.read.update(r['task_id'] for r in self.records)
        return deepcopy(self.records)


class AnnounceStub:
    """K5/K6, explicit completion injection; queue policy is PROVISIONAL."""
    def __init__(self, clock):
        self.clock = clock
        self.queue = deque()
        self.seen = OrderedDict()
        self.active = None
        self.events = []
    def result(self, result, audible=True):
        key = (result['task_id'], result['command_id'])
        protected = {item[0] for item in self.queue}
        if self.active is not None:
            protected.add(self.active[0])
        for old, at_ms in list(self.seen.items()):
            if old not in protected and self.clock.ms - at_ms >= 86400000:
                del self.seen[old]
        if key in self.seen:
            return 'duplicate'
        if len(self.queue) + (self.active is not None) >= 16:
            return 'defer-ledger'
        if len(self.seen) >= 64:
            return 'defer-ledger'
        self.seen[key] = self.clock.ms
        if audible:
            self.queue.append((key, deepcopy(result), self.clock.ms))
        return 'queued' if audible else 'silent'
    def poll(self, busy):
        if self.active is not None or busy or not self.queue:
            return None
        self.active = self.queue.popleft()
        return deepcopy(self.active[1])
    def finish(self, status):
        assert status in ('done','failed','cancelled') and self.active is not None
        self.events.append((self.active[0],status))
        self.active = None
