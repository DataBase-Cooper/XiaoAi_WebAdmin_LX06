"""A13/A14 local immutable object loan. HOST FIXTURE ONLY; no JSON parser here.

Native extension entry owns syntax/schema. Unicode NFC uses Python's Unicode
database in this host adapter; the product Unicode provider is still pending.
Source digests describe original retained bytes, not a new persistence store.
"""
import ctypes as C
from dataclasses import dataclass
import hashlib
from types import MappingProxyType
import unicodedata

from settings_draft import Invalid

LX06_TEST_FIXTURE_ONLY = True


class Origin(C.Structure):
    _fields_ = [('script', C.c_char * 65), ('flow', C.c_char * 65),
                ('settings', C.c_char * 65), ('revision', C.c_uint64)]


class Node(C.Structure):
    _pack_ = 1
    _fields_ = [('text', C.c_uint16), ('links', C.c_uint32)]

    @staticmethod
    def _signed_link(value):
        return value - 16384 if value & 8192 else value

    @property
    def child(self):
        return self._signed_link(self.links & 16383)

    @property
    def next(self):
        return self._signed_link((self.links >> 14) & 16383)

    @property
    def kind(self):
        return (self.links >> 28) & 7

    @property
    def wide(self):
        return (self.links >> 31) & 1


class View(C.Structure):
    _fields_ = [('nodes', C.POINTER(Node)), ('strings', C.POINTER(C.c_char)), ('numbers', C.POINTER(C.c_int64)),
                ('count', C.c_uint), ('used', C.c_uint), ('root', C.c_int),
                ('flows', C.c_int), ('schedules', C.c_int),
                ('node_capacity', C.c_uint), ('string_capacity', C.c_uint),
                ('number_capacity', C.c_uint),
                ('storage_bytes', C.c_size_t)]


class Clock(C.Structure):
    _fields_ = [('trusted', C.c_int), ('idle', C.c_int),
                ('wall_ms', C.c_int64), ('mono_ms', C.c_uint64)]


Nfc = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_char_p)
Consumer = C.CFUNCTYPE(C.c_int, C.c_void_p, C.POINTER(View), C.POINTER(Origin))


@Nfc
def _nfc(_, raw):
    try:
        text = raw.decode('utf-8')
        return int(1 <= len(text) <= 32 and unicodedata.normalize('NFC', text) == text)
    except BaseException:
        return 0


def origin(script, settings, carrier, revision):
    if (type(script) is not bytes or type(settings) is not bytes or
            type(carrier) is not bytes or not 0 < len(settings) <= 8192 or
            type(revision) is not int or not 1 <= revision < 2**64):
        raise Invalid('object_source')
    return Origin(*(hashlib.sha256(b).hexdigest().encode('ascii')
                    for b in (script, carrier, settings)), revision)


def _copy(v, t):
    n = v.nodes[t]
    if n.kind == 3:
        return C.string_at(C.cast(v.strings, C.c_void_p).value + n.text).decode('utf-8')
    if n.kind == 4:
        if not n.wide:
            return C.c_int16(n.text).value
        section, index = n.text >> 14, n.text & 16383
        widths = (3, 4, 6, 8)
        base = C.cast(v.numbers, C.c_void_p).value
        header = C.string_at(base, 8)
        counts = [int.from_bytes(header[i:i+2], 'little') for i in range(0, 8, 2)]
        offset = 8 + sum(counts[i] * widths[i] for i in range(section)) + index * widths[section]
        return int.from_bytes(C.string_at(base + offset, widths[section]), 'little', signed=True)
    if n.kind == 5:
        return bool(n.text)
    if n.kind == 6:
        return None
    result = []
    k = n.child
    while k >= 0:
        result.append(_copy(v, k))
        k = v.nodes[k].next
    if n.kind == 2:
        return tuple(result)
    return MappingProxyType(dict(zip(result[::2], result[1::2])))


class Objects:
    def __init__(self, library, *, fixture_only=False):
        if fixture_only is not True:
            raise Invalid('object_fixture')
        self.lib = C.CDLL(str(library))
        try:
            self.lib.eo_view_abi.restype = C.c_uint
            if self.lib.eo_view_abi() != 7:
                raise Invalid('object_abi')
        except AttributeError:
            raise Invalid('object_abi') from None
        self.lib.eo_new.restype = C.c_void_p
        self.lib.eo_load.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t, C.c_int,
                                    C.POINTER(Origin), Nfc, C.c_void_p]
        for name in ('eo_free', 'eo_revoke'):
            getattr(self.lib, name).argtypes = [C.c_void_p]
        self.lib.eo_consume.argtypes = [C.c_void_p, C.POINTER(Origin), Consumer, C.c_void_p]
        self.lib.eo_hold.argtypes = [C.c_void_p, C.POINTER(Origin)]
        self.lib.eo_release.argtypes = self.lib.eo_consume.argtypes
        self.lib.eo_schedule_consume.argtypes = [C.c_void_p, C.POINTER(Origin), C.POINTER(Clock), Consumer, C.c_void_p]
        self.handle = self.lib.eo_new()
        self._origin = None
        if not self.handle:
            raise Invalid('object_capacity')

    def load(self, raw, source, *, schedule=False):
        if not self.handle or type(raw) is not bytes or not isinstance(source, Origin):
            raise Invalid('object_source')
        # No fabricated raw/source relation and no implicit revision increment.
        if hashlib.sha256(raw).hexdigest().encode('ascii') != source.flow:
            raise Invalid('object_source')
        if self.lib.eo_load(self.handle, raw, len(raw), 2 if schedule else 1,
                            C.byref(source), _nfc, None):
            raise Invalid('object_refused')
        self._origin = Origin.from_buffer_copy(source)

    def consume(self, expected, *, clock=None):
        result = []

        @Consumer
        def receive(_, view, source):
            try:
                # Copy before native borrow expires. Deeply immutable objects;
                # this copy never grants runtime permission or a native lease.
                result.append(_copy(view.contents, view.contents.root))
                return 1
            except BaseException:
                return -1

        if not self.handle or not isinstance(expected, Origin):
            raise Invalid('object_source')
        args = (self.handle, C.byref(expected))
        rc = (self.lib.eo_consume(*args, receive, None) if clock is None else
              self.lib.eo_schedule_consume(*args, C.byref(clock), receive, None))
        if rc != 1 or len(result) != 1:
            raise Invalid('object_stale_or_unavailable')
        return result[0]

    def close(self):
        if self.handle:
            # Do not silently discard the only in-flight definition. Caller
            # must retain Objects and obtain the real B closure before retry.
            if self.lib.eo_revoke(self.handle):
                raise Invalid('object_in_flight')
            self.lib.eo_free(self.handle)
            self.handle = None
