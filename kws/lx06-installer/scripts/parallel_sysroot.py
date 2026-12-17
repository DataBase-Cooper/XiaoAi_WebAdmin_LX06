"""Revision 13 OEM input gate; reads local inputs only, never supplies libraries.

The seven-library pin is authoritative. SHA256SUMS additionally checks the
supplied header/CRT tree for completeness and change; it is not independent
provenance for those files or proof that the compiler actually consumed them.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

INSTALLER = Path(__file__).resolve().parents[1]
LIBDIR = INSTALLER / 'sysroot/oem-glibc-2.25/lib'
LIBRARIES = ('ld-linux-armhf.so.3', 'libc.so.6', 'libdl.so.2',
             'libgcc_s.so.1', 'libm.so.6', 'libpthread.so.0', 'libutil.so.1')
LIBRARY_PIN = '6a904fc3daefe10e74e4c3c42eb4e663d65ce3c682df929defa6b14eb9bae7aa'
MANIFEST = 'SHA256SUMS.txt'
MAX_MANIFEST_BYTES = 4 * 1024 * 1024
MAX_FILES = 16384
# Offline traversal capacity, including root, manifest, files and directories.
# The manifest's file limit does not bound empty directories or walk state.
MAX_TREE_ENTRIES = 32768


class _AdmittedIdentityChanged(ValueError):
    """Distinguish admission loss from descriptor/read failures internally."""


def summary(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True,
        separators=(',', ':')).encode('utf-8')).hexdigest()


def require_expected_pin(value):
    # This CLI argument confirms the fixed baseline; it cannot redefine it.
    if type(value) is not str or value != LIBRARY_PIN:
        raise ValueError('OEM expected pin must equal the official revision 13 pin')


def regular(path, directory=False):
    info = path.lstat()
    if (path.is_symlink() or getattr(info, 'st_file_attributes', 0) &
            getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)):
        raise ValueError('OEM symlink/reparse input refused')
    if not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)):
        raise ValueError('OEM input must be an ordinary directory/file')
    return info


def file_identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def directory_identity(info):
    # Ignore atime: enumeration itself can update it. Keep the first admitted
    # identity/metadata rather than accepting a later replacement as baseline.
    return file_identity(info)


def file_content(path, *, digest=False, max_bytes=None, expected_identity=None):
    """Sample one ordinary file, streaming hashes and bounding manifest bytes.

    Path checks alone cannot protect a later open from FIFO/symlink replacement.
    Compare the admitted descriptor with the original and final lstat samples.
    This is sampled stability, not atomic isolation or a regular-file I/O timeout.
    """
    path = Path(path)
    before = regular(path)
    if expected_identity is not None and file_identity(before) != expected_identity:
        raise _AdmittedIdentityChanged('OEM file changed before reading')
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) |
                         getattr(os, 'O_NONBLOCK', 0))
    try:
        initial = os.fstat(descriptor)
        identity = file_identity
        if not stat.S_ISREG(initial.st_mode) or identity(before) != identity(initial):
            raise ValueError('OEM input changed before reading')
        if max_bytes is not None and not 0 <= initial.st_size <= max_bytes:
            raise ValueError('OEM manifest size invalid')
        content = hashlib.sha256() if digest else bytearray()
        remaining = initial.st_size
        with os.fdopen(descriptor, 'rb', buffering=0, closefd=False) as stream:
            while remaining:
                chunk = stream.read(min(64 * 1024, remaining))
                if not chunk:
                    raise ValueError('OEM input changed while reading')
                if digest:
                    content.update(chunk)
                else:
                    content.extend(chunk)
                remaining -= len(chunk)
            if stream.read(1):
                raise ValueError('OEM input changed while reading')
        final = os.fstat(descriptor)
        current = regular(path)
        if identity(initial) != identity(final) or identity(final) != identity(current):
            raise ValueError('OEM input changed while reading')
        return content.hexdigest() if digest else bytes(content)
    finally:
        os.close(descriptor)


def manifest_entries(data):
    if not data or len(data) > MAX_MANIFEST_BYTES:
        raise ValueError('OEM manifest size invalid')
    try:
        text = data.decode('utf-8')
    except UnicodeError as error:
        raise ValueError('OEM manifest encoding invalid') from error
    entries, folded = {}, set()
    lines = text.split('\n')
    if lines[-1] == '':
        lines.pop()
    for line in lines:
        match = re.fullmatch(r'([0-9a-f]{64}) [ *](.+)', line)
        if match is None:
            raise ValueError('OEM manifest line invalid')
        digest, name = match.groups()
        parts = name.split('/')
        if (name != name.strip() or name == MANIFEST or
                any(p in ('', '.', '..') or p.endswith(('.', ' ')) for p in parts) or
                any(ord(c) < 32 or ord(c) == 127 or c in '\\:*?"<>|' for c in name) or
                PurePosixPath(name).is_absolute() or
                any(p.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL',
                    *('COM'+str(i) for i in range(1, 10)),
                    *('LPT'+str(i) for i in range(1, 10))} for p in parts)):
            raise ValueError('OEM manifest path invalid')
        if name.casefold() in folded:
            raise ValueError('OEM manifest duplicate path')
        folded.add(name.casefold())
        entries[name] = digest
        if len(entries) > MAX_FILES:
            raise ValueError('OEM manifest file capacity exceeded')
    if not entries:
        raise ValueError('OEM manifest empty')
    return entries


def snapshot(libdir):
    libdir = Path(libdir).absolute()
    # The official tree is an input, not an arbitrary alternate directory that
    # a caller can bless by supplying its own expected content hash.
    if libdir != LIBDIR or libdir.resolve() != LIBDIR:
        raise ValueError('OEM revision 13 fixed sysroot directory required')
    root = libdir.parent
    regular(root.parent, directory=True)
    directories = {path: directory_identity(regular(path, directory=True))
                   for path in (root, libdir)}

    def check_directory(path):
        current = directory_identity(regular(path, directory=True))
        if current != directories[path]:
            raise ValueError('OEM directory changed during verification')

    manifest = root / MANIFEST
    manifest_identity = file_identity(regular(manifest))
    data = file_content(manifest, max_bytes=MAX_MANIFEST_BYTES,
                        expected_identity=manifest_identity)
    expected = manifest_entries(data)
    observed, folded, files = {}, set(), {}

    # An explicit worklist avoids Python recursion and keeps only one scandir
    # descriptor open. Count directories as well as files before retaining any
    # new path, so empty/unlisted directory trees cannot grow the walk forever.
    pending = [root]
    entry_count = 1
    while pending:
        directory = pending.pop()
        check_directory(directory)
        with os.scandir(directory) as children:
            for child in children:
                entry_count += 1
                if entry_count > MAX_TREE_ENTRIES:
                    raise ValueError('OEM directory entry capacity exceeded')
                path = Path(child.path)
                info = path.lstat()
                is_directory = stat.S_ISDIR(info.st_mode)
                admitted = regular(path, directory=is_directory)
                name = path.relative_to(root).as_posix()
                if name.casefold() in folded:
                    raise ValueError('OEM duplicate directory entry')
                folded.add(name.casefold())
                if is_directory:
                    identity = directory_identity(admitted)
                    if path in directories and directories[path] != identity:
                        raise ValueError('OEM directory changed during verification')
                    directories[path] = identity
                    pending.append(path)
                elif name != MANIFEST:
                    if name not in expected:
                        raise ValueError('OEM unlisted file')
                    files[path] = file_identity(admitted)
                    observed[name] = file_content(path, digest=True,
                                                  expected_identity=files[path])
                    if observed[name] != expected[name]:
                        raise ValueError('OEM manifest content mismatch')
        check_directory(directory)
    if observed != expected:
        raise ValueError('OEM manifest missing file')
    for prefix in ('include/', 'gcc-include/', 'crt/'):
        if not any(name.startswith(prefix) for name in observed):
            raise ValueError('OEM header/CRT manifest incomplete')
    if 'README.md' not in observed:
        raise ValueError('OEM provenance README missing')
    libraries = {name[4:]: value for name, value in observed.items() if name.startswith('lib/')}
    if set(libraries) != set(LIBRARIES):
        raise ValueError('OEM exactly seven baseline library files required')
    pin = summary(libraries)
    if pin != LIBRARY_PIN:
        raise ValueError('OEM official library content pin mismatch')
    # The manifest is an input as well. A replacement during this read cannot
    # silently redefine the file set for the returned snapshot.
    try:
        final_data = file_content(manifest, max_bytes=MAX_MANIFEST_BYTES,
                                  expected_identity=manifest_identity)
    except _AdmittedIdentityChanged as error:
        raise ValueError('OEM manifest changed during verification') from error
    if final_data != data:
        raise ValueError('OEM manifest changed during verification')
    # Catch edits to directories already scanned (including empty ones) while
    # other files or the manifest were being read. This is sampled stability,
    # not an atomic filesystem snapshot or no-follow descriptor traversal.
    for directory in directories:
        check_directory(directory)
    # In-place edits to an already hashed file need not change its parent's
    # metadata. Recheck its first admitted identity after the entire walk and
    # manifest read. This adds bounded metadata samples, not a second hash pass
    # or an atomic snapshot; a change after its final sample remains possible.
    for path, admitted in files.items():
        if file_identity(regular(path)) != admitted:
            raise ValueError('OEM file changed during verification')
    # Equal bytes do not prove that the original manifest survived the walk.
    # Retain its first admission through both reads and the final file checks.
    if file_identity(regular(manifest)) != manifest_identity:
        raise ValueError('OEM manifest changed during verification')
    return dict(library_sha256=pin, library_files=libraries,
        manifest_sha256=hashlib.sha256(data).hexdigest(), directory_files=observed,
        directory_summary_sha256=summary(observed),
        scope='fixed seven-library pin and full manifest consistency only; header/CRT provenance, consumption, ABI and ARM load remain separate gates')


def verify_unchanged(libdir, original):
    if snapshot(libdir) != original:
        raise ValueError('OEM complete sysroot changed during build')
