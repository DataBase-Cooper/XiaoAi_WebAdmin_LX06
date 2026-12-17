"""Offline contract model only. Not a server, storage quota or production code.

Requires a private, pre-created directory and cooperating writers; never deletes.
The caller retains its input until a complete admission is acknowledged.
"""
import fcntl
import hashlib
import json
import os
import re
import secrets
import stat
from contextlib import contextmanager

ID = re.compile(r'^[0-9a-f]{32}$')
NAME = re.compile(r'^[A-Za-z0-9._-]{1,64}$')


class Refused(Exception):
    pass


class Store:
    def __init__(self, path, byte_cap, item_cap):
        self.d = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.byte_cap, self.item_cap = byte_cap, item_cap
        st = os.fstat(self.d)
        if st.st_uid != os.geteuid() or st.st_mode & 0o077:
            raise Refused('directory must be private and owned')
        self.lock = os.open('.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600, dir_fd=self.d)
        self._regular(self.lock)
        os.fsync(self.d)

    @staticmethod
    def _regular(fd):
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.geteuid() or st.st_mode & 0o077:
            raise Refused('untrusted entry')

    @contextmanager
    def _locked(self):
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(self.lock, fcntl.LOCK_UN)

    def _read(self, name, limit):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=self.d)
        try:
            self._regular(fd)
            data = b''
            while len(data) <= limit:
                part = os.read(fd, min(65536, limit + 1 - len(data)))
                if not part:
                    return data
                data += part
            raise Refused('entry too large')
        finally:
            os.close(fd)

    def _create(self, name, data):
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=self.d)
        try:
            view = memoryview(data)
            while view:
                count = os.write(fd, view)
                if count <= 0:
                    raise OSError('short write')
                view = view[count:]
            os.fsync(fd)
        finally:
            os.close(fd)
        os.fsync(self.d)

    def _index(self):
        entries = os.listdir(self.d)
        ids = set()
        for entry in entries:
            if entry == '.lock':
                continue
            parts = entry.split('.')
            if len(parts) != 2 or not ID.fullmatch(parts[0]) or parts[1] not in ('meta', 'data', 'done'):
                raise Refused('unknown entry')
            ids.add(parts[0])
        total = 0
        for ident in ids:
            try:
                raw = self._read(ident + '.meta', 512)
                meta = json.loads(raw)
                if (set(meta) != {'name', 'length'} or not isinstance(meta['name'], str)
                        or not NAME.fullmatch(meta['name']) or meta['name'] in ('.', '..')
                        or type(meta['length']) is not int or meta['length'] <= 0):
                    raise ValueError('invalid metadata')
                total += meta['length']
            except (OSError, ValueError, TypeError, KeyError) as e:
                raise Refused('unreconciled index') from e
        return len(ids), total

    def reserve(self, name, length):
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in ('.', '..') or type(length) is not int or length <= 0:
            raise Refused('invalid request')
        with self._locked():
            count, used = self._index()
            if count >= self.item_cap or length > self.byte_cap - used:
                raise Refused('capacity: body not accepted; client retains input')
            while True:
                ident = secrets.token_hex(16)
                try:
                    self._create(ident + '.meta', json.dumps({'name': name, 'length': length}, separators=(',', ':')).encode())
                    return ident
                except FileExistsError:
                    continue

    def complete(self, ident, body, fault=None):
        if not isinstance(ident, str) or not ID.fullmatch(ident):
            raise Refused('invalid identity')
        with self._locked():
            self._index()
            meta = json.loads(self._read(ident + '.meta', 512))
            try:
                os.stat(ident + '.data', dir_fd=self.d, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise Refused('already started; never overwrite')
            data = body()
            if not isinstance(data, bytes) or len(data) != meta['length']:
                raise Refused('body length mismatch; reservation retained')
            self._create(ident + '.data', data)
            if fault:
                fault('data', ident)
            self._create(ident + '.done', hashlib.sha256(data).hexdigest().encode())
            if fault:
                fault('done', ident)

    def admit(self, name, length, body, fault=None):
        ident = self.reserve(name, length)
        if fault:
            fault('reserved', ident)
        self.complete(ident, body, fault)
        return ident

    def retrieve(self, ident):
        if not isinstance(ident, str) or not ID.fullmatch(ident):
            raise Refused('invalid identity')
        with self._locked():
            self._index()
            meta = json.loads(self._read(ident + '.meta', 512))
            data = self._read(ident + '.data', meta['length'])
            digest = self._read(ident + '.done', 64)
            if len(data) != meta['length'] or digest != hashlib.sha256(data).hexdigest().encode():
                raise Refused('incomplete or changed object')
            return meta['name'], data

    def retry(self, ident, deploy):
        name, data = self.retrieve(ident)
        return deploy(name, data)
