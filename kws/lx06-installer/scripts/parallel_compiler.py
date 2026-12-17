"""K7 isolated build adapters and observed compiler/linker input closure.

No fetch, strip, deployment or private library export. Static helpers are audited
separately. This module is called only by parallel_build's pinned OEM entry.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import selectors
import signal
import time
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TOOL_SEARCH = os.defpath + os.pathsep + '/usr/local/bin'
# Per generated -MD/ld record on the build host, not a device memory budget.
MAX_DEPENDENCY_RECORD_BYTES = 16 * 1024 * 1024
MAX_PRODUCTION_GUARD_BYTES = 1024 * 1024  # Offline Python source, not a wire limit.
QUERY_TIMEOUT_SECONDS = 10
MAX_QUERY_OUTPUT_BYTES = 64 * 1024  # Combined stdout/stderr, per host query.
BUILD_TIMEOUT_SECONDS = 120
MAX_BUILD_OUTPUT_BYTES = 16 * 1024 * 1024  # Combined host diagnostics/dependency trace.
import importlib.util
_sysroot_spec = importlib.util.spec_from_file_location('lx06_compiler_sysroot',
    Path(__file__).with_name('parallel_sysroot.py'))
_sysroot = importlib.util.module_from_spec(_sysroot_spec)
# The OEM pin must come from current source, not a valid cache for other bytes.
# Match the build entry's source-only import; no bytecode is read or written.
exec(compile(_sysroot_spec.loader.get_source(_sysroot_spec.name), _sysroot_spec.origin,
             'exec', dont_inherit=True), _sysroot.__dict__)
OEM_BASE_LIBRARIES = _sysroot.LIBRARIES
# Additional component libraries are explicit target-prefix inputs. They are
# never added to, or allowed to replace, the fixed seven-library OEM tree.
TARGET_LIBRARIES = ('libssl.so.1.0.0', 'libcrypto.so.1.0.0', 'libopus.so.0')
# Source integration is complete. Final application builds and ARM loading are
# separate gates; this empty source-gap inventory never certifies either one.
REV13_RELINK_GAPS = ()
D = 'runtime/dialogue-core/'
A = D + 'adapters/'
ADAPTERS = {
    'webd': ('lx06webd', 'dynamic', ['hooks/webd/' + n for n in
              ('webd.c', 'webd_standalone.c')] +
              ['hooks/robust/shim225.c', 'hooks/robust/stat225_shim.c',
               'hooks/upgrade/ota-verify.c', 'hooks/unified/dropbear-2017.75/libtomcrypt/src/hashes/sha2/sha256.c',
               'hooks/webd/app-target-settings.c'] +
              ['hooks/webd/native-settings/' + n for n in
               ('ctl-config.c', 'bridge-view.c', 'declaration-reader.c', 'token-sync-b16.c')] +
              ['runtime/common/bridge-contract/' + n for n in ('caps.c', 'caps_json.c', 'describe.c')] +
              [D + 'bridge/' + n for n in ('wire.c', 'discovery.c', 'operation.c', 'session.c', 'profile.c')] +
              [A + 'support/xiaozhi/ws_frame.c']),
    'processed-mic': ('processed-mic-tap.so', 'shared',
                      ['hooks/xiaoai/processed-mic-tap.c', 'hooks/xiaoai/native-wake-bridge.c',
                       'hooks/robust/stat225_shim.c']),
    'official-router': ('official-router', 'static',
                        ['hooks/xiaoai/official-router.c', 'runtime/doubao/src/json.c',
                         'hooks/robust/stat225_shim.c']),
    'official-play-gate': ('official-play-gate.so', 'shared', ['hooks/xiaoai/official-play-gate.c']),
    'listen-window': ('lx06-listen-window', 'static',
                     ['hooks/xiaoai/' + n for n in ('lx06-listen-window.c', 'listen-window.c', 'template-matcher.c')] +
                     ['runtime/common/control_asr.c', 'runtime/doubao/src/json.c',
                      'hooks/robust/stat225_shim.c']),
    'transport-adapter': ('lx06-transport-adapter', 'dynamic', [A + n for n in
        ('worker.c', 'transport.c', '../protocol.c', 'support/common/json.c', 'support/common/ogg_audio.c',
         'support/xiaozhi/protocol.c', 'support/xiaozhi/event.c', 'support/xiaozhi/opus_codec.c',
         'support/xiaozhi/ws.c', 'support/xiaozhi/ws_frame.c', 'support/doubao/ws.c',
         'support/doubao/ws_frame.c')] + ['hooks/webd/shim225.c']),
    'phone-worker': ('lx06-phone-worker', 'dynamic', [A+n for n in
                     ('phone_worker.c','phone.c','../protocol.c','support/xiaozhi/ws_frame.c')]+['hooks/webd/shim225.c']),
    # Filled only from the existing production build.py sources() authority.
    'dialogue-core': ('lx06-dialogued', 'dynamic', []),
}
_CORE_SOURCE_SNAPSHOT = None


def component_inputs(component):
    """One input list for inventory, preflight and actual linker arguments.

    Static helpers remain compiler-libc builds; they do not become OEM dynamic
    builds just because the outer release preflight requires an OEM directory.
    """
    if component not in ADAPTERS:
        raise ValueError('unknown component')
    if component == 'dialogue-core':
        ADAPTERS[component][2][:] = core_source_snapshot().names
    output, linkage, sources = ADAPTERS[component]
    libraries, headers, archives, target_libraries = [], [], [], []
    if linkage != 'static':
        libraries = (['libc.so.6', 'libdl.so.2'] if linkage == 'shared' else
                     ['libc.so.6', 'libm.so.6', 'libpthread.so.0', 'libutil.so.1', 'libgcc_s.so.1'])
        if component == 'processed-mic':
            libraries += ['libpthread.so.0']
        if component in ('webd', 'transport-adapter', 'phone-worker'):
            target_libraries += ['libssl.so.1.0.0', 'libcrypto.so.1.0.0']
            headers += ['include/openssl/ssl.h']
        if component == 'transport-adapter':
            target_libraries += ['libopus.so.0']
            headers += ['include/opus/opus.h']
        if component == 'dialogue-core':
            libraries = ['libc.so.6', 'libm.so.6', 'libpthread.so.0', 'libdl.so.2', 'libgcc_s.so.1']
            target_libraries += ['libopus.so.0']
            headers += ['include/opus/opus.h']
            if core_source_snapshot().phone:
                target_libraries += ['libssl.so.1.0.0', 'libcrypto.so.1.0.0']
                headers += ['include/openssl/ssl.h']
    if component == 'listen-window':
        headers += ['include/opus/opus.h']
        archives += ['lib/libopus.a']
    return dict(output=output, linkage=linkage, sources=list(sources),
                libraries=libraries, headers=headers, archives=archives,
                target_libraries=target_libraries)


def require_inputs(component, sysroot, target_prefix=None):
    requirements = component_inputs(component)
    # Preflight and compilation must reject directories that ld interprets as
    # search syntax, even if today's objects need no transitive library search.
    linker_search_flags(ADAPTERS[component][1], sysroot)
    if any(not (Path(sysroot)/n).is_file() for n in requirements['libraries']):
        raise ValueError('component OEM libraries missing')
    external = (requirements['headers'] + requirements['archives'] +
                ['lib/'+name for name in requirements['target_libraries']])
    if external and (target_prefix is None or any(not (Path(target_prefix)/n).is_file() for n in external)):
        raise ValueError('explicit offline target TLS/Opus prefix required')
    if requirements['target_libraries']:
        linker_search_flags(ADAPTERS[component][1], Path(target_prefix)/'lib')
    return requirements


def target_library_paths(component, target_prefix):
    """Fixed component names only; no loader search or baseline override."""
    names = component_inputs(component)['target_libraries']
    if names and target_prefix is None:
        raise ValueError('explicit offline target TLS/Opus prefix required')
    return {name: Path(target_prefix).absolute()/'lib'/name for name in names}


def linker_search_flags(linkage, sysroot):
    """One literal GNU ld rpath-link directory, without list/token expansion.

    -Xlinker protects commas from the GCC driver, but ld itself splits colons
    and expands ORIGIN/LIB tokens. Such spellings can select libraries outside
    the supplied directory; those indirect search hits need not appear in -t.
    Refuse them before tools/source work rather than certify the wrong closure.
    Check the original absolute spelling: a safe alias to an oddly named target
    is literal, and Closure separately pins its resolution. Static helpers have
    no rpath-link. This is not a general ld search or implicit-input audit.
    """
    if linkage == 'static':
        return []
    if linkage not in ('shared', 'dynamic'):
        raise ValueError('unknown component linkage')
    directory = str(Path(sysroot).absolute())
    if ':' in directory or any(token in directory for token in (
            '$ORIGIN', '${ORIGIN}', '$LIB', '${LIB}')):
        raise ValueError('literal linker search directory required')
    return ['-Xlinker', '-rpath-link', '-Xlinker', directory]


def fixed_header_flags(linkage, sysroot):
    """All adapters use the pinned headers, including static stat225 callers.

    Static linking still uses the compiler's explicitly pinned libc archives;
    this header policy does not establish their old-kernel compatibility.
    """
    if linkage not in ('dynamic', 'shared', 'static'):
        raise ValueError('unknown component linkage')
    directories = [Path(sysroot).absolute().parent/name for name in ('include', 'gcc-include')]
    if any(not path.is_dir() for path in directories):
        raise ValueError('fixed OEM include/gcc-include directories required')
    return ['-nostdinc', '-isystem', str(directories[0]), '-isystem', str(directories[1])]


def sha(path):
    # Closure inputs include large tool executables and static archives. Hash
    # a bounded buffer instead of retaining another complete file in memory.
    # Admit the opened descriptor, so a FIFO (including a path replaced after
    # is_file()) cannot block before the regular-file check. Links to regular
    # files remain supported; Closure separately pins their resolved targets.
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) |
                         getattr(os, 'O_NONBLOCK', 0))
    try:
        initial = os.fstat(descriptor)
        if not stat.S_ISREG(initial.st_mode):
            raise ValueError('build hash input is not a regular file')
        digest = hashlib.sha256()
        # Stop at the admitted size even if a writer keeps appending. The
        # final byte probe and descriptor metadata reject observed changes;
        # this is sampled stability, not an atomic filesystem snapshot.
        remaining = initial.st_size
        with os.fdopen(descriptor, 'rb', buffering=0, closefd=False) as stream:
            while remaining:
                chunk = stream.read(min(64 * 1024, remaining))
                if not chunk:
                    raise ValueError('build hash input changed while reading')
                digest.update(chunk)
                remaining -= len(chunk)
            if stream.read(1):
                raise ValueError('build hash input changed while reading')
        final = os.fstat(descriptor)
        if ((initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns) !=
                (final.st_size, final.st_mtime_ns, final.st_ctime_ns)):
            raise ValueError('build hash input changed while reading')
        return digest.hexdigest()
    finally:
        os.close(descriptor)


def read_regular_record(path, *, max_bytes, label):
    """Read one bounded regular record without newline/encoding conversion.

    Admit the opened descriptor, not a prior pathname check: a substituted
    FIFO must not wait for a writer, and a growing file must not extend the
    read indefinitely. Sample descriptor metadata and the current pathname
    after reading. This is not atomic isolation or a regular-file I/O timeout.
    """
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) |
                         getattr(os, 'O_NONBLOCK', 0))
    try:
        initial = os.fstat(descriptor)
        if not stat.S_ISREG(initial.st_mode):
            raise ValueError(f'{label} is not a regular file')
        if not 0 <= initial.st_size <= max_bytes:
            raise ValueError(f'{label} capacity exceeded')
        payload = bytearray()
        remaining = initial.st_size
        with os.fdopen(descriptor, 'rb', buffering=0, closefd=False) as stream:
            while remaining:
                chunk = stream.read(min(64 * 1024, remaining))
                if not chunk:
                    raise ValueError(f'{label} changed while reading')
                payload.extend(chunk)
                remaining -= len(chunk)
            if stream.read(1):
                raise ValueError(f'{label} changed while reading')
        final = os.fstat(descriptor)
        current = os.stat(path)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if identity(initial) != identity(final) or identity(final) != identity(current):
            raise ValueError(f'{label} changed while reading')
        return bytes(payload)
    finally:
        os.close(descriptor)


def read_dependency_record(path):
    return read_regular_record(path, max_bytes=MAX_DEPENDENCY_RECORD_BYTES,
                               label='dependency record')


def make_dependencies(text, cwd):
    """Decode the supported GCC -M/-MD prerequisite spelling, not shell words.

    GCC quotes whitespace/# with a backslash and doubles dollars; quotes in
    filenames stay literal. Refuse ambiguous raw backslashes and extra logical
    lines rather than silently pinning a different, possibly existing file.
    This is a restricted compiler-output decoder, not a general Make parser.
    """
    # GCC's wrapped rules have a separate backslash after a word separator.
    # A filename ending in a backslash must not lose it as a continuation.
    text = re.sub(r'(?<!\\)[ \t]\\\n[ \t]+', ' ', text)
    if text.endswith('\n'):
        text = text[:-1]
    if any(char in text for char in ('\n', '\r', '\x00')):
        raise ValueError('unsupported compiler dependency rule')
    if ':' not in text:
        raise ValueError('missing compiler dependency rule')
    target, prerequisites = text.split(':', 1)
    if not target.strip():
        raise ValueError('missing compiler dependency target')
    words, word = [], []
    index = 0
    while index < len(prerequisites):
        char = prerequisites[index]
        if char in ' \t':
            if word:
                words.append(''.join(word))
                word = []
        elif char in '\\$':
            index += 1
            if index == len(prerequisites) or (
                    char == '\\' and prerequisites[index] not in ' \t#') or (
                    char == '$' and prerequisites[index] != '$'):
                raise ValueError('unsupported compiler dependency escape')
            # GCC leaves a literal trailing backslash unchanged. Before the
            # next word separator this can look exactly like an escaped space
            # in ONE filename. Refuse an existing alternate prefix rather than
            # silently accepting a combined-name decoy. This check is sampled,
            # just like the prerequisite existence checks below.
            if char == '\\' and prerequisites[index] in ' \t' and os.path.lexists(
                    Path(cwd) / (''.join(word) + '\\')):
                raise ValueError('ambiguous compiler dependency escape')
            word.append(prerequisites[index])
        elif char == '#':
            raise ValueError('unsupported compiler dependency comment')
        else:
            word.append(char)
        index += 1
    if word:
        words.append(''.join(word))
    # Retain the spelling GCC actually used, including symlink directories and
    # '..'. Closure pins both this path and its resolved target. Resolving here
    # would hide a same-byte retarget while the old target remains readable.
    result = {(Path(cwd) / p).absolute() for p in words}
    if not result or any(not p.is_file() for p in result):
        raise ValueError('incomplete compiler dependencies')
    return result


def traced_inputs(text, cwd=ROOT):
    """Decode observed GNU ld trace rows without changing literal filenames.

    A trace is a line-oriented, unescaped format. Retain surrounding whitespace
    and Unicode line separators in filenames. Accept the original archive.a(member)
    spelling and GNU ld's (archive.a)member spelling only when unambiguous with a
    literal file. Unknown/missing rows cannot certify a complete input closure.
    """
    if '\r' in text or '\x00' in text:
        raise ValueError('unsupported linker trace')
    result = set()
    for line in text.split('\n'):
        if not line:
            continue
        names = [line]
        for pattern in (r'(.+\.a)\(([^()]+)\)', r'\((.+\.a)\)([^()]+)'):
            member = re.fullmatch(pattern, line)
            if member is not None:
                names.append(member[1])
        # A dangling link or special node at the literal spelling is still
        # ambiguous with an archive-member row; never substitute the archive.
        candidates = {(Path(cwd) / name).absolute() for name in names
                      if os.path.lexists(Path(cwd) / name)}
        if len(candidates) != 1 or not next(iter(candidates)).is_file():
            raise ValueError('ambiguous or incomplete linker trace')
        result.update(candidates)
    if not result:
        raise ValueError('empty linker trace')
    return result


def linker_dependencies(text, output, cwd=ROOT):
    """Read GNU ld's raw, line-oriented --dependency-file format.

    Unlike GCC -M this output does not escape spaces, dollars or '#'. Require
    the exact continued rule plus matching ordered empty rules; do not feed it
    to Make or a shell decoder. Unsupported formats/CR/NUL are refused. This
    adds observed indirect search inputs absent from -t, not a guarantee of all
    implicit inputs or pre-consumption pinning on the first link. LF filenames
    remain outside this unescaped text format's reliable representation.
    """
    if '\r' in text or '\x00' in text:
        raise ValueError('unsupported linker dependency record')
    lines = text.split('\n')
    if not lines or lines[0] != str(output) + ': \\':
        raise ValueError('unsupported linker dependency target')
    names = []
    index = 1
    while index < len(lines):
        line = lines[index]
        if not line.startswith('  ') or not line[2:]:
            raise ValueError('unsupported linker dependency rule')
        continued = line.endswith(' \\')
        names.append(line[2:-2] if continued else line[2:])
        index += 1
        if not continued:
            break
    # ld writes one blank line and an empty rule per dependency, preserving
    # order and literal spelling. Reject missing/trailing/extra records.
    expected = ['']
    for name in names:
        expected += [name + ':', '']
    if not names or any(not name for name in names) or lines[index:] != expected:
        raise ValueError('inconsistent linker dependency rules')
    result = {(Path(cwd) / name).absolute() for name in names}
    if any(not path.is_file() for path in result):
        raise ValueError('incomplete linker dependencies')
    return result


class Closure:
    def __init__(self, root=ROOT, *, verifiers=()):
        self.root = root.resolve()
        self.files = {}
        self.bindings = {}
        self.verifiers = tuple(verifiers)

    def observe(self, paths):
        for path in paths:
            original = Path(path).absolute()
            path = original.resolve(strict=True)
            if original in self.bindings and self.bindings[original] != path:
                raise ValueError('build input resolution changed')
            value = sha(path)
            if path in self.files and self.files[path] != value:
                raise ValueError('build input changed')
            self.files[path] = value
            self.bindings[original] = path

    def verify(self):
        try:
            changed = any(p.resolve() != target for p, target in self.bindings.items())
        except (OSError, RuntimeError):
            raise ValueError('build input resolution changed') from None
        if changed:
            raise ValueError('build input resolution changed')
        if any(not p.is_file() or sha(p) != h for p, h in self.files.items()):
            raise ValueError('build input changed')
        for verify in self.verifiers:
            verify()

    def report(self):
        # Private absolute paths are never emitted into the public result.
        rows = []
        for p, h in self.files.items():
            name = str(p.relative_to(self.root)) if p.is_relative_to(self.root) else 'external/' + p.name
            rows.append(dict(name=name, sha256=h, bytes=p.stat().st_size))
        return sorted(rows, key=lambda r: (r['name'], r['sha256']))


class CoreSourceSnapshot:
    """Pin the existing core source authority and its selected production list.

    Only build.py sources() and the existing ARM numeric/stat shims choose units.
    Recheck source bytes/path bindings and vendor-directory selection throughout
    discovery/linking; neither a second wildcard nor fixture list is accepted.
    """
    def __init__(self, root):
        self.root = Path(root)
        self.path = self.root/'runtime/dialogue-core/build.py'
        self.closure = Closure(self.root)
        self.closure.observe([self.path])
        payload = read_regular_record(self.path, max_bytes=MAX_PRODUCTION_GUARD_BYTES,
                                      label='production core source authority')
        if hashlib.sha256(payload).hexdigest() != self.closure.files[self.path.resolve()]:
            raise ValueError('core source authority changed')
        self.closure.verify()
        spec = importlib.util.spec_from_file_location('original_core_sources', self.path)
        self.module = importlib.util.module_from_spec(spec)
        exec(compile(payload, str(self.path), 'exec', dont_inherit=True), self.module.__dict__)
        self.phone = ()
        self.phone_flags = ()
        self.recipe = None
        self.generated = None
        self.recipe_selection = ()
        if hasattr(self.module, 'phone_source_inputs'):
            self.prepare_phone()
        self.selected = self.select()
        self.names = [str(p.relative_to(self.root)) for p in self.selected]
        self.verify()

    def prepare_phone(self):
        # Use the normal build's exact recipe, never a second parser selection.
        # Its raw generator inputs are separately pinned metadata; ALL emitted
        # C/include files actually used by GCC still pass the unchanged K8 scan.
        self.recipe_selection = tuple(self.module.phone_source_inputs())
        if not self.recipe_selection or len(set(self.recipe_selection)) != len(self.recipe_selection):
            raise ValueError('invalid normal phone recipe input selection')
        self.recipe = Closure(self.root.parents[1])
        self.recipe.observe(self.recipe_selection)
        patch_tool = shutil.which('patch', path=TOOL_SEARCH)
        if not patch_tool:
            raise ValueError('normal phone source patch tool missing')
        patch_tool = Path(patch_tool).resolve()
        if read_link_prefix(patch_tool, 4) != b'\x7fELF':
            raise ValueError('normal phone source patch tool must be ELF')
        self.recipe.observe([patch_tool])
        build = self.root/'build'
        build.mkdir(exist_ok=True)
        output = Path(tempfile.mkdtemp(prefix='oem-phone-source-', dir=build))
        env = clean_environment(output)
        def recipe_run(argv, **kwargs):
            self.closure.verify()
            self.recipe.verify()
            if not argv or str(argv[0]) != 'patch' or set(kwargs) != {'cwd'}:
                raise ValueError('unexpected normal phone generation command')
            value = capture_build([str(patch_tool), *map(str, argv[1:])],
                cwd=kwargs['cwd'], env=env).decode('utf-8')
            self.recipe.verify()
            self.closure.verify()
            return value
        sources, flags = self.module.phone_sources(output, runner=recipe_run)
        self.recipe.verify()
        self.phone, self.phone_flags = tuple(sources), tuple(flags)
        self.generated = Closure(self.root)
        self.generated.observe(p for p in (output/'phone-source').iterdir() if p.is_file())
        self.generated.verify()

    def select(self):
        paths = tuple(self.module.sources()) + self.phone + (
            self.root/'hooks/webd/shim225.c',
            self.root/'hooks/robust/stat225_shim.c',
        )
        if not paths or len(paths) != len(set(paths)) or any(not p.is_relative_to(self.root) for p in paths):
            raise ValueError('invalid production core source selection')
        return paths

    def verify(self):
        self.closure.verify()
        if self.recipe is not None:
            self.recipe.verify()
            self.generated.verify()
            if tuple(self.module.phone_source_inputs()) != self.recipe_selection:
                raise ValueError('normal phone recipe input selection changed')
        if self.select() != self.selected:
            raise ValueError('production core source selection changed')
        self.closure.verify()


def core_source_snapshot():
    global _CORE_SOURCE_SNAPSHOT
    if _CORE_SOURCE_SNAPSHOT is None:
        _CORE_SOURCE_SNAPSHOT = CoreSourceSnapshot(ROOT)
    if _CORE_SOURCE_SNAPSHOT.root != ROOT:
        raise ValueError('core source authority root changed')
    _CORE_SOURCE_SNAPSHOT.verify()
    return _CORE_SOURCE_SNAPSHOT


class ProductionGuardSnapshot:
    """Load the pinned K8 policy source, never timestamp-based Python caches.

    Policy is a build input, not a compiler/linker payload: the guard contains
    the fixture marker it searches for. Keep its separate provenance and carry
    its byte/path verifier through the returned component closure.
    """
    def __init__(self, root):
        import importlib.util
        path = Path(root)/'scripts/parallel_contracts.py'
        self.closure = Closure(root)
        self.closure.observe([path])
        payload = read_regular_record(path, max_bytes=MAX_PRODUCTION_GUARD_BYTES,
                                      label='production guard source')
        if hashlib.sha256(payload).hexdigest() != self.closure.files[path.resolve()]:
            raise ValueError('production guard input changed')
        self.closure.verify()
        spec = importlib.util.spec_from_file_location('k7_guard', path)
        self.module = importlib.util.module_from_spec(spec)
        exec(compile(payload, str(path), 'exec', dont_inherit=True), self.module.__dict__)
        self.closure.verify()

    def verify(self):
        self.closure.verify()

    def audit(self, paths):
        self.verify()
        self.module.audit_production_inputs(paths)
        self.verify()


def clean_environment(attempt):
    return dict(PATH=TOOL_SEARCH, LC_ALL='C', LANG='C', TMPDIR=str(attempt))


def capture_query(argv, *, cwd, env):
    """Bound metadata queries separately from source compilation and linking."""
    return _capture_command(argv, cwd=cwd, env=env, timeout=QUERY_TIMEOUT_SECONDS,
                            max_bytes=MAX_QUERY_OUTPUT_BYTES, label='compiler query')


def capture_build(argv, *, cwd, env):
    """Bound each dependency discovery, source compile and link invocation.

    Return exact bytes, never truncated diagnostics or a partial trace. These
    host limits do not bound generated disk files or qualify an OEM build.
    """
    return _capture_command(argv, cwd=cwd, env=env, timeout=BUILD_TIMEOUT_SECONDS,
                            max_bytes=MAX_BUILD_OUTPUT_BYTES, label='compiler build')


def _capture_command(argv, *, cwd, env, timeout, max_bytes, label):
    """Bound host command capture on Linux/WSL, preserving exact bytes.

    Keep the leader unreaped until refusal cleanup so its private group can be
    killed even when a descendant retains the pipes. This does not bound actual
    process creation, kernel I/O or descendants that escape the group or close
    both pipes, and is not a total host/device memory or execution sandbox.
    """
    if os.name != 'posix':
        raise ValueError(f'{label} requires the Linux/WSL build host')
    argv = [str(arg) for arg in argv]
    deadline = time.monotonic() + timeout
    process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        output = {process.stdout: bytearray(), process.stderr: bytearray()}
        size = 0
        with selectors.DefaultSelector() as selector:
            for stream in output:
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(argv, timeout)
                for key, _ in selector.select(remaining):
                    if time.monotonic() >= deadline:
                        raise subprocess.TimeoutExpired(argv, timeout)
                    try:
                        chunk = os.read(key.fd, min(4096, max_bytes - size + 1))
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    size += len(chunk)
                    if size > max_bytes:
                        raise ValueError(f'{label} output capacity exceeded')
                    output[key.fileobj].extend(chunk)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(argv, timeout)
        code = process.wait(timeout=remaining)
        stdout, stderr = bytes(output[process.stdout]), bytes(output[process.stderr])
        if code:
            raise subprocess.CalledProcessError(code, argv, output=stdout, stderr=stderr)
        return stdout
    finally:
        try:
            if process.returncode is None:
                os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        finally:
            process.stdout.close()
            process.stderr.close()
            process.wait(timeout=1)


class CompilerSnapshot:
    """Pin observed tools and driver resolution, including at final readback.

    This is sampled object/link input evidence, not atomic isolation or OEM
    provenance. Automatic external specs are refused, since -dumpspecs reports
    built-ins even when GCC consumes such a file. Other implicit configuration
    and tool shared libraries remain outside this sampled snapshot.
    """
    def __init__(self, name, environment, *, root=ROOT,
                 internal_names=('cc1', 'as'), include_plugin=False):
        self.name = str(name)
        self.environment = dict(environment)
        self.root = Path(root).resolve(strict=True)
        self.cc = self.locate(self.name, 'object compiler missing')
        self.closure = Closure(self.root)
        self.closure.observe([self.cc])
        self.require_builtin_specs()
        self.identity = self.describe()
        self.internal_tools = {name: self.internal_tool(name) for name in internal_names}
        self.closure.observe(self.internal_tools.values())
        self.include_plugin = include_plugin
        self.plugin = self.plugin_path() if include_plugin else None
        if self.plugin is not None:
            self.closure.observe([self.plugin])
        self.verify()

    def locate(self, name, error):
        path = Path(name)
        if not path.is_absolute() and os.path.dirname(name):
            name = str(self.root/path)
        located = shutil.which(name, path=self.environment['PATH'])
        if not located:
            raise ValueError(error)
        return Path(located).resolve(strict=True)

    def command(self, argv):
        return capture_query([str(a) for a in argv], cwd=self.root,
                             env=self.environment).decode('utf-8')

    def path_query(self, option, *flags):
        # GCC emits one unescaped path followed by LF. Strip only that record
        # terminator: surrounding spaces/tabs are filename bytes, while CR,
        # NUL or extra lines cannot safely identify one compiler input. Keep
        # identity/specs output separate; it may legitimately be multiline.
        value = self.command([self.cc, *flags, option])
        if (not value.endswith('\n') or not value[:-1] or
                any(char in value[:-1] for char in ('\n', '\r', '\x00'))):
            raise ValueError('unsupported compiler path query')
        return value[:-1]

    def internal_tool(self, name):
        value = self.path_query('-print-prog-name='+name)
        return self.locate(value, 'object compiler internal tool missing')

    def plugin_path(self):
        value = self.path_query('-print-file-name=liblto_plugin.so')
        path = self.root/value
        if path.is_file():
            return path.resolve(strict=True)
        if value == 'liblto_plugin.so':
            return None  # GCC's explicit not-found response; recheck later.
        raise ValueError('compiler plugin missing')

    def describe(self):
        return {key: self.command([self.cc, option]) for key, option in (
            ('version', '--version'), ('target', '-dumpmachine'), ('specs', '-dumpspecs'))}

    def require_builtin_specs(self):
        # Do not parse external specs: %include/spec functions can introduce
        # inputs absent from -M and ld -t. Only GCC's not-found response is
        # accepted; a local node named specs would make that spelling ambiguous.
        value = self.path_query('-print-file-name=specs')
        if value != 'specs' or os.path.lexists(self.root/'specs'):
            raise ValueError('automatic external compiler specs are unsupported')

    def verify(self):
        self.closure.verify()
        self.require_builtin_specs()
        if self.locate(self.name, 'object compiler missing') != self.cc or any(
                self.internal_tool(name) != path for name, path in self.internal_tools.items()):
            raise ValueError('object compiler tool resolution changed')
        if self.include_plugin and self.plugin_path() != self.plugin:
            raise ValueError('compiler plugin resolution changed')
        if self.describe() != self.identity:
            raise ValueError('object compiler configuration changed')
        self.closure.verify()

    def report(self):
        self.verify()
        return dict(compiler=self.identity['version'].splitlines()[0],
            target=self.identity['target'].strip(),
            specs_sha256=hashlib.sha256(self.identity['specs'].encode()).hexdigest(),
            observed_tool_inputs=self.closure.report(),
            scope='observed driver/internal tools/plugin bytes and resolution/built-in configuration; automatic external specs refused; not tool shared libraries, OEM provenance or ARM loading')


def read_link_prefix(path, size):
    """Sample a regular link input's prefix without waiting on a FIFO.

    Format probes run after pathname/hash checks, which cannot protect a later
    blocking open from substitution. Admit the actual descriptor and check its
    metadata and current path after the bounded prefix read. Closure still owns
    full content/binding checks; this is not atomic isolation or an I/O timeout.
    """
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) |
                         getattr(os, 'O_NONBLOCK', 0))
    try:
        initial = os.fstat(descriptor)
        if not stat.S_ISREG(initial.st_mode):
            raise ValueError('link input is not a regular file')
        payload = bytearray()
        remaining = min(size, initial.st_size)
        with os.fdopen(descriptor, 'rb', buffering=0, closefd=False) as stream:
            while remaining:
                chunk = stream.read(remaining)
                if not chunk:
                    raise ValueError('link input changed while reading prefix')
                payload.extend(chunk)
                remaining -= len(chunk)
        final = os.fstat(descriptor)
        current = os.stat(path)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if identity(initial) != identity(final) or identity(final) != identity(current):
            raise ValueError('link input changed while reading prefix')
        return bytes(payload)
    finally:
        os.close(descriptor)


def require_self_contained_archive(path):
    """No external thin members or linker scripts in explicit archive inputs.

    This is a format precondition, not a member/ABI/provenance audit. Closure
    still pins the complete archive bytes and original path before source work.
    """
    if read_link_prefix(path, 8) != b'!<arch>\n':
        raise ValueError('explicit archive must be self-contained ar')


class SupportArchiveSnapshot:
    """Resolve GCC's dynamic-link support archive before its first consumption.

    Keep the driver spelling as well as its resolved target. A self-contained ar
    archive is required: thin archives can name unobserved external members.
    This records the selected toolchain input, not its provenance or target ABI.
    Static helpers retain their separate compiler-libc policy.
    """
    def __init__(self, toolchain):
        self.toolchain = toolchain
        self.closure = Closure(toolchain.root)
        self.path = self.locate()
        self.closure.observe([self.path])
        self.verify()

    def locate(self):
        value = self.toolchain.path_query('-print-libgcc-file-name')
        path = Path(value)
        if not path.is_absolute() or not path.is_file():
            raise ValueError('explicit GCC support archive missing')
        require_self_contained_archive(path)
        return path

    def verify(self):
        self.closure.verify()
        if self.locate() != self.path:
            raise ValueError('GCC support archive selection changed')
        self.closure.verify()


def require_arm_link_input(path, *, shared):
    """Reject indirect linker inputs before source work, not a full ELF audit.

    GNU ld accepts INPUT/GROUP scripts in place of a named .so or CRT object.
    Their transitive files are only discovered by the first link trace, too
    late to pin before compilation. Explicit dynamic libraries must instead be
    ARM hard-float EABI5 DSOs, and CRT inputs ARM EABI5 relocatable objects.
    The final ABI/NEEDED/symbol audit remains a separate mandatory gate.
    """
    header = read_link_prefix(path, 52)
    if (len(header) != 52 or header[:7] != b'\x7fELF\x01\x01\x01' or
            struct.unpack_from('<HHI', header, 16) != (3 if shared else 1, 40, 1) or
            struct.unpack_from('<H', header, 40)[0] != 52):
        raise ValueError('explicit link input must be an ARM ELF32 DSO' if shared else
                         'explicit startup input must be an ARM ELF32 object')
    flags = struct.unpack_from('<I', header, 36)[0]
    if (flags & 0xff000000 != 0x05000000 or
            (shared and (not flags & 0x400 or flags & 0x200))):
        raise ValueError('explicit link input ARM ABI mismatch')


class StartupSnapshot:
    """Base machinery for pinned startup selections before source work."""
    START = ('Scrt1.o', 'crti.o', 'crtbeginS.o')
    END = ('crtendS.o', 'crtn.o')
    ARCHIVES = ()
    QUERY_FLAGS = ()

    def __init__(self, toolchain):
        self.toolchain = toolchain
        self.closure = Closure(toolchain.root)
        self.paths = self.locate()
        self.closure.observe(self.paths.values())
        self.verify()

    def locate(self):
        paths = {}
        for name in (*self.START, *self.END, *self.ARCHIVES):
            value = self.toolchain.path_query('-print-file-name='+name, *self.QUERY_FLAGS)
            path = Path(value)
            if not path.is_absolute() or not path.is_file():
                raise ValueError('explicit compiler static archive missing' if name in self.ARCHIVES else
                                 'explicit compiler startup object missing')
            if name in self.ARCHIVES:
                require_self_contained_archive(path)
            else:
                require_arm_link_input(path, shared=False)
            paths[name] = path
        return paths

    def verify(self):
        self.closure.verify()
        if self.locate() != self.paths:
            raise ValueError('compiler startup selection changed')
        self.closure.verify()


class OEMStartupSnapshot(StartupSnapshot):
    """Fixed glibc2.25 startup/csu_init; never select modern Scrt1 implicitly."""
    START = ('Scrt1.o', 'crti.o', 'crtbeginS.o', 'elf-init.o')

    def __init__(self, toolchain, sysroot):
        self.directory = Path(sysroot).absolute().parent/'crt'
        super().__init__(toolchain)

    def locate(self):
        paths = {name: self.directory/name for name in (*self.START, *self.END)}
        for path in paths.values():
            require_arm_link_input(path, shared=False)
        return paths


class StaticLinkSnapshot(StartupSnapshot):
    """Pin the static helper's compiler-libc inputs before source discovery.

    Keep the existing ARM GCC static C link order, but pass the selected CRT
    and self-contained archives explicitly under -nostdlib. This is still the
    toolchain's static libc, not OEM glibc2.25 startup or stat225 qualification.
    """
    START = ('crt1.o', 'crti.o', 'crtbeginT.o')
    END = ('crtend.o', 'crtn.o')
    ARCHIVES = ('libm.a', 'libgcc.a', 'libgcc_eh.a', 'libc.a')
    QUERY_FLAGS = ('-static',)


class ComponentDiscovery(Closure):
    """Observed inputs plus the ordered per-unit dependency selection.

    File hashes alone cannot detect a new, earlier include candidate while the
    old selected header remains unchanged. Keep the original -M sets and exact
    flags for comparison with ordinary discovery, without another scan/parser.
    """
    def capture(self, component, units):
        self.selection = (component, tuple((source, tuple(flags), frozenset(deps))
            for source, flags, _dep, _obj, deps in units))

    def require_match(self, current):
        self.verify()
        if self.selection != current.selection:
            raise ValueError('batch compiler dependency selection changed')


def discover_component(component, attempt, sysroot, cc, tools, opus_prefix=None):
    """Use the actual adapter's flags/tool/input policy without compiling.

    The batch orchestrator retains this closure across all component builds.
    Compilation repeats discovery, compares the original per-unit selections,
    and checks its own -MD set. This does not certify arbitrary negative include
    queries, transient restored mutations or atomic filesystem isolation.
    """
    return _component(component, attempt, sysroot, cc, tools, opus_prefix,
                      discovery_only=True)


def compile_component(component, attempt, sysroot, cc, tools, opus_prefix=None, *, discovery=None):
    return _component(component, attempt, sysroot, cc, tools, opus_prefix, discovery=discovery)


def _component(component, attempt, sysroot, cc, tools, opus_prefix=None, *, discovery_only=False,
               discovery=None):
    if component not in ADAPTERS:
        raise ValueError('missing isolated adapter')
    attempt,sysroot,cc=Path(attempt).resolve(),Path(sysroot).absolute(),Path(cc).resolve()
    if opus_prefix is not None:
        opus_prefix=Path(opus_prefix).absolute()
    requirements = require_inputs(component, sysroot, opus_prefix)
    core_sources = core_source_snapshot() if component == 'dialogue-core' else None
    oem_inputs = _sysroot.snapshot(sysroot)
    output_name, linkage, names = ADAPTERS[component]
    # Refuse missing fixed headers before creating a component work directory
    # or probing the compiler. Both dependency discovery and compilation use
    # this exact policy, and their observed file bindings remain in Closure.
    header_flags = fixed_header_flags(linkage, sysroot)
    work = attempt / component
    work.mkdir()
    env = clean_environment(work)
    def run(args):
        # These outputs contain unescaped filenames. Universal newline decoding
        # would turn a literal CR (or CRLF) into LF before the restricted
        # dependency/trace parsers can refuse it, potentially selecting a decoy.
        return capture_build([str(a) for a in args], cwd=ROOT, env=env).decode('utf-8')
    # All declared translation units are known now. Pin them together before
    # tool discovery: observing each only after its own -M would accept a later
    # source changed while an earlier unit was being compiled. Keep original
    # spellings so same-byte alias retargets are checked as well.
    source_paths = [ROOT/name for name in names]
    source_inputs = Closure()
    source_inputs.observe(source_paths)
    guard = ProductionGuardSnapshot(ROOT)
    toolchain = CompilerSnapshot(cc, env, root=ROOT,
        internal_names=('cc1', 'as', 'collect2', 'ld'), include_plugin=True)
    support = SupportArchiveSnapshot(toolchain) if linkage != 'static' else None
    startup = (OEMStartupSnapshot(toolchain, sysroot) if linkage == 'dynamic' else
               StaticLinkSnapshot(toolchain) if linkage == 'static' else None)
    # Preserve resolution checks beyond this component: parallel_build.relink
    # verifies every returned closure again after all builds and ABI audits.
    # Generated objects are pinned immediately after compilation, before the
    # first linker trace can discover them. Keep the final ELF in this separate
    # closure too: it is an output, not a source/linker input. The parent closure
    # carries both verifiers through ABI audits and final multi-component checks.
    artifacts = Closure(work)
    closure = ComponentDiscovery(verifiers=(source_inputs.verify, guard.verify, toolchain.verify, artifacts.verify,
        *((core_sources.verify,) if core_sources is not None else ()),
        lambda: _sysroot.verify_unchanged(sysroot, oem_inputs),
        *((discovery.verify,) if discovery is not None else ()),
        *((support.verify,) if support is not None else ()),
        *((startup.verify,) if startup is not None else ())))
    closure.observe([__file__, ROOT/'scripts/parallel_build.py',
                     ROOT/'scripts/parallel_sysroot.py', cc, *tools])
    source_inputs.verify()
    if core_sources is not None and core_sources.recipe is None:
        closure.observe([core_sources.path])
    closure.observe(source_paths)
    closure.observe(toolchain.closure.files)
    if support is not None:
        closure.observe([support.path])
    if startup is not None:
        closure.observe(startup.paths.values())
    # Explicit libraries, like archives/CRT, must be observed before dependency
    # discovery or compilation can change their bytes or path bindings.
    target_libraries = target_library_paths(component, opus_prefix)
    library_paths = [sysroot/n for n in requirements['libraries']] + list(target_libraries.values())
    closure.observe(library_paths)
    for path in library_paths:
        require_arm_link_input(path, shared=True)
    flags = ['-std=c11', '-O2', '-Wall', '-Wextra', '-D_TIME_BITS=32', '-D_FILE_OFFSET_BITS=32', *header_flags]
    flags += ['-fPIC'] if linkage == 'shared' else ['-fPIE'] if linkage == 'dynamic' else []
    if component == 'dialogue-core':
        # Match the original production build flags; no host/selected-profile fixtures.
        flags += ['-Werror', '-Wno-unused-function', '-fstack-usage', '-pthread',
                  '-I'+str(ROOT/D/'vendor/libfvad/include'),
                  '-I'+str(ROOT/D/'vendor/libfvad/src'), '-I'+str(opus_prefix/'include')]
        if core_sources.phone:
            flags += [*core_sources.phone_flags, '-DXZ_OPENSSL_1_0_COMPAT']
    extra_inputs = []
    db = ROOT/'hooks/unified/dropbear-2017.75'
    if component == 'webd':
        flags += ['-DLX06_WEBD_STANDALONE', '-DLX06_FW_VERSION="unknown"',
                  '-I'+str(ROOT/'hooks/robust'), '-I'+str(ROOT/'hooks/unified/xcryptinc'),
                  '-I'+str(db), '-I'+str(db/'libtomcrypt/src/headers'),
                  '-DLX06_NATIVE_TARGET_SETTINGS', '-DLX06_NATIVE_TOKEN_SETTINGS',
                  '-D_POSIX_C_SOURCE=200809L', '-DXZ_OPENSSL_1_0_COMPAT',
                  '-Wno-deprecated-declarations', '-Wno-misleading-indentation',
                  '-Wno-sign-compare', '-Wno-unused-function',
                  '-I'+str(ROOT/'hooks/webd/native-settings'),
                  '-I'+str(ROOT/'runtime/dialogue-core/bridge'),
                  '-I'+str(ROOT/'runtime/doubao/src'), '-I'+str(opus_prefix/'include')]
    if component == 'listen-window':
        flags += ['-I'+str(ROOT/'hooks/xiaoai'), '-I'+str(ROOT/'hooks/robust'), '-I'+str(opus_prefix/'include')]
        extra_inputs = [opus_prefix/n for n in requirements['archives']]
    if component in ('transport-adapter','phone-worker'):
        # Deliberately no /usr/include host fallback for TLS/Opus headers.
        flags += ['-D_POSIX_C_SOURCE=200809L', '-DXZ_OPENSSL_1_0_COMPAT',
                  '-Wno-deprecated-declarations','-Wno-misleading-indentation',
                  '-I'+str(ROOT/A/'support/common'), '-I'+str(ROOT/A/'support/xiaozhi'),
                  '-I'+str(opus_prefix/'include')]
    # Explicit static archives are known before linking; do not discover their
    # content/binding only after the first linker run has already consumed them.
    closure.observe(extra_inputs)
    for path in extra_inputs:
        require_self_contained_archive(path)
    # Discover every translation unit before compiling any of them. Otherwise a
    # header used only by a later unit could change during an earlier compile
    # and its new bytes/binding would be accepted as that header's initial input.
    # This is a sampled dependency closure, not an atomic filesystem snapshot.
    units = []
    for index, source in enumerate(source_paths):
        specific = flags.copy()
        if source.name in ('shim225.c', 'stat225_shim.c'):
            specific += ['-D_POSIX_C_SOURCE=200809L']
        if source.name in ('ota-verify.c', 'sha256.c'):
            specific += ['-DARGTYPE=4']
        if source.name == 'ota-verify.c':
            specific += ['-DOTA_VERIFY_LIBRARY']
        dep = work/f'{index}.d'
        obj = work/f'{index}.o'
        closure.verify()
        before = make_dependencies(run([cc, *specific, '-M', '-MT', 'unit', source]), ROOT)
        closure.observe(before)
        closure.verify()
        units.append((source, specific, dep, obj, before))
    closure.capture(component, units)
    if discovery is not None:
        # Pin the batch prepass selection, not just the selected files' bytes.
        # Reject added/removed/shadowed dependencies before any source compile.
        discovery.require_match(closure)
    if discovery_only:
        # No objects, ELF, linker trace or ABI/provenance success report. Keep
        # all original dependency bindings and tool/library verifiers alive.
        closure.verify()
        return closure
    objects = []
    for source, specific, dep, obj, before in units:
        closure.verify()
        run([cc, *specific, '-MD', '-MF', dep, '-c', source, '-o', obj])
        artifacts.observe([obj])
        after = make_dependencies(read_dependency_record(dep).decode('utf-8'), ROOT)
        if before != after:
            raise ValueError('compiler dependency closure changed')
        closure.observe(after)
        closure.verify()
        objects.append(obj)
    output = work/output_name
    if linkage == 'static':
        # These are standalone static helpers, not a claim of OEM dynamic ABI.
        link = [cc, '-static', '-nostdlib',
                *(startup.paths[n] for n in startup.START), *objects, *extra_inputs,
                startup.paths['libm.a'], '-Wl,--start-group',
                *(startup.paths[n] for n in startup.ARCHIVES[1:]), '-Wl,--end-group',
                *(startup.paths[n] for n in startup.END)]
    else:
        start, end = [], []
        if startup is not None:
            start = [startup.paths[n] for n in startup.START]
            end = [startup.paths[n] for n in startup.END]
        # -Wl splits on commas, even inside an existing directory name. Pass
        # the search path as one linker argument so filename bytes cannot turn
        # into extra options (for example --defsym) or input names.
        link = [cc, '-nostdlib', '-shared' if linkage == 'shared' else '-pie',
                '-Wl,-z,now,-z,relro,-z,defs',
                *linker_search_flags(linkage, sysroot)]
        if target_libraries:
            link += linker_search_flags(linkage, opus_prefix/'lib')
        if linkage == 'dynamic':
            link += ['-Wl,--dynamic-linker=/lib/ld-linux-armhf.so.3']
        link += [*start, *objects, *library_paths, support.path, *end]
    # The explicit inputs are pinned before source work. Still require a real
    # successful link trace: compiler specs can introduce other inputs.
    closure.verify()
    def link_inputs(pass_number):
        # Separate files prevent an omitted second record from reusing the
        # first. -Xlinker keeps the generated filename one literal argument.
        dep = work/f'link-{pass_number}.d'
        trace = run([*link, '-Wl,-t', '-Xlinker', '--dependency-file',
                     '-Xlinker', dep, '-o', output])
        traced = traced_inputs(trace)
        dependencies = linker_dependencies(read_dependency_record(dep).decode('utf-8'), output)
        if not traced.issubset(dependencies):
            raise ValueError('linker trace/dependency mismatch')
        return traced, dependencies
    traced, linked = link_inputs(1)
    artifacts.observe([output])
    explicit = [*objects, *extra_inputs, *library_paths,
        *([support.path] if support is not None else []),
        *(startup.paths.values() if startup is not None else [])]
    if not set(explicit).issubset(traced):
        raise ValueError('missing linker trace')
    closure.observe(linked)
    closure.verify()
    first_sha = sha(output)
    # Relink once with the full observed input set already pinned. Unknown
    # specs/implicit inputs and atomic isolation are not certified by this.
    second_traced, second_linked = link_inputs(2)
    if second_traced != traced or second_linked != linked or sha(output) != first_sha:
        raise ValueError('nonrepeatable linker closure')
    closure.verify()
    # K8 scans the actual include/link closure, including archives and outputs.
    guard.audit(list(closure.files) + [output])
    # Store portable flag identities, not absolute private header/library paths.
    header_names = {str(sysroot.parent/name): '<oem-sysroot>/'+name
                    for name in ('include', 'gcc-include')}
    def public_compile_flags(values):
        return [('-DLX06_PHONE_SETTINGS_IMPL_PATH="<source>/runtime/model-adapter/script-settings.c"'
                 if flag.startswith('-DLX06_PHONE_SETTINGS_IMPL_PATH=') else header_names.get(flag, flag))
                for flag in values if not flag.startswith('-I')]
    public_flags = public_compile_flags(flags)
    provenance = toolchain.report()
    details = dict(linkage=linkage, compiler_specs_sha256=provenance['specs_sha256'],
        compiler_provenance=provenance, compile_flags=public_flags, inputs=closure.report(),
        production_guard_inputs=guard.closure.report(),
        translation_units=[dict(source=str(source.relative_to(ROOT)) if source.is_relative_to(ROOT)
                                else 'external/'+source.name,
                                flags=public_compile_flags(specific))
                           for source, specific, _dep, _obj, _before in units],
        generated_artifacts=artifacts.report())
    if core_sources is not None and core_sources.recipe is not None:
        details['normal_phone_source_recipe'] = dict(
            authority=core_sources.closure.report(), inputs=core_sources.recipe.report(),
            emitted=core_sources.generated.report())
    closure.verify()
    return output, closure, details
