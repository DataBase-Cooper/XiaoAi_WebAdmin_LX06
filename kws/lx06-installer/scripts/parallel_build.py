#!/usr/bin/env python3
"""K7 isolated preflight/relink/ABI audit. Never deploys. OEM inputs required."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import selectors
import signal
import time
import importlib.util
_spec=importlib.util.spec_from_file_location('lx06_parallel_compiler',Path(__file__).with_name('parallel_compiler.py'))
_compiler=importlib.util.module_from_spec(_spec)
# Execute checkout source, never timestamp/unchecked-hash bytecode that can
# describe different policy bytes from the recorded source input. get_source
# retains Python's encoding/newline handling and the original module globals.
# This does not provide an atomic source snapshot or a source-I/O deadline.
exec(compile(_spec.loader.get_source(_spec.name), _spec.origin, 'exec',
             dont_inherit=True), _compiler.__dict__)
ADAPTERS,compile_component=_compiler.ADAPTERS,_compiler.compile_component
_sysroot = _compiler._sysroot
MAX_RUNTIME_DEPENDENCIES = 128  # Offline audit capacity, not a device/runtime budget.
MAX_AUDIT_IMAGE_BYTES = 64 * 1024 * 1024  # Per ELF on the offline build host.
PROBE_TIMEOUT_SECONDS = 10
MAX_PROBE_OUTPUT_BYTES = 64 * 1024  # stdout + stderr, per host version probe.
AUDIT_TIMEOUT_SECONDS = 30
MAX_AUDIT_OUTPUT_BYTES = 16 * 1024 * 1024  # Combined diagnostics, per host ELF command.
GIT_TIMEOUT_SECONDS = 10
MAX_GIT_OUTPUT_BYTES = 16 * 1024 * 1024  # Combined host metadata/diagnostics.


def git_output(argv):
    """Bound read-only source queries without inherited Git redirection.

    Callers supply an explicit -C repository. Keep NUL-delimited filenames as
    bytes; truncation must never become a partial source inventory. Repository
    config and Git/tool execution identity remain separate trust boundaries.
    """
    if os.name != 'posix':
        raise ValueError('Git metadata requires the Linux/WSL build host')
    # Windows-created linked worktrees store a drive-qualified gitdir pointer.
    # Translate only that administrative pointer for Linux Git; never rewrite
    # .git or consult another worktree's source. Keep all queries read-only.
    if len(argv) >= 4 and argv[1] == '-C':
        import re
        root = Path(argv[2]).absolute()
        pointer = root/'.git'
        if pointer.is_file():
            text = _compiler.read_regular_record(pointer, max_bytes=4096,
                label='worktree gitdir pointer').decode('utf-8')
            match = re.fullmatch(r'gitdir: ([A-Za-z]):/([^\r\n\0]+)\r?\n?', text)
            if match:
                gitdir = Path('/mnt')/match[1].lower()/match[2]
                argv = [argv[0], '--git-dir='+str(gitdir), '--work-tree='+str(root),
                        '-C', str(root), *argv[3:]]
    environment = _compiler.clean_environment(os.getcwd())
    environment.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_TERMINAL_PROMPT='0')
    return _compiler._capture_command(argv, cwd=None, env=environment,
        timeout=GIT_TIMEOUT_SECONDS, max_bytes=MAX_GIT_OUTPUT_BYTES, label='Git metadata')


def audit_output(argv, *, env):
    """Bound readelf/nm/objdump capture, independently of build/query limits.

    Preserve strict UTF-8 and universal-newline text for existing ELF parsers.
    No truncated output may become ABI evidence. This is a per-command host
    boundary; it does not bound the whole graph audit, disk writes or RSS.
    """
    payload = _compiler._capture_command(argv, cwd=None, env=env,
        timeout=AUDIT_TIMEOUT_SECONDS, max_bytes=MAX_AUDIT_OUTPUT_BYTES, label='ELF audit')
    return payload.decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')


def bounded_probe(argv, environment):
    """Bound Linux/WSL version probes, including inherited output pipes.

    No shell, stdin, temporary output file or unbounded communicate buffer.
    Abort the private process group on refusal; descendants escaping that group
    are outside this boundary. Process creation and kernel I/O are not deadlines.
    Other compiler/audit commands retain their existing execution policy.
    """
    if os.name != 'posix':
        raise ValueError('version probes require the Linux/WSL build host')
    deadline = time.monotonic() + PROBE_TIMEOUT_SECONDS
    process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, env=environment, start_new_session=True)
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
                    raise subprocess.TimeoutExpired(argv, PROBE_TIMEOUT_SECONDS)
                for key, _ in selector.select(remaining):
                    if time.monotonic() >= deadline:
                        raise subprocess.TimeoutExpired(argv, PROBE_TIMEOUT_SECONDS)
                    try:
                        chunk = os.read(key.fd, min(4096, MAX_PROBE_OUTPUT_BYTES - size + 1))
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    size += len(chunk)
                    if size > MAX_PROBE_OUTPUT_BYTES:
                        raise ValueError('version probe output capacity exceeded')
                    output[key.fileobj].extend(chunk)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(argv, PROBE_TIMEOUT_SECONDS)
        code = process.wait(timeout=remaining)
        stdout, stderr = bytes(output[process.stdout]), bytes(output[process.stderr])
        if code:
            raise subprocess.CalledProcessError(code, argv, output=stdout, stderr=stderr)
        return stdout
    finally:
        # Do not reap before killing on refusal: the unreaped leader reserves
        # its PID/group identity even if it exited with inherited pipes open.
        # Successful probes do not certify descendants that closed both pipes.
        try:
            if process.returncode is None:
                os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        finally:
            process.stdout.close()
            process.stderr.close()
            process.wait(timeout=1)


def probe_tool_version(exe, attempt):
    payload = bounded_probe([str(exe), '--version'], _compiler.clean_environment(attempt))
    text = payload.decode('utf-8')
    if not text or '\r' in text or '\0' in text or not text.split('\n')[0].strip():
        raise ValueError('invalid version probe output')
    return text.split('\n')[0]


def read_audit_image(path):
    """Sample bounded regular ELF bytes before parsing their internal tables.

    Earlier Closure/path checks cannot protect this later open from a FIFO
    substitution. Preserve regular-file aliases and raw bytes; Closure retains
    the complete content/binding evidence. This is sampled stability, not an
    atomic snapshot, a regular-file I/O deadline or a total memory budget.
    """
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_BINARY', 0) |
                         getattr(os, 'O_NONBLOCK', 0))
    try:
        initial = os.fstat(descriptor)
        if not stat.S_ISREG(initial.st_mode):
            raise ValueError('ELF audit image is not a regular file')
        if not 0 <= initial.st_size <= MAX_AUDIT_IMAGE_BYTES:
            raise ValueError('ELF audit image capacity exceeded')
        payload = bytearray()
        remaining = initial.st_size
        with os.fdopen(descriptor, 'rb', buffering=0, closefd=False) as stream:
            while remaining:
                chunk = stream.read(min(64 * 1024, remaining))
                if not chunk:
                    raise ValueError('ELF audit image changed while reading')
                payload.extend(chunk)
                remaining -= len(chunk)
            if stream.read(1):
                raise ValueError('ELF audit image changed while reading')
        final = os.fstat(descriptor)
        current = os.stat(path)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if identity(initial) != identity(final) or identity(final) != identity(current):
            raise ValueError('ELF audit image changed while reading')
        return bytes(payload)
    finally:
        os.close(descriptor)


def dynamic_symbols(text):
    """Read wide, C-locale readelf metadata without losing binding/visibility.

    nm's letter/name output alone cannot establish that another ELF can use a
    definition. Local, hidden and internal definitions never supply the graph's
    external requirements. This remains an aggregate check, not loader binding.
    Refuse incomplete or unfamiliar metadata rather than inventing exports.
    """
    import re
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    header = re.fullmatch(r"Symbol table '\.dynsym' contains ([0-9]+) entr(?:y|ies):", lines[0]) if lines else None
    if (header is None or len(lines) < 2 or
            lines[1].split() != ['Num:', 'Value', 'Size', 'Type', 'Bind', 'Vis', 'Ndx', 'Name']):
        raise ValueError('dynamic symbol metadata missing')
    count = int(header[1])
    if not 1 <= count <= 65536 or len(lines) != count + 2:
        raise ValueError('dynamic symbol metadata incomplete')
    records = []
    for index, line in enumerate(lines[2:]):
        fields = line.split(maxsplit=7)
        if len(fields) < 7 or fields[0] != str(index) + ':' or not re.fullmatch(r'[0-9a-fA-F]+', fields[1]):
            raise ValueError('malformed dynamic symbol metadata')
        _, value, size, kind, binding, visibility, section, *names = fields
        if (not re.fullmatch(r'(?:[0-9]+|0x[0-9a-fA-F]+)', size) or
                kind not in ('NOTYPE', 'OBJECT', 'FUNC', 'SECTION', 'FILE', 'COMMON', 'TLS', 'IFUNC') or
                binding not in ('LOCAL', 'GLOBAL', 'WEAK', 'UNIQUE') or
                visibility not in ('DEFAULT', 'PROTECTED', 'HIDDEN', 'INTERNAL') or
                not re.fullmatch(r'(?:[0-9]+|UND|ABS|COM)', section)):
            raise ValueError('unsupported dynamic symbol metadata')
        name = names[0] if names else ''
        if index == 0:
            if (int(value, 16) != 0 or int(size, 0 if size.startswith('0x') else 10) != 0 or
                    (kind, binding, visibility, section, name) != ('NOTYPE', 'LOCAL', 'DEFAULT', 'UND', '')):
                raise ValueError('malformed dynamic null symbol')
            continue
        # readelf appends the numeric version index to undefined versioned names.
        match = re.fullmatch(r'(\S+)(?: \([0-9]+\))?', name)
        if not match:
            raise ValueError('malformed dynamic symbol name')
        symbol = match[1]
        records.append(dict(name=symbol, value=int(value, 16),
                            size=int(size, 0 if size.startswith('0x') else 10), kind=kind, binding=binding,
                            visibility=visibility, section=section))
    return records


def is_dynamic_export(row):
    return (row['section'] != 'UND' and row['binding'] in ('GLOBAL', 'WEAK', 'UNIQUE') and
            row['visibility'] in ('DEFAULT', 'PROTECTED'))


def dynamic_exports(records):
    """Keep kinds for every external candidate, including version aliases."""
    available = {}
    for row in records:
        if not is_dynamic_export(row):
            continue
        keys = {row['name'].replace('@@', '@')}
        if '@@' in row['name']:
            keys.add(row['name'].split('@@')[0])
        for key in keys:
            available.setdefault(key, set()).add(row['kind'])
    return available


def check_export_hash_coverage(records, sysv_owners, gnu_layout):
    """Do not count a definition omitted by a declared lookup table.

    Reuse the existing export policy and validated name/chain evidence. Check
    every declared table independently, including both-hash files. An offered
    definition also needs at least one table: section-only symbol listings do
    not establish dynamic lookup. This is a conservative audit, not the target
    loader's choice of table or binding. Unoffered symbols may remain unindexed.
    """
    for number, row in enumerate(records, 1):
        if not is_dynamic_export(row):
            continue
        if sysv_owners is None and gnu_layout is None:
            raise ValueError('dynamic export has no lookup hash table: '+row['name'])
        if sysv_owners is not None and sysv_owners[number] < 0:
            raise ValueError('SysV hash omits dynamic export: '+row['name'])
        if gnu_layout is not None and (not gnu_layout['chain_count'] or number < gnu_layout['first']):
            raise ValueError('GNU hash omits dynamic export: '+row['name'])


def exported_dynamic_symbols(text):
    """Compatibility reader for callers needing only eligible name keys."""
    return set(dynamic_exports(dynamic_symbols(text)))


def symbol_types_compatible(required, provided):
    """Conservative audit policy, not an ELF loader or C signature checker.

    Reject explicit function/data conflicts and all TLS/non-TLS conflicts.
    NOTYPE says nothing about function versus data; retain it as unspecified,
    never as proof of either. IFUNC is callable, COMMON is object storage.
    """
    groups = {'FUNC': 'call', 'IFUNC': 'call', 'OBJECT': 'data', 'COMMON': 'data',
              'TLS': 'tls', 'NOTYPE': 'unspecified'}
    left, right = groups.get(required), groups.get(provided)
    if left is None or right is None:
        return False
    if 'tls' in (left, right):
        return left == right
    return left == right or 'unspecified' in (left, right)


def tool_path(name):
    # Same search path as compiler internals. Do not let an inherited PATH/CC
    # select a wrapper whose delegated driver bytes are outside the closure.
    exe = shutil.which(name, path=_compiler.TOOL_SEARCH)
    if not exe:
        raise ValueError('missing tool: '+name)
    path = Path(exe).resolve()
    if _compiler.read_link_prefix(path, 4) != b'\x7fELF':
        raise ValueError('tool must be a directly pinned ELF executable')
    return path


def digest(p):
    # Reuse the compiler's regular-descriptor, bounded-buffer hash reader.
    # Preflight also uses this without a later Closure, so sample the caller's
    # pathname around hashing and refuse observed replacement/alias changes.
    # This is not an atomic snapshot or a tool execution identity guarantee.
    initial = os.stat(p)
    value = _compiler.sha(p)
    final = os.stat(p)
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    if identity(initial) != identity(final):
        raise ValueError('build digest path changed while hashing')
    return value


def preflight(source_sha, sysroot, components, attempt, opus_prefix=None):
    root = Path(__file__).resolve().parents[3]
    head = git_output(['git','-C',str(root),'rev-parse','HEAD']).decode('utf-8').strip()
    if head != source_sha:
        raise ValueError('source SHA mismatch')
    required = _compiler.OEM_BASE_LIBRARIES
    if not sysroot.is_dir() or any(not (sysroot/n).is_file() for n in required):
        raise ValueError('explicit OEM glibc 2.25 library directory required')
    sysroot_snapshot = _sysroot.snapshot(sysroot)
    entries = {name:'scripts/parallel_compiler.py' for name in ADAPTERS}
    if not components or len(set(components)) != len(components) or any(c not in entries for c in components):
        raise ValueError('unknown component')
    requirements = {c: _compiler.require_inputs(c, sysroot, opus_prefix) for c in components}
    # Pin the complete set before the first probe can change a later tool.
    # Re-resolve names as well as hashing: same-byte alias retargets must not
    # silently replace the sampled executable. This is sampled path/content
    # evidence, not atomic isolation or proof of execution/shared-library bytes.
    tool_paths = {name: tool_path(name) for name in (
        'arm-linux-gnueabihf-gcc', 'arm-linux-gnueabihf-readelf',
        'arm-linux-gnueabihf-objdump', 'arm-linux-gnueabihf-nm')}
    tools = {name: dict(sha256=digest(exe)) for name, exe in tool_paths.items()}
    def verify_tool(name):
        exe = tool_paths[name]
        if tool_path(name) != exe or digest(exe) != tools[name]['sha256']:
            raise ValueError('preflight tool changed')
    for name, exe in tool_paths.items():
        verify_tool(name)
        tools[name]['version'] = probe_tool_version(exe, attempt)
        verify_tool(name)
    # Fixed seven-library authority plus the complete supplied header/CRT tree.
    # Re-read after tool probes, before creating an attempt or a success record.
    _sysroot.verify_unchanged(sysroot, sysroot_snapshot)
    report = dict(schema=1,source_sha=head,stage='preflight_only_not_relinked',
                  sysroot_sha256=sysroot_snapshot['library_sha256'],
                  sysroot_files=sysroot_snapshot['library_files'],
                  sysroot_manifest=sysroot_snapshot,
                  relink_implementation_pending=list(_compiler.REV13_RELINK_GAPS),
                  tools=tools,components=[dict(name=c,entry=entries[c],entry_sha256=digest(root/'kws/lx06-installer'/entries[c]),inputs=requirements[c],abi='pending',arm_load='pending') for c in components],
                  required_next=['actual OEM relink','interpreter/NEEDED/symbol availability','no GLIBC>2.25/time64/C23','shim disassembly: no self recursion','ARM load by sole operator'])
    for name in tool_paths:
        verify_tool(name)
    attempt.mkdir(parents=True,exist_ok=False)
    (attempt/'preflight.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def inspect_elf(binary, sysroot, readelf='arm-linux-gnueabihf-readelf',
                nm='arm-linux-gnueabihf-nm', objdump='arm-linux-gnueabihf-objdump', shared=False, require_shims=False,
                dependency_closure=None, target_libraries=None):
    """Fail closed on dynamic ARM ABI and dependency symbols; never executes ELF.
    Shared objects have no PT_INTERP. Static helpers require a separate audit.
    """
    import re
    binary, sysroot = Path(binary).absolute(), Path(sysroot).absolute()
    observed = dependency_closure if dependency_closure is not None else _compiler.Closure(sysroot)
    target_libraries = dict(target_libraries or {})
    for name, path in target_libraries.items():
        path = Path(path).absolute()
        if (name not in _compiler.TARGET_LIBRARIES or path.name != name or
                (sysroot/name).exists() or not path.is_file()):
            raise ValueError('invalid explicit target library')
        target_libraries[name] = path
    observed.observe(target_libraries.values())
    observed.observe([binary])
    def run(tool, *args, path=binary):
        return audit_output([str(tool),*args,str(path)],
                            env=_compiler.clean_environment(binary.parent))
    # The loader and every transitive DT_NEEDED file belong to the audit, even
    # when ld -t did not include them. Bound the offline graph, visit cycles once,
    # and retain each original sysroot path for the parent's final readback.
    pending, queued = [(None, binary)], set()
    dependencies, available, required, typed_required, version_contracts = [], {}, [], [], {}
    tls_templates, load_segments, load_pages, load_relro, stack_headers, load_files = [], [], [], [], [], []
    loader_writes, loader_write_backings, load_zero_fills = [], [], []
    loader_mutations = []
    loader_mutation_relros = []
    object_error = None
    function_section_error = None
    function_mapping_error = None
    ifunc_section_error = None
    tls_section_error = None
    tls_mapping_error = None
    tls_storage_error = None
    tls_alignment_error = None
    common_error = None
    symbol_section_error = None
    common_mapping_error = None
    object_section_error = None
    object_mapping_error = None
    def enqueue(name):
        if Path(name).name != name or name in ('.', '..'):
            raise ValueError('OEM dependency missing')
        path = target_libraries.get(name, sysroot/name)
        if not path.is_file():
            raise ValueError('OEM dependency missing')
        if name not in queued:
            if len(queued) >= MAX_RUNTIME_DEPENDENCIES:
                raise ValueError('OEM dependency graph capacity exceeded')
            queued.add(name)
            observed.observe([path])
            pending.append((name, path))
    observed.verify()
    for name, path in pending:
        header, program, dynamic = (run(readelf, option, path=path) for option in ('-h', '-l', '-d'))
        if not re.search(r'Machine:\s+ARM\s*$',header,re.M) or 'ELF32' not in header or 'hard-float ABI' not in header:
            raise ValueError('not ARM hard-float ELF32')
        if 'There is no dynamic section' in dynamic:
            raise ValueError('static helper requires separate audit')
        if name is not None and not re.search(r'Type:\s+DYN\b',header):
            raise ValueError('OEM dependency is not a shared ELF')
        interp = re.findall(r'Requesting program interpreter:\s*([^\]]+)', program)
        if interp and interp != ['/lib/ld-linux-armhf.so.3']:
            raise ValueError('wrong interpreter')
        if name is None:
            # Both -pie executables and -shared adapters are ET_DYN. Their
            # interpreter policy differs: accepting the right loader path on a
            # DSO still violates the adapter's declared output role. Keep this
            # candidate rule separate from OEM dependencies (libc may itself
            # carry an interpreter).
            if not re.search(r'^\s*Type:\s+DYN\b', header, re.M):
                raise ValueError('candidate is not a PIE/shared ELF')
            if shared and (interp or re.search(r'^\s*INTERP\s', program, re.M)):
                raise ValueError('shared candidate has interpreter')
            if not shared and not interp:
                raise ValueError('missing interpreter')
        # Reuse the explicit-input byte gate for every runtime DSO/PIE,
        # including transitive OEM libraries and the loader. readelf's ARM /
        # hard-float labels alone also admit big-endian and contradictory
        # float flags. The target requires little-endian EABI5.
        # This checks the sampled header, not full loader compatibility.
        _compiler.require_arm_link_input(path, shared=True)
        if any(k in dynamic for k in ('(RPATH)', '(RUNPATH)')):
            raise ValueError('runtime search path forbidden')
        edges = re.findall(r'\(NEEDED\).*\[([^\]]+)\]',dynamic)
        if dynamic.count('(NEEDED)') != len(edges):
            raise ValueError('malformed OEM dependency')
        if name is None:
            needed = edges
            interpreter = interp[0] if interp else None
            if not needed:
                raise ValueError('missing OEM dependencies')
        for edge in edges:
            enqueue(edge)
        if interp:
            enqueue('ld-linux-armhf.so.3')
        versions = run(readelf,'--version-info','--wide',path=path)
        if any(tuple(map(int,v.split('.'))) > (2,25) for v in re.findall(r'GLIBC_([0-9.]+)',versions)):
            raise ValueError('GLIBC newer than 2.25')
        # libc and its loader use GLIBC_PRIVATE internally. The candidate must
        # not require that ABI; legitimate internal OEM references are checked
        # against the same observed dependency set below.
        if name is None and 'GLIBC_PRIVATE' in versions:
            raise ValueError('private glibc ABI')
        private_headers = run(objdump, '-p', path=path) if any(tag in dynamic for tag in ('(VERDEF)', '(VERNEED)')) else ''
        records = dynamic_symbols(run(readelf, '--dyn-syms', '--wide', path=path))
        version_contracts[name] = version_contract(versions, dynamic,
            private_headers=private_headers, dynsym_count=len(records)+1,
            include_symbol_indices=True, include_record_metadata=True, include_record_offsets=True)
        sections = run(readelf, '-S', '--wide', path=path)
        try:
            data = read_audit_image(path)
            check_load_headers(data, program)
            check_interpreter_headers(data, program, interp[0] if interp else None)
            check_dynamic_headers(data, program)
            check_tls_headers(data, program)
            checked_sections = check_section_table(data)
            extents = {}
            if any(tag in dynamic for tag in ('(VERDEF)', '(VERNEED)', '(VERSYM)')):
                extents = check_mapping(versions, sections, program, len(data))
            string_extent = check_string_mapping(data, dynamic, sections, program, versions)
            references = []
            raw_version_records = {'definition': [], 'needs': [], 'offsets': {'definition': [], 'needs': []}}
            if extents:
                version_references, raw_version_records = check_record_chains(data, extents,
                    include_records=True, include_record_offsets=True)
                references.extend(version_references)
            dynamic_references = check_dynamic_mapping(data, sections, program)
            references.extend(dynamic_references)
            symbol_references = check_symbol_mapping(data, dynamic, sections, program, len(records)+1,
                                                               records=records)
            references.extend(symbol_references)
            check_tls_symbols(data, records)
            check_string_references(data, string_extent, references)
            sysv_layout = check_sysv_hash(data, dynamic, sections, program, len(records)+1)
            gnu_layout = check_gnu_hash(data, dynamic, sections, program, len(records)+1)
            check_gnu_hash_names(data, gnu_layout, string_extent, symbol_references)
            sysv_owners = check_sysv_hash_names(data, sysv_layout, string_extent, symbol_references)
            check_export_hash_coverage(records, sysv_owners, gnu_layout)
            check_symbol_names(data, string_extent, symbol_references, records)
            check_symbol_versions(data, extents, version_contracts[name]['symbol_indices'])
            check_record_metadata(data, string_extent, raw_version_records,
                                            version_contracts[name]['record_metadata'])
            check_record_offsets(raw_version_records, version_contracts[name]['record_offsets'])
            check_symbol_decorations(data, string_extent, symbol_references, records,
                                               version_contracts[name], raw_version_records)
            check_section_headers(data, sections, checked_sections)
            check_dynamic_tags(data, dynamic)
            check_entry_point(data, program,
                required=(name is None and not shared) or name == 'ld-linux-armhf.so.3')
            check_initializers(data, program)
            check_dynamic_names(data, dynamic, string_extent, dynamic_references)
            check_relocations(data, program, len(records)+1, records,
                                       name == 'ld-linux-armhf.so.3')
            check_resolver_storage(data, program, name == 'ld-linux-armhf.so.3')
            check_ifunc_symbols(data, program, records)
            check_relro_headers(data, program)
            check_phdr_headers(data, program)
            check_startup_images(data, program,
                entry_required=(name is None and not shared) or name == 'ld-linux-armhf.so.3')
            check_load_page_alignment(data)
            check_load_file_pages(data)
            check_load_zero_pages(data)
            check_load_page_permissions(data)
            check_relro_executable_pages(data)
            check_relro_lazy_targets(data, program)
            check_lazy_jump_entries(data, program,
                bootstrap=name == 'ld-linux-armhf.so.3')
            check_relocation_table_writes(data, program, records)
            check_lookup_table_writes(data, program, records, checked_sections)
            check_dynamic_table_writes(data, program, records)
            check_resolver_state_writes(data, program, records)
            check_phdr_table_writes(data, program, records)
            check_relocation_symbol_types(data, program, records)
            check_function_symbols(data, program, records)
            try:
                check_object_symbols(data, program, records)
            except ValueError as error:
                # Keep prior aggregate/provider/disassembly refusals ahead
                # of this new storage gate, without retaining ELF buffers.
                if object_error is None:
                    object_error = str(error)
            try:
                check_common_symbols(data, program, records)
            except ValueError as error:
                # All older graph gates, including OBJECT errors in later
                # dependencies, retain priority over COMMON admission.
                if common_error is None:
                    common_error = str(error)
            try:
                check_symbol_sections(records, checked_sections)
            except ValueError as error:
                # Preserve all previous graph and storage diagnostics, even
                # when an older refusal occurs in a later dependency.
                if symbol_section_error is None:
                    symbol_section_error = str(error)
            try:
                check_common_section_mappings(data, program, records, checked_sections)
            except ValueError as error:
                # Keep only the diagnostic, after every older graph/input gate.
                if common_mapping_error is None:
                    common_mapping_error = str(error)
            try:
                check_object_symbol_sections(records, checked_sections)
            except ValueError as error:
                # All previous graph/storage/input refusals retain priority.
                if object_section_error is None:
                    object_section_error = str(error)
            try:
                check_object_section_mappings(data, program, records, checked_sections)
            except ValueError as error:
                # Preserve every previous graph/storage/input refusal, storing
                # only the first diagnostic rather than retaining ELF buffers.
                if object_mapping_error is None:
                    object_mapping_error = str(error)
            try:
                check_function_symbol_sections(records, checked_sections)
            except ValueError as error:
                # Retain only the first diagnostic until all older graph and
                # input checks have completed; do not keep ELF buffers alive.
                if function_section_error is None:
                    function_section_error = str(error)
            try:
                check_function_section_mappings(data, program, records, checked_sections)
            except ValueError as error:
                # Preserve all older graph/storage and final input refusals;
                # retain only a diagnostic, never a dependency's ELF buffer.
                if function_mapping_error is None:
                    function_mapping_error = str(error)
            try:
                check_ifunc_sections(data, program, records, checked_sections)
            except ValueError as error:
                # Keep only the first diagnostic; every older graph/storage
                # and final input refusal still takes priority.
                if ifunc_section_error is None:
                    ifunc_section_error = str(error)
            try:
                check_tls_symbol_sections(data, records, checked_sections)
            except ValueError as error:
                # Preserve all older graph/storage and final input refusals;
                # do not retain an exception traceback or its ELF buffers.
                if tls_section_error is None:
                    tls_section_error = str(error)
            try:
                check_tls_section_mappings(data, records, checked_sections)
            except ValueError as error:
                # Keep only the first diagnostic; every older graph/storage
                # and final input refusal still takes priority.
                if tls_mapping_error is None:
                    tls_mapping_error = str(error)
            try:
                check_tls_sections(data, checked_sections)
            except ValueError as error:
                # Private TLS has no dynamic-symbol prerequisite. Preserve all
                # older refusals and final input verification; retain no ELF.
                if tls_storage_error is None:
                    tls_storage_error = str(error)
            try:
                check_tls_section_alignments(data, checked_sections)
            except ValueError as error:
                # Keep older graph/storage and final input refusals first;
                # retain only a diagnostic, never the ELF/traceback.
                if tls_alignment_error is None:
                    tls_alignment_error = str(error)
        except ValueError:
            # Preserve the input-change refusal when bytes changed after
            # the tools read them, rather than diagnosing a different ELF.
            observed.verify()
            raise
        for key, kinds in dynamic_exports(records).items():
            available.setdefault(key, set()).update(kinds)
        typed_required.extend((name or 'candidate', row) for row in records if row['section'] == 'UND')
        # Reuse the sampled bytes, never reread a path after the ABI checks.
        # Metadata sums count graph entries; actual loader identity/packing,
        # thread counts, overhead and resident memory still require evidence.
        usage = resource_usage(data, program, records)
        tls_usage = usage['tls_template_usage']
        if tls_usage is not None:
            tls_templates.append(dict(dependency=name,
                sha256=observed.files[observed.bindings[path]], **tls_usage))
        load_segments.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['load_segment_usage']))
        load_pages.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['load_page_usage']))
        load_zero_fills.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['load_zero_fill_usage']))
        load_relro.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['load_relro_usage']))
        stack_headers.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['stack_header_usage']))
        load_files.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['load_file_usage']))
        loader_writes.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['loader_write_usage']))
        loader_write_backings.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['loader_write_backing_usage']))
        loader_mutations.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['loader_mutation_page_usage']))
        loader_mutation_relros.append(dict(dependency=name,
            sha256=observed.files[observed.bindings[path]],
            **usage['loader_mutation_relro_usage']))
        required.extend(run(nm,'-D','--undefined-only',path=path).splitlines())
        if name is not None:
            dependencies.append(dict(name=name, needed=edges,
                interpreter=interp[0] if interp else None,
                sha256=observed.files[observed.bindings[path]], bytes=path.stat().st_size))
    observed.verify()
    version_check = check_providers(version_contracts)
    for line in required:
        parts = line.split()
        if not parts:
            continue
        symbol = parts[-1]
        if 'time64' in symbol or '__isoc23' in symbol:
            raise ValueError('unavailable time/C23 symbol')
        if parts[0] not in ('w','v') and symbol.replace('@@','@') not in available:
            raise ValueError('unresolved OEM symbol')
    unspecified = 0
    for origin, row in typed_required:
        symbol = row['name'].replace('@@', '@')
        if 'time64' in symbol or '__isoc23' in symbol:
            raise ValueError('unavailable time/C23 symbol')
        if row['binding'] not in ('GLOBAL', 'WEAK'):
            raise ValueError('unsupported dynamic reference binding')
        if row['visibility'] != 'DEFAULT' or row['kind'] not in ('NOTYPE', 'FUNC', 'IFUNC', 'OBJECT', 'COMMON', 'TLS'):
            raise ValueError('unsupported dynamic reference metadata')
        kinds = available.get(symbol, set())
        if not kinds:
            if row['binding'] != 'WEAK':
                raise ValueError('unresolved OEM symbol')
            continue
        # A compatible candidate must not conceal an incompatible one: this
        # aggregate audit cannot establish which definition the loader picks.
        if any(not symbol_types_compatible(row['kind'], kind) for kind in kinds):
            raise ValueError('incompatible OEM symbol type: '+origin+': '+symbol+
                             ' requires '+row['kind']+'; candidates '+','.join(sorted(kinds)))
        if row['kind'] == 'NOTYPE' or 'NOTYPE' in kinds:
            unspecified += 1
    disassembly = run(objdump,'-d')
    # Numeric shim functions must never branch back into themselves. This is a
    # conservative check, not proof of arbitrary instruction/control-flow safety.
    current=None
    found=set()
    for line in disassembly.splitlines():
        label=re.match(r'^([0-9a-f]+) <([^>]+)>:',line)
        if label:
            current=label.group(2)
            found.add(current)
        elif current and re.search(r'(strtol|strtoul|sscanf|isoc23)',current):
            branch=re.search(r'\b(?:b|bl|blx)(?:\.w)?\s+[0-9a-f]+ <([^>]+)>',line)
            # Retain the existing conservative long-branch check. Thumb's
            # short b.n also encodes a self-tail-call. Exclude the normal PLT
            # Thumb-to-ARM veneer and function-internal cleanup jumps.
            short_self=(not current.endswith('@plt') and
                re.search(r'\bb\.n\s+[0-9a-f]+ <'+re.escape(current)+r'>',line))
            if (branch and branch.group(1).split('+')[0] == current) or short_self:
                raise ValueError('numeric shim self branch: '+current)
    if require_shims and not {'__isoc23_strtol','__isoc23_strtoll','__isoc23_strtoul','__isoc23_fscanf','__isoc23_sscanf'} <= found:
        raise ValueError('numeric shim disassembly missing')
    observed.verify()
    if object_error is not None:
        raise ValueError(object_error)
    if common_error is not None:
        raise ValueError(common_error)
    if symbol_section_error is not None:
        raise ValueError(symbol_section_error)
    if common_mapping_error is not None:
        raise ValueError(common_mapping_error)
    if object_section_error is not None:
        raise ValueError(object_section_error)
    if object_mapping_error is not None:
        raise ValueError(object_mapping_error)
    if function_section_error is not None:
        raise ValueError(function_section_error)
    if function_mapping_error is not None:
        raise ValueError(function_mapping_error)
    if ifunc_section_error is not None:
        raise ValueError(ifunc_section_error)
    if tls_section_error is not None:
        raise ValueError(tls_section_error)
    if tls_mapping_error is not None:
        raise ValueError(tls_mapping_error)
    if tls_storage_error is not None:
        raise ValueError(tls_storage_error)
    if tls_alignment_error is not None:
        raise ValueError(tls_alignment_error)
    return dict(abi='pass',needed=needed,sha256=digest(binary),arm_load='pending',
                interpreter=interpreter,
                runtime_dependencies=sorted(dependencies, key=lambda row: row['name']),
                loader_mutation_relro_usage=dict(status='incomplete_static_metadata',
                    scope='audited graph entries; combined zero-fill and potential relocation/setup pages intersected with declared RELRO',
                    objects=sorted(loader_mutation_relros, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    **{field+'_sum': sum(row[field] for row in loader_mutation_relros) for field in (
                        'relro_segment_count', 'declared_relro_bytes', 'protection_page_bytes',
                        'combined_page_bytes', 'relro_page_bytes', 'outside_relro_page_bytes',
                        'zero_fill_relro_page_bytes', 'relocation_setup_relro_page_bytes',
                        'shared_relro_page_bytes')},
                    dirty_bytes=None, copy_on_write_bytes=None, resident_bytes=None,
                    exclusions=['actual page size, load bias, mapping identity and loader behavior',
                                'RELRO enforcement and effective permissions do not establish clean or shared startup pages',
                                'actual writes, physical sharing, COW, allocation, page cache and RSS',
                                'resolver/constructor execution, later writes and dlopen',
                                'heap, stacks, per-thread TLS, other processes and complete 128MB budget'],
                    resource_acceptance='pending'),
                loader_mutation_page_usage=dict(status='incomplete_static_metadata',
                    scope='audited graph entries; union of declared LOAD zero-fill and potential relocation/setup pages',
                    objects=sorted(loader_mutations, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    **{field+'_sum': sum(row[field] for row in loader_mutations) for field in (
                        'zero_fill_page_bytes', 'relocation_setup_page_bytes', 'shared_page_bytes',
                        'combined_page_bytes', 'initialized_page_bytes', 'zero_only_page_bytes',
                        'outside_load_page_bytes')},
                    dirty_bytes=None, copy_on_write_bytes=None, resident_bytes=None,
                    exclusions=['actual page size, load bias, mapping identity and loader behavior',
                                'actual writes, physical sharing, COW, allocation, page cache and RSS',
                                'resolver/constructor execution, later writes and dlopen',
                                'heap, stacks, per-thread TLS, other processes and complete 128MB budget'],
                    resource_acceptance='pending'),
                load_zero_fill_usage=dict(status='incomplete_static_metadata',
                    scope='audited graph entries; declared LOAD zero-fill page unions and initialized-page overlap',
                    objects=sorted(load_zero_fills, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    **{field+'_sum': sum(row[field] for row in load_zero_fills) for field in (
                        'zero_fill_segment_count', 'zero_fill_bytes', 'zero_fill_page_bytes',
                        'initialized_overlap_page_bytes', 'zero_only_page_bytes',
                        'segment_zero_fill_page_bytes_sum', 'overlap_page_bytes', 'rounding_bytes')},
                    dirty_bytes=None, copy_on_write_bytes=None, resident_bytes=None,
                    exclusions=['actual page size, load bias, mapping identity and loader zero-fill behavior',
                                'actual writes, anonymous allocation, physical sharing, COW and page cache',
                                'relocation targets may overlap; do not add these independent page budgets',
                                'heap, stacks, per-thread TLS, later dlopen, other processes and complete 128MB budget'],
                    resource_acceptance='pending'),
                loader_write_backing_usage=dict(status='incomplete_static_metadata',
                    scope='audited graph entries; potential write pages intersected with virtual LOAD/RELRO coverage',
                    objects=sorted(loader_write_backings, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    **{field+'_sum': sum(row[field] for row in loader_write_backings) for field in (
                        'target_page_bytes', 'initialized_page_bytes', 'zero_only_page_bytes',
                        'outside_load_page_bytes', 'relro_page_bytes', 'outside_relro_page_bytes')},
                    dirty_bytes=None, copy_on_write_bytes=None, resident_bytes=None,
                    exclusions=['actual page size, load bias, mapping identity and effective permissions',
                                'actual writes, physical sharing, COW, page cache and RELRO enforcement',
                                'resolver/constructor and later program writes or dlopen',
                                'heap, stacks, per-thread TLS, other processes and complete 128MB budget'],
                    resource_acceptance='pending'),
                loader_write_usage=dict(status='incomplete_static_metadata',
                    scope='audited dynamic graph entries; potential loader target byte/page unions, not actual writes or dirty/RSS memory',
                    objects=sorted(loader_writes, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    potential_write_count_sum=sum(row['potential_write_count'] for row in loader_writes),
                    potential_write_bytes_sum=sum(row['potential_write_bytes_sum'] for row in loader_writes),
                    unique_target_bytes_sum=sum(row['unique_target_bytes'] for row in loader_writes),
                    overlap_target_bytes_sum=sum(row['overlap_target_bytes'] for row in loader_writes),
                    target_page_bytes_sum=sum(row['target_page_bytes'] for row in loader_writes),
                    rounding_bytes_sum=sum(row['rounding_bytes'] for row in loader_writes),
                    dirty_bytes=None, resident_bytes=None,
                    exclusions=['actual target page size, load bias and loader identity',
                                'actual relocation dispatch, order, values and symbol selection',
                                'resolver/constructor code and later program writes',
                                'actual lazy/eager binding, physical sharing, copy-on-write and page cache',
                                'heap, stacks, per-thread TLS and later dlopen modules',
                                'other processes and complete 128MB budget'],
                    resource_acceptance='pending'),
                load_file_usage=dict(status='incomplete_static_metadata',
                    scope='audited dynamic graph entries; LOAD file-offset byte/page unions, not allocation or RSS',
                    objects=sorted(load_files, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    elf_file_bytes_sum=sum(row['elf_file_bytes'] for row in load_files),
                    referenced_file_bytes_sum=sum(row['referenced_file_bytes'] for row in load_files),
                    unique_file_bytes_sum=sum(row['unique_file_bytes'] for row in load_files),
                    repeated_file_bytes_sum=sum(row['repeated_file_bytes'] for row in load_files),
                    unreferenced_file_bytes_sum=sum(row['unreferenced_file_bytes'] for row in load_files),
                    file_page_bytes_sum=sum(row['file_page_bytes'] for row in load_files),
                    repeated_file_page_bytes_sum=sum(row['repeated_file_page_bytes'] for row in load_files),
                    rounding_bytes_sum=sum(row['rounding_bytes'] for row in load_files),
                    runtime_allocation_bytes=None, resident_bytes=None,
                    exclusions=['actual target page size, mmap effects and virtual mappings',
                                'filesystem allocation, compression and page-cache residency',
                                'loader identity, cross-object aliases and physical sharing or copy-on-write',
                                'heap, stacks and per-thread TLS', 'later dlopen modules',
                                'other processes and complete 128MB budget'],
                    resource_acceptance='pending'),
                stack_header_usage=dict(status='incomplete_static_metadata',
                    scope='audited dynamic graph entries; raw GNU_STACK requests, not loader decisions or stack allocation',
                    objects=sorted(stack_headers, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    missing_header_objects=sum(row['segment_count'] == 0 for row in stack_headers),
                    multiple_header_objects=sum(row['segment_count'] > 1 for row in stack_headers),
                    executable_request_objects=sum(row['executable_requested'] is True for row in stack_headers),
                    requested_size_bytes_max=max((row['requested_size_bytes_max'] for row in stack_headers
                        if row['requested_size_bytes_max'] is not None), default=None),
                    runtime_stack_count=None, runtime_allocation_bytes=None, resident_bytes=None,
                    exclusions=['loader handling of absent, duplicate or zero-sized declarations',
                                'effective stack permissions and guard pages', 'process limits and thread attributes',
                                'actual main and thread stack allocations and high-water marks',
                                'later dlopen modules', 'other processes and complete 128MB budget'],
                    resource_acceptance='pending'),
                load_relro_usage=dict(status='incomplete_static_metadata',
                    scope='audited dynamic graph entries; 4KiB zero-bias RELRO/LOAD page intersections, not effective permissions or RSS savings',
                    objects=sorted(load_relro, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    declared_bytes_sum=sum(row['declared_bytes'] for row in load_relro),
                    protection_page_bytes_sum=sum(row['protection_page_bytes'] for row in load_relro),
                    load_covered_page_bytes_sum=sum(row['load_covered_page_bytes'] for row in load_relro),
                    writable_covered_page_bytes_sum=sum(row['writable_covered_page_bytes'] for row in load_relro),
                    writable_outside_page_bytes_sum=sum(row['writable_outside_page_bytes'] for row in load_relro),
                    runtime_allocation_bytes=None, resident_bytes=None,
                    exclusions=['actual target page size and load bias', 'mprotect success and effective permissions',
                                'relocation writes and physical sharing or copy-on-write', 'loader identity and packing',
                                'heap, thread stacks and per-thread TLS', 'later dlopen modules', 'other processes'],
                    resource_acceptance='pending'),
                load_page_usage=dict(status='incomplete_static_metadata',
                    scope='audited dynamic graph entries; 4KiB live-byte page coverage, not mmap or RSS',
                    objects=sorted(load_pages, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    memory_page_bytes_sum=sum(row['memory_page_bytes'] for row in load_pages),
                    initialized_page_bytes_sum=sum(row['initialized_page_bytes'] for row in load_pages),
                    zero_only_page_bytes_sum=sum(row['zero_only_page_bytes'] for row in load_pages),
                    writable_page_bytes_sum=sum(row['writable_page_bytes'] for row in load_pages),
                    executable_page_bytes_sum=sum(row['executable_page_bytes'] for row in load_pages),
                    rounding_bytes_sum=sum(row['rounding_bytes'] for row in load_pages),
                    overlap_page_bytes_sum=sum(row['overlap_page_bytes'] for row in load_pages),
                    runtime_allocation_bytes=None, resident_bytes=None,
                    exclusions=['actual target page size and load bias', 'empty LOAD mmap effects and reserved gaps',
                                'effective permissions and RELRO', 'physical sharing and copy-on-write',
                                'loader identity and packing', 'heap and allocator overhead', 'thread stacks',
                                'per-thread TLS allocation', 'later dlopen modules', 'other processes'],
                    resource_acceptance='pending'),
                load_segment_usage=dict(status='incomplete_static_metadata',
                    scope='audited dynamic graph entries; byte extents, not allocated pages or RSS',
                    objects=sorted(load_segments, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    memory_bytes_sum=sum(row['memory_bytes'] for row in load_segments),
                    initialized_bytes_sum=sum(row['initialized_bytes'] for row in load_segments),
                    zero_fill_bytes_sum=sum(row['zero_fill_bytes'] for row in load_segments),
                    writable_memory_bytes_sum=sum(row['writable_memory_bytes'] for row in load_segments),
                    executable_memory_bytes_sum=sum(row['executable_memory_bytes'] for row in load_segments),
                    runtime_allocation_bytes=None, resident_bytes=None,
                    exclusions=['page rounding and mapping gaps', 'physical sharing and copy-on-write',
                                'loader identity and packing', 'heap and allocator overhead', 'thread stacks',
                                'per-thread TLS allocation', 'later dlopen modules', 'other processes'],
                    resource_acceptance='pending'),
                tls_template_usage=dict(status='incomplete_static_metadata',
                    scope='audited dynamic graph entries; not actual TLS allocation or RSS',
                    objects=sorted(tls_templates, key=lambda row: (row['dependency'] is not None, row['dependency'] or '')),
                    template_bytes_sum=sum(row['template_bytes'] for row in tls_templates),
                    initialized_bytes_sum=sum(row['initialized_bytes'] for row in tls_templates),
                    zero_fill_bytes_sum=sum(row['zero_fill_bytes'] for row in tls_templates),
                    thread_count=None, runtime_allocation_bytes=None,
                    exclusions=['loader identity and packing', 'alignment padding', 'TCB/DTV',
                                'allocator overhead', 'later dlopen modules', 'thread count and RSS'],
                    resource_acceptance='pending'),
                symbol_check='aggregate externally visible GLOBAL/WEAK/UNIQUE dynamic definitions; not loader resolution or ARM runtime proof',
                symbol_type_check=dict(scope='explicit dynamic reference/candidate conflicts only; NOTYPE is unspecified, not a type or signature proof',
                    references=len(typed_required), unspecified_references=unspecified),
                version_provider_check=version_check,
                shim_check='conservative direct-branch scan')


def inspect_static(binary, readelf='arm-linux-gnueabihf-readelf', nm='arm-linux-gnueabihf-nm'):
    """Classify static helpers, independently of the OEM dynamic ABI check."""
    import re
    def run(tool, *args):
        return audit_output([str(tool), *args, str(binary)],
                            env=_compiler.clean_environment(binary.parent))
    header, program, dynamic = run(readelf, '-h'), run(readelf, '-l'), run(readelf, '-d')
    if not re.search(r'Machine:\s+ARM\s*$',header,re.M) or 'ELF32' not in header or 'hard-float ABI' not in header or not re.search(r'Type:\s+EXEC\b',header):
        raise ValueError('not ARM static executable')
    if 'INTERP' in program or 'Requesting program interpreter' in program or '(NEEDED)' in dynamic or 'There is no dynamic section' not in dynamic:
        raise ValueError('static helper has dynamic dependencies')
    for line in run(nm, '--undefined-only').splitlines():
        if line.split() and line.split()[0] not in ('w','v'):
            raise ValueError('unresolved static helper symbol')
    return dict(abi='pass-static-structure-only',needed=[],sha256=digest(binary),arm_load='pending',
                runtime_compatibility='pending ARM/kernel load; not OEM dynamic ABI')


def inspect_stat_bridge(binary, objdump='arm-linux-gnueabihf-objdump',
                        readelf='arm-linux-gnueabihf-readelf'):
    """Check final linked wrappers, including static helpers. Never runs ARM.

    This intentionally narrow instruction check is not a general CFG proof.
    Compile-time layout assertions and the OEM burst probe cover other layers.
    """
    import re
    env = _compiler.clean_environment(binary.parent)
    dis = audit_output([str(objdump), '-d', str(binary)], env=env)
    symbols = audit_output([str(readelf), '-Ws', '--wide', str(binary)], env=env)
    pairs = dict(stat='__xstat', fstat='__fxstat', lstat='__lxstat', fstatat='__fxstatat')
    dyn = audit_output([str(readelf), '--dyn-syms', '--wide', str(binary)], env=env)
    if any(re.search(r'\b' + name + r'(?:@\S+)?$', dyn, re.M) for name in pairs):
        raise ValueError('stat bridge must not interpose external DSOs')
    image = read_audit_image(binary)
    sections, _ = check_section_table(image)
    if image[5] != 1:
        raise ValueError('stat bridge requires little-endian instruction bytes')
    for name, target in pairs.items():
        # A linker may put an anonymous Thumb veneer after the last function.
        # Objdump's next display label is not that function's end. Require one
        # real definition and use its complete file-backed FUNC extent instead.
        rows = [line.split() for line in symbols.splitlines()
                if line.split() and line.split()[-1] == name]
        if (len(rows) != 1 or len(rows[0]) != 8 or
                not re.fullmatch(r'[0-9]+:', rows[0][0]) or
                not re.fullmatch(r'[0-9a-fA-F]+', rows[0][1]) or
                not re.fullmatch(r'(?:[0-9]+|0x[0-9a-fA-F]+)', rows[0][2]) or
                rows[0][3] != 'FUNC' or rows[0][4] not in ('LOCAL', 'GLOBAL') or
                rows[0][5] not in ('HIDDEN', 'DEFAULT') or not rows[0][6].isdecimal()):
            raise ValueError('stat bridge unique FUNC definition missing: ' + name)
        row = rows[0]
        value, size = int(row[1], 16), int(row[2], 0 if row[2].startswith('0x') else 10)
        start, section = value & ~1, int(row[6])
        alignment = 2 if value & 1 else 4
        if (not size or start % alignment or size % alignment or
                not 0 < section < len(sections) or start+size > 0x100000000):
            raise ValueError('stat bridge invalid FUNC boundary: ' + name)
        _, kind, flags, address, offset, length, _, _, _, _ = sections[section]
        if (kind != 1 or flags & 6 != 6 or start < address or start+size > address+length):
            raise ValueError('stat bridge FUNC outside executable file section: ' + name)
        file_start = offset+start-address
        cursor, instructions = start, []
        for line in dis.splitlines():
            at = re.match(r'^\s*([0-9a-fA-F]+):', line)
            if not at or not start <= int(at[1], 16) < start+size:
                continue
            instruction = re.fullmatch(r'\s*([0-9a-fA-F]+):\s+'
                r'((?:[0-9a-fA-F]{8}|[0-9a-fA-F]{4})(?:\s+[0-9a-fA-F]{4})?)\s+(\S.*)', line)
            if instruction is None:
                raise ValueError('stat bridge incomplete instruction boundary: ' + name)
            words = instruction[2].split()
            raw = b''.join(int(word, 16).to_bytes(len(word)//2, 'little') for word in words)
            width, at = len(raw), int(instruction[1], 16)
            if (at != cursor or width not in ((2, 4) if value & 1 else (4,)) or
                    at+width > start+size or instruction[3].startswith('.') or
                    image[file_start+at-start:file_start+at-start+width] != raw):
                raise ValueError('stat bridge incomplete instruction byte range: ' + name)
            cursor += width
            instructions.append(instruction[3])
        if cursor != start+size:
            raise ValueError('stat bridge truncated FUNC instruction range: ' + name)
        body = '\n'.join(instructions)
        # r0 holds the ARM EABI version argument. Calls/branches must lead only
        # to the matching non-64 OEM wrapper; this also catches self/PLT loops.
        branches = re.findall(r'\b(?:b[a-z]*)(?:\.w)?\s+[0-9a-f]+ <([^>]+)>', body)
        targets = [s.split('@')[0] for s in branches]
        if targets != [target] or not re.search(r'\bmov(?:s|\.w)?\s+r0, #3\b', body):
            raise ValueError('stat bridge target/version/self-branch mismatch: ' + name)
    return 'pass-final-target-version3-hidden; layout asserted at compile time'


def relink(source_sha, sysroot, components, attempt, expected_sysroot, opus_prefix=None):
    """Only output-isolated existing builds. No device, packaging or strip bypass.
    No processed-mic legacy script call: it writes to protected source/build.
    """
    if not components or len(set(components)) != len(components) or any(c not in ADAPTERS for c in components):
        raise ValueError('component needs isolated build adapter')
    _sysroot.require_expected_pin(expected_sysroot)
    report=preflight(source_sha,sysroot,components,attempt,opus_prefix)
    if report['sysroot_sha256'] != expected_sysroot:
        raise ValueError('OEM content pin mismatch')
    # Missing implementation cannot be cleared by a caller-provided content pin
    # or a successful legacy link. Keep a verified-input preflight distinct from
    # a final rev13 relink. Tests mocking preflight must declare their own scope.
    if report.get('relink_implementation_pending', ['unqualified preflight']):
        raise ValueError('OEM revision 13 relink implementation pending')
    _sysroot.verify_unchanged(sysroot, report['sysroot_manifest'])
    root=Path(__file__).resolve().parents[1]
    repo=root.parents[1]
    # Pin all declared source paths for the selected batch before the first
    # component can consume or change them. Per-component discovery is too
    # late for later components, and tracked-byte hashes alone miss untracked
    # inputs and same-byte alias retargets. Dependency discovery below extends
    # this sampled evidence to the selected batch; it is not atomic isolation.
    batch_sources = _compiler.Closure(root)
    batch_sources.observe(root/name for component in components for name in ADAPTERS[component][2])
    tracked=git_output(['git','-C',str(repo),'ls-files','-z']).decode('utf-8').split('\0')
    inputs={p:digest(repo/p) for p in tracked if p and (repo/p).is_file()}
    # Verify the pinned directory really supplies ARM hard-float glibc 2.25.
    import re
    audit_env=_compiler.clean_environment(attempt.resolve())
    readelf=tool_path('arm-linux-gnueabihf-readelf')
    libc_header=audit_output([str(readelf),'-h',str(sysroot/'libc.so.6')],env=audit_env)
    libc_versions=audit_output([str(readelf),'--version-info',str(sysroot/'libc.so.6')],env=audit_env)
    versions={tuple(map(int,v.split('.'))) for v in re.findall(r'GLIBC_([0-9.]+)',libc_versions)}
    if not re.search(r'Machine:\s+ARM\s*$',libc_header,re.M) or 'hard-float ABI' not in libc_header or not versions or max(versions)!=(2,25):
        raise ValueError('pinned libc is not OEM ARM glibc 2.25')
    cc=tool_path('arm-linux-gnueabihf-gcc')
    tool_paths=[tool_path(n) for n in report['tools']]
    outputs=[]
    closures=[batch_sources]
    discoveries={}
    # Discover the selected batch before any source compilation, using the
    # actual adapter path so per-unit flags/header/tool policies cannot drift.
    # Keep discovery directories separate from later object/output directories.
    discovery_root = attempt.resolve()/'dependency-discovery'
    discovery_root.mkdir()
    def verify_batch():
        for observed in closures:
            observed.verify()
    for component in components:
        verify_batch()
        _sysroot.verify_unchanged(sysroot, report['sysroot_manifest'])
        discovery = _compiler.discover_component(component, discovery_root,
            sysroot.absolute(), cc, tool_paths, opus_prefix)
        discoveries[component] = discovery
        closures.append(discovery)
        verify_batch()
    for component in components:
        verify_batch()
        _sysroot.verify_unchanged(sysroot, report['sysroot_manifest'])
        output,closure,details=compile_component(component,attempt.resolve(),sysroot.absolute(),cc,tool_paths,
            opus_prefix, discovery=discoveries[component])
        closures.append(closure)
        closure.verify()
        verify_batch()
        linkage=details['linkage']
        audit_tools=dict(readelf=readelf,nm=tool_path('arm-linux-gnueabihf-nm'))
        if linkage == 'static':
            audit = inspect_static(output, **audit_tools)
        else:
            runtime_closure = _compiler.Closure(sysroot)
            closures.append(runtime_closure)
            audit = inspect_elf(output,sysroot,**audit_tools,objdump=tool_path('arm-linux-gnueabihf-objdump'),
                shared=linkage=='shared',require_shims=component in ('webd','transport-adapter','phone-worker','dialogue-core'),
                dependency_closure=runtime_closure,
                target_libraries=_compiler.target_library_paths(component, opus_prefix))
        if 'hooks/robust/stat225_shim.c' in ADAPTERS[component][2]:
            audit['stat_bridge_check'] = inspect_stat_bridge(output,
                objdump=tool_path('arm-linux-gnueabihf-objdump'), readelf=readelf)
        closure.verify()
        verify_batch()
        if audit['sha256'] != digest(output):
            raise ValueError('ABI audit output changed')
        outputs.append(dict(name=component,output=str(output.relative_to(attempt.resolve())),**details,**audit))
    # Reject changing sources or OEM inputs during the build. Tracked hashes
    # identify observed tree bytes; untracked dependency closure remains a gate.
    if any(not (repo/p).is_file() or digest(repo/p)!=sha for p,sha in inputs.items()):
        raise ValueError('source changed during build')
    _sysroot.verify_unchanged(sysroot, report['sysroot_manifest'])
    for closure in closures:
        closure.verify()
    if any(digest(tool_path(n))!=r['sha256'] for n,r in report['tools'].items()):
        raise ValueError('build tool changed')
    _sysroot.verify_unchanged(sysroot, report['sysroot_manifest'])
    report.update(stage='relinked_abi_checked_not_arm_loaded',components=outputs,source_files=inputs)
    (attempt/'relink.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


# Frozen B ELF audit implementation (60c14ee6), co-located for assigned-file scope.
"""Offline GNU version-table checks. No ELF loading or symbol binding claims."""
import re
import struct
from bisect import bisect_right
from pathlib import Path


def _program_records(program_headers, kind):
    """Read full records of one segment type from the existing readelf view."""
    for line in program_headers.splitlines():
        if not re.match(r'^\s*'+kind+r'\b', line):
            continue
        row = re.fullmatch(r'\s*'+kind+r'\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+'
            r'(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+'
            r'([RWE ]+)\s+(0x[0-9a-fA-F]+)\s*', line)
        if row is None:
            raise ValueError('malformed version '+kind+' metadata')
        offset, address, physical, files, memory = (int(row[n], 16) for n in range(1, 6))
        flags, alignment = row[6].replace(' ', ''), int(row[7], 16)
        yield offset, address, physical, files, memory, flags, alignment


def _load_records(program_headers):
    return _program_records(program_headers, 'LOAD')


def _loads(program_headers, file_size):
    """Read bounded, ordered, disjoint ELF32 LOAD memory spans.

    Table-local checks alone miss conflicting mappings outside those tables,
    including pure BSS. Refuse such layouts rather than choosing which segment
    would win. Byte spans may touch and file pages may overlap; this is not a
    page mapping simulation or proof of target loader compatibility.
    """
    if type(file_size) is not int or not 0 < file_size <= 0xffffffff:
        raise ValueError('version mapping requires ELF32 file size')
    loads = []
    for offset, address, physical, files, memory, flags, alignment in _load_records(program_headers):
        if (max(offset, address, physical, files, memory, alignment) > 0xffffffff or
                files > memory or offset + files > file_size or address + memory > 0x100000000 or
                len(set(flags)) != len(flags) or
                (alignment > 1 and (alignment & (alignment - 1) or
                                    address % alignment != offset % alignment))):
            raise ValueError('invalid version LOAD bounds or alignment')
        loads.append((offset, address, files, memory, flags))
    if not loads:
        raise ValueError('version LOAD metadata missing')
    memory_end = 0
    for index, (_, address, _, memory, _) in enumerate(loads):
        if index and address < loads[index - 1][1]:
            raise ValueError('unordered version LOAD memory spans')
        if memory:
            if address < memory_end:
                raise ValueError('overlapping version LOAD memory spans')
            memory_end = address + memory
    return loads


def _raw_program_headers(data):
    """Decode only a complete, conventional ELF32 program header table."""
    if (len(data) < 52 or data[:5] != b'\x7fELF\x01' or data[5] not in (1, 2)):
        raise ValueError('LOAD headers require ELF32 byte order and header')
    order = '<' if data[5] == 1 else '>'
    offset = struct.unpack_from(order+'I', data, 28)[0]
    stride, count = struct.unpack_from(order+'HH', data, 42)
    if (offset < 52 or stride != 32 or not 0 < count < 0xffff or
            offset+stride*count > len(data)):
        raise ValueError('invalid ELF32 program header table bounds, stride or count')
    return list(struct.iter_unpack(order+'8I', data[offset:offset+stride*count]))


def _tool_program_headers(program_headers, kind):
    records = []
    for a, b, c, d, e, flags, align in _program_records(program_headers, kind):
        if len(set(flags)) != len(flags):
            raise ValueError('invalid '+kind+' program header flags')
        records.append((a, b, c, d, e, sum({'R': 4, 'W': 2, 'E': 1}[flag] for flag in flags), align))
    return records


def check_load_headers(data, program_headers):
    """Bind every observed LOAD, in order, to the bounded raw ELF32 table.

    Some readelf versions tolerate e_phentsize larger than the target ABI's
    32 bytes and still print conventional rows. Do not certify that view alone.
    Extended counts, page mapping and actual target loading remain separate.
    """
    records = _raw_program_headers(data)
    # Reuse the original bounds/order/overlap policy and the same text parser.
    _loads(program_headers, len(data))
    raw = [record[1:] for record in records if record[0] == 1]
    tool = _tool_program_headers(program_headers, 'LOAD')
    if raw != tool:
        raise ValueError('LOAD raw/tool program header mismatch')


def check_interpreter_headers(data, program_headers, interpreter):
    """Bind optional PT_INTERP and its bounded path to the audited tool view.

    readelf prints up to the first NUL, concealing a non-NUL final segment byte.
    Require in-file bytes and a final NUL as well as the same first path. NUL
    padding is allowed; this does not emulate page mapping or execute a loader.
    The caller retains the fixed path and candidate shared/executable policy.
    """
    raw = [record[1:] for record in _raw_program_headers(data) if record[0] == 3]
    tool = _tool_program_headers(program_headers, 'INTERP')
    if raw != tool:
        raise ValueError('INTERP raw/tool program header mismatch')
    if len(raw) != (0 if interpreter is None else 1):
        raise ValueError('missing or duplicate INTERP program header')
    if not raw:
        return
    offset, _, _, size, _, _, _ = raw[0]
    if size < 2 or offset+size > len(data):
        raise ValueError('invalid INTERP file bounds')
    payload = data[offset:offset+size]
    if payload[-1] != 0:
        raise ValueError('INTERP segment lacks final NUL')
    if payload.split(b'\0', 1)[0] != interpreter.encode('utf-8'):
        raise ValueError('INTERP raw/tool path mismatch')


def check_dynamic_headers(data, program_headers):
    """Bind the single audited PT_DYNAMIC to every raw program-header word.

    readelf omits unknown permission bits from its R/W/E display. Matching the
    section to that display alone cannot certify the actual segment flags or
    a stale tool view. Table mapping and tag semantics remain separate checks.
    """
    raw = [record[1:] for record in _raw_program_headers(data) if record[0] == 2]
    tool = _tool_program_headers(program_headers, 'DYNAMIC')
    if raw != tool:
        raise ValueError('DYNAMIC raw/tool program header mismatch')
    if len(raw) != 1:
        raise ValueError('missing or duplicate dynamic program header')


def check_tls_headers(data, program_headers):
    """Bind optional PT_TLS to raw bytes and bound its initialization image.

    TLS p_memsz describes a per-thread allocation, not a LOAD memory extent.
    Only the nonempty p_filesz template must be readable mapped file data.
    This does not size the aggregate TLS budget, resolve TLS relocations or
    establish target thread-pointer/loader behavior. No TLS bytes are copied.
    """
    raw = [record[1:] for record in _raw_program_headers(data) if record[0] == 7]
    if raw != _tool_program_headers(program_headers, 'TLS'):
        raise ValueError('TLS raw/tool program header mismatch')
    if len(raw) > 1:
        raise ValueError('duplicate TLS program header')
    if not raw:
        return
    offset, address, _, files, memory, _, alignment = raw[0]
    if (files > memory or (alignment > 1 and
            (alignment & (alignment-1) or address % alignment != offset % alignment))):
        raise ValueError('invalid TLS size or alignment')
    if files:
        if offset+files > len(data) or address+files > 0x100000000:
            raise ValueError('invalid TLS initialization image bounds')
        _file_mapping(_loads(program_headers, len(data)), address, offset, files,
                      'TLS initialization image')


class _ResourceUsage:
    """One object's ephemeral inventory inputs; never shared with admission.

    Created only by resource_usage from the same sampled bytes as the audit.
    Lazily retain one header decode and one sorted write-span walk. The object
    cannot escape in a report, cross an ELF boundary or cache mutable paths.
    """
    def __init__(self, data, program_headers, records):
        self.data, self.program_headers, self.records = data, program_headers, records
        self.headers = _raw_program_headers(data)
        self._writes = self._mutations = None

    def writes(self):
        if self._writes is None:
            values = dict(_dynamic_entries(self.data, headers=self.headers))
            self._writes = sorted((address, address+width)
                for address, width in _loader_write_spans(self.data, self.program_headers,
                    self.records, values, _write_tables(values)) if width)
        return self._writes

    def mutations(self):
        if self._mutations is None:
            targets = _merge_intervals((first & ~0xfff, (last+0xfff) & ~0xfff)
                                      for first, last in self.writes())
            zero = _merge_intervals(((address+files) & ~0xfff, (address+memory+0xfff) & ~0xfff)
                for kind, _, address, _, files, memory, _, _ in self.headers if kind == 1 and memory > files)
            self._mutations = (self.headers, zero, targets, _merge_intervals(sorted([*zero, *targets])))
        return self._mutations


def resource_usage(data, program_headers, records):
    """Collect existing inventories with per-object bounded scratch reuse.

    This is not a validator. Call at the original inventory point after the
    object's admission; all graph/final-input gates still precede publication.
    Preserve report values and inventory order, including optional TLS. No new
    reads, subprocesses or target execution; O(P+R) retained scratch, independent
    of target addresses, sizes and page counts. Scratch dies before the next
    graph object and is never retained in the returned scalar/list reports.
    """
    usage = _ResourceUsage(data, program_headers, records)
    result = {}
    for name in ('tls_template_usage', 'load_segment_usage', 'load_page_usage',
                 'load_zero_fill_usage', 'load_relro_usage', 'stack_header_usage', 'load_file_usage'):
        result[name] = globals()[name](data, _usage=usage)
    for name in ('loader_write_usage', 'loader_write_backing_usage',
                 'loader_mutation_page_usage', 'loader_mutation_relro_usage'):
        result[name] = globals()[name](data, program_headers, records, _usage=usage)
    return result


def load_segment_usage(data, *, _usage=None):
    """Count validated PT_LOAD byte extents, without simulating mmap or RSS.

    Call after raw/tool LOAD admission (ordered, disjoint memory extents).
    Count BSS as memory-files, not as file bytes. Empty segments count as
    headers but do not expand the address envelope. Writable/executable are
    independent subsets and must not be added together. The envelope includes
    gaps; it is not allocated memory. No page rounding, physical sharing,
    loader identity, heap, stacks or per-thread TLS allocation is inferred.
    O(P) time/space for one header decode; never allocate by a target extent.
    """
    count = files = memory = writable = executable = 0
    first = end = None
    for kind, _, address, _, size, extent, flags, _ in (_raw_program_headers(data) if _usage is None else _usage.headers):
        if kind != 1:
            continue
        count += 1
        files += size
        memory += extent
        writable += extent if flags & 2 else 0
        executable += extent if flags & 1 else 0
        if extent:
            first = address if first is None else min(first, address)
            end = address+extent if end is None else max(end, address+extent)
    span = 0 if first is None else end-first
    return dict(segment_count=count, initialized_bytes=files,
                zero_fill_bytes=memory-files, memory_bytes=memory,
                writable_memory_bytes=writable, executable_memory_bytes=executable,
                virtual_span_bytes=span, unmapped_gap_bytes=span-memory)


def load_page_usage(data, *, _usage=None):
    """Count 4KiB pages intersecting validated, ordered LOAD live bytes.

    This is static virtual coverage using the existing admission policy's
    page size, not mmap calls, effective permissions, allocation or RSS.
    Empty LOADs contribute no live bytes, even when unaligned. Merge touching
    or overlapping rounded spans arithmetically; never enumerate pages or
    allocate by an address/size. Permission subsets are independent declared
    flags, before RELRO/mprotect. O(P) time/space for one header decode.
    """
    ends = [0, 0, 0, 0]
    totals = [0, 0, 0, 0]
    segment_sum = memory = 0
    first = last = None

    def add(index, address, size):
        if size:
            start, end = address & ~0xfff, (address+size+0xfff) & ~0xfff
            totals[index] += max(0, end-max(start, ends[index]))
            ends[index] = max(ends[index], end)

    for kind, _, address, _, files, extent, flags, _ in (_raw_program_headers(data) if _usage is None else _usage.headers):
        if kind != 1 or not extent:
            continue
        start, end = address & ~0xfff, (address+extent+0xfff) & ~0xfff
        first = start if first is None else first
        last = end if last is None else max(last, end)
        segment_sum += end-start
        memory += extent
        add(0, address, extent)
        add(1, address, files)
        if flags & 2:
            add(2, address, extent)
        if flags & 1:
            add(3, address, extent)
    span = 0 if first is None else last-first
    return dict(page_size_bytes=4096, memory_page_bytes=totals[0],
                initialized_page_bytes=totals[1], zero_only_page_bytes=totals[0]-totals[1],
                writable_page_bytes=totals[2], executable_page_bytes=totals[3],
                segment_page_bytes_sum=segment_sum, overlap_page_bytes=segment_sum-totals[0],
                rounding_bytes=totals[0]-memory, virtual_span_page_bytes=span,
                unmapped_gap_page_bytes=span-totals[0])


def load_zero_fill_usage(data, *, _usage=None):
    """Inventory declared LOAD zero-fill ranges, including shared file pages.

    Call after original raw/tool LOAD admission (ordered, disjoint live byte
    extents). Zero-only pages in load_page_usage omit the boundary page when
    BSS and initialized data share it. Project each [vaddr+filesz, vaddr+memsz)
    range instead, then intersect its union with ALL initialized LOAD pages,
    including another segment's shared boundary page. Empty/no-BSS segments
    contribute no zero-fill range. This is metadata coverage, not evidence
    of memset, anonymous allocation, physical sharing, COW or resident pages.
    O(P) time/space, one header decode; never enumerate bytes/pages or allocate
    by an address or target extent. No new file reads or admission decisions.
    """
    zero, initialized = [], []
    count = size = segment_pages = 0

    def add(spans, address, extent):
        if not extent:
            return
        first, last = address & ~0xfff, (address+extent+0xfff) & ~0xfff
        if spans and first <= spans[-1][1]:
            spans[-1] = (spans[-1][0], max(last, spans[-1][1]))
        else:
            spans.append((first, last))

    for kind, _, address, _, files, memory, _, _ in (_raw_program_headers(data) if _usage is None else _usage.headers):
        if kind != 1:
            continue
        add(initialized, address, files)
        extent = memory-files
        if extent:
            count += 1
            size += extent
            segment_pages += ((address+memory+0xfff) & ~0xfff)-((address+files) & ~0xfff)
            add(zero, address+files, extent)
    total = sum(last-first for first, last in zero)
    i = j = overlap = 0
    while i < len(zero) and j < len(initialized):
        first, last = zero[i]
        a, b = initialized[j]
        overlap += max(0, min(last, b)-max(first, a))
        if last <= b:
            i += 1
        else:
            j += 1
    return dict(page_size_bytes=4096, zero_fill_segment_count=count,
                zero_fill_bytes=size, zero_fill_page_bytes=total,
                initialized_overlap_page_bytes=overlap,
                zero_only_page_bytes=total-overlap,
                segment_zero_fill_page_bytes_sum=segment_pages,
                overlap_page_bytes=segment_pages-total, rounding_bytes=total-size)


def load_relro_usage(data, *, _usage=None):
    """Intersect validated LOAD page coverage with the 4KiB RELRO projection.

    Call after all original LOAD/RELRO admission. Use the same zero-bias
    assumption and floor BOTH RELRO endpoints as the existing RELRO gates.
    Rounded LOAD live-byte pages are unions, not sums of shared boundary
    pages. Empty LOADs and zero-sized RELRO add no coverage. Counts describe
    metadata intersections, not effective permissions, allocation, dirty/COW
    pages or RSS savings. O(P) time/space for one header decode, with constant
    union state; never enumerate pages or allocate by an address or extent.
    """
    records = _raw_program_headers(data) if _usage is None else _usage.headers
    region = next((row for row in records if row[0] == 0x6474e552), None)
    size = region[5] if region is not None else 0
    start = region[2] & ~0xfff if size else 0
    end = (region[2]+size) & ~0xfff if size else 0
    ends, totals = [0, 0, 0], [0, 0, 0]

    def add(index, first, last):
        if last > first:
            totals[index] += max(0, last-max(first, ends[index]))
            ends[index] = max(ends[index], last)

    for kind, _, address, _, _, memory, flags, _ in records:
        if kind != 1 or not memory:
            continue
        first, last = address & ~0xfff, (address+memory+0xfff) & ~0xfff
        add(0, max(first, start), min(last, end))
        if flags & 2:
            add(1, first, last)
            add(2, max(first, start), min(last, end))
    return dict(page_size_bytes=4096, relro_segment_count=int(region is not None),
                declared_bytes=size, protection_page_bytes=end-start,
                load_covered_page_bytes=totals[0], writable_covered_page_bytes=totals[2],
                writable_outside_page_bytes=totals[1]-totals[2])


def load_file_usage(data, *, _usage=None):
    """Count file-offset unions referenced by validated LOAD initializers.

    Virtual address order need not be file-offset order. Sort nonempty file
    intervals, then merge byte and 4KiB file-page coverage independently.
    Count a byte/page once even when referenced by multiple virtual mappings.
    Empty and BSS-only LOADs do not reference file bytes. Rounding may extend
    beyond EOF; it is coverage of file-page indices, not disk allocation,
    page-cache residency, virtual coverage or physical sharing. The caller
    has already admitted every raw/tool LOAD and its file bounds.
    O(P log P) time/O(P) space; never enumerate bytes/pages or allocate by size.
    """
    spans = sorted((row[1], row[1]+row[4])
                   for row in (_raw_program_headers(data) if _usage is None else _usage.headers) if row[0] == 1 and row[4])
    byte_end = page_end = unique = pages = referenced = segment_pages = 0
    for start, end in spans:
        unique += max(0, end-max(start, byte_end))
        byte_end = max(byte_end, end)
        first, last = start & ~0xfff, (end+0xfff) & ~0xfff
        pages += max(0, last-max(first, page_end))
        page_end = max(page_end, last)
        referenced += end-start
        segment_pages += last-first
    return dict(page_size_bytes=4096, elf_file_bytes=len(data),
                initialized_segment_count=len(spans), referenced_file_bytes=referenced,
                unique_file_bytes=unique, repeated_file_bytes=referenced-unique,
                unreferenced_file_bytes=len(data)-unique, file_page_bytes=pages,
                segment_file_page_bytes_sum=segment_pages,
                repeated_file_page_bytes=segment_pages-pages,
                rounding_bytes=pages-unique)


def stack_header_usage(data, *, _usage=None):
    """Inventory GNU_STACK requests from the already admitted raw ELF table.

    Unlike LOAD/TLS, these declarations do not describe a mapped image.
    Preserve every header, including duplicates, zero sizes, unknown flags
    and raw alignments; do not invent a loader choice or an admission rule.
    An absent header is unknown, while a zero request supplies no positive
    stack budget. Requests are not additive across DSOs or thread counts.
    O(P) time/space for one header decode, never allocate by a request size.
    """
    declarations = [dict(requested_size_bytes=row[5], flags=row[6],
                         alignment_bytes=row[7])
                    for row in (_raw_program_headers(data) if _usage is None else _usage.headers) if row[0] == 0x6474e551]
    return dict(segment_count=len(declarations), declarations=declarations,
                requested_size_bytes_max=max((row['requested_size_bytes'] for row in declarations), default=None),
                executable_requested=any(row['flags'] & 1 for row in declarations) if declarations else None)


def tls_template_usage(data, *, _usage=None):
    """Describe a previously validated PT_TLS, without allocating its image.

    Call only after raw/tool PT_TLS and section admission. p_memsz includes
    both the initialized prefix and zero fill; p_align is an allocation
    constraint, not allocated padding. Preserve the first-byte residue.
    This is one graph entry's metadata, not loader identity, TLS packing,
    thread count, TCB/DTV, allocator overhead or actual resident memory.
    No template-sized buffers, file reads, tools or target execution.
    """
    headers = [row for row in (_raw_program_headers(data) if _usage is None else _usage.headers) if row[0] == 7]
    if not headers:
        return None
    if len(headers) != 1:
        raise ValueError('TLS usage requires one TLS program header')
    _, _, address, _, files, memory, _, alignment = headers[0]
    if files > memory or (alignment > 1 and alignment & (alignment-1)):
        raise ValueError('TLS usage requires validated size and alignment')
    alignment = max(1, alignment)
    return dict(initialized_bytes=files, zero_fill_bytes=memory-files,
                template_bytes=memory, alignment_bytes=alignment,
                first_byte_offset=address % alignment)


def check_tls_symbols(data, records):
    """Bound defined TLS offsets by this object's per-thread allocation.

    Call after raw/tool symbol correspondence and PT_TLS validation. STT_TLS
    values are block offsets, not virtual addresses or template-file offsets.
    Undefined references belong to their provider and need no local PT_TLS.
    Zero/unknown sizes still require an offset at or inside the block boundary.
    This is an extent check, not TLS section, relocation or loader emulation.
    """
    tls = [row for row in _raw_program_headers(data) if row[0] == 7]
    for row in records:
        if row['kind'] != 'TLS' or row['section'] == 'UND':
            continue
        if len(tls) != 1:
            raise ValueError('defined TLS symbol requires one TLS program header: '+row['name'])
        memory = tls[0][5]
        offset, size = row['value'], row['size']
        if offset > memory or size > memory-offset:
            raise ValueError('TLS symbol exceeds per-thread allocation: '+row['name'])


def check_tls_symbol_sections(data, records, checked_table):
    """Bind ordinary TLS definitions to the section named by st_shndx.

    Run after raw/tool correspondence, PT_TLS, block extent and index checks.
    In an executable/DSO, st_value is an offset from the TLS image base, not
    a virtual address. Compare it with sh_addr - PT_TLS.p_vaddr; do not apply
    ordinary LOAD coverage to per-thread zero fill. Require allocated TLS
    storage and full symbol containment; zero/unknown size permits endpoints.
    Special indices keep prior policies. This O(P+S)-time/O(P)-space check
    decodes headers once, reads no files, allocates no template-sized buffer,
    and establishes no complete section/template mapping, actual allocation,
    relocations, contents, thread-pointer behavior, resource budget or loading.
    """
    table, tls = checked_table[0], None
    for record in records:
        index = record['section']
        if (record['kind'] != 'TLS' or not index.isdecimal() or
                not 0 < int(index) < min(0xff00, len(table))):
            continue
        section = table[int(index)]
        if section[2] & 0x402 != 0x402:
            raise ValueError('defined TLS symbol section is not allocated TLS storage')
        if tls is None:
            tls = [row for row in _raw_program_headers(data) if row[0] == 7]
            if len(tls) != 1:
                raise ValueError('defined TLS symbol section requires one TLS program header')
        start, size = section[3] - tls[0][2], section[5]
        value, length = record['value'], record['size']
        if not start <= value <= start+size or length > start+size-value:
            raise ValueError('defined TLS symbol outside indexed section')


def check_tls_section_mappings(data, records, checked_table):
    """Check complete indexed TLS sections against their per-thread template.

    Call after symbol ownership, raw/tool headers and initialization-image
    LOAD validation. Nonempty file sections must occupy the matching bytes
    of PT_TLS.p_filesz, not just some valid LOAD. NOBITS sections need no LOAD
    or file bytes, but must lie in the template's zero-fill suffix. All full
    section extents must fit p_memsz; empty sections permit either endpoint
    without using their conceptual file offset. Special indices keep prior
    policies. Decode headers once and visit each referenced section once:
    O(P+S) time/O(P+C) storage, C distinct referenced sections. No allocation
    depends on a TLS address/extent. This proves no contents, relocation,
    actual TLS allocation, thread-pointer behavior, budget or ARM loading.
    """
    table, tls, seen = checked_table[0], None, set()
    for record in records:
        index = record['section']
        if (record['kind'] != 'TLS' or not index.isdecimal() or
                not 0 < int(index) < min(0xff00, len(table))):
            continue
        index = int(index)
        if index in seen:
            continue
        seen.add(index)
        if tls is None:
            headers = [row for row in _raw_program_headers(data) if row[0] == 7]
            if len(headers) != 1:
                raise ValueError('defined TLS section mapping requires one TLS program header')
            tls = headers[0]
        _check_tls_section_template(table[index], tls,
                                    'defined TLS symbol section', 'defined TLS NOBITS section')


def _check_tls_section_template(section, tls, label, zero_label):
    _, kind, _, address, offset, size, _, _, _, _ = section
    start, files, memory = address-tls[2], tls[4], tls[5]
    if start < 0 or start > memory or size > memory-start:
        raise ValueError(label+' outside TLS template memory')
    if size:
        if kind == 8:
            if start < files:
                raise ValueError(zero_label+' overlaps initialization image')
        elif start+size > files or offset != tls[1]+start:
            raise ValueError(label+' initialization file mapping mismatch')


def check_tls_sections(data, checked_table):
    """Validate all SHF_TLS sections, including private/unused TLS storage.

    Dynamic symbols need not describe local TLS. Reuse the checked raw section
    table, requiring allocated PROGBITS/NOBITS storage and the same complete
    PT_TLS template mapping as indexed dynamic definitions. Names, exports and
    relocation reachability do not exempt a section. No converse requirement
    infers sections from a PT_TLS header. Empty sections retain the established
    endpoint policy. Decode headers once, only if TLS sections exist: O(H+P)
    time/O(P) extra storage, H section headers, P program headers. No buffers
    scale with virtual addresses or template sizes; no new file/tool calls.
    This is structural admission, not TLS contents, runtime allocation,
    relocation, thread-pointer, resource-budget or ARM execution evidence.
    """
    tls = None
    for section in checked_table[0]:
        if not section[2] & 0x400:
            continue
        if not section[2] & 2 or section[1] not in (1, 8):
            raise ValueError('TLS section requires allocated PROGBITS or NOBITS storage')
        if tls is None:
            headers = [row for row in _raw_program_headers(data) if row[0] == 7]
            if len(headers) != 1:
                raise ValueError('TLS sections require one TLS program header')
            tls = headers[0]
        _check_tls_section_template(section, tls, 'TLS section', 'TLS NOBITS section')


def check_tls_section_alignments(data, checked_table):
    """Require the TLS template to provide each nonempty section's alignment.

    Run after raw section, PT_TLS and complete section/template checks. Both
    alignments already have power-of-two validation; zero/one mean no extra
    constraint. A correctly aligned sh_addr alone does not ensure per-thread
    copies satisfy sh_addralign when p_align is smaller. Do not demand a zero
    template address residue: the loader may preserve its first-byte offset.
    Empty sections occupy no storage and impose no allocation constraint.
    O(H+P) time/O(P) extra storage, one header decode only when required, with
    no allocation based on an address/alignment, new tool or target execution.
    This is metadata admission, not proof of allocator/loader TLS behavior.
    """
    alignment = None
    for section in checked_table[0]:
        if not section[2] & 0x400 or not section[5] or section[8] <= 1:
            continue
        if alignment is None:
            headers = [row for row in _raw_program_headers(data) if row[0] == 7]
            if len(headers) != 1:
                raise ValueError('TLS section alignment requires one TLS program header')
            alignment = max(1, headers[0][7])
        if section[8] > alignment:
            raise ValueError('TLS template alignment is smaller than section alignment')


def check_ifunc_symbols(data, program_headers, records):
    """Bound every defined dynamic IFUNC resolver, without resolving symbols.

    Call after raw/tool DYNSYM correspondence and the original relocation
    checks. A definition can be selected by another object or later lookup;
    local relocation reachability is not evidence that it is harmless. This
    conservative admission policy checks even hidden/unused definitions, but
    leaves undefined references to the existing provider checks. st_size is
    not the minimum instruction size or the eventual implementation size.
    ARM/Thumb alignment and a minimum instruction in one executable LOAD's
    file image are required. This conservatively refuses zero-filled or partly
    initialized entries; runtime-generated code is not inferred. No load bias,
    instruction validity, symbol binding,
    resolver dependencies/returns or ARM execution is established.
    """
    _check_defined_code_symbols(data, program_headers, records, 'IFUNC', 'IFUNC resolver')


def check_function_symbols(data, program_headers, records):
    """Bound ordinary image-defined dynamic function entries without calling them.

    Like IFUNC resolvers, section-defined FUNC entries must have ARM/Thumb
    alignment and one complete minimum instruction in an executable LOAD file
    image. Check hidden/unused definitions too: absence of a local relocation
    does not prevent another object or dlsym from selecting the definition.
    Undefined references and special section indices (ABS/COM/reserved) are
    not local image definitions and are outside this gate, as are NOTYPE,
    TLS and the separately checked IFUNC symbols. st_size does not establish
    instruction length. This proves no instruction contents, complete body,
    symbol selection, load bias, runtime initialization or actual execution.
    """
    _check_defined_code_symbols(data, program_headers, records, 'FUNC', 'function entry',
                                indexed_only=True)


def check_object_symbols(data, program_headers, records):
    """Bound section-defined dynamic data objects by LOAD memory coverage.

    st_value is a virtual address and a nonzero st_size describes storage.
    BSS and adjacent LOAD spans can supply that storage; neither file bytes
    nor executable/writable permissions are required by this extent check.
    Zero/unknown sizes require a mapped address or its one-past boundary,
    but establish no usable bytes. Do not infer allocation for UND, ABS,
    COM/reserved indices or other symbol kinds, including TLS offsets.
    Call after raw/tool correspondence and all existing admission checks.
    This does not prove section ownership, contents, access permissions,
    actual symbol resolution, COPY sizes at providers, load bias or execution.
    """
    _check_data_symbols(data, program_headers, records, 'OBJECT')


def check_common_symbols(data, program_headers, records):
    """Require allocated storage for defined dynamic STT_COMMON blocks.

    Unlike a relocatable object's SHN_COMMON alignment request, a definition
    in an executable/shared object must be allocated to a section. Require an
    ordinary section index, then apply the same LOAD memory/zero-size policy
    as OBJECT, including BSS and adjacent spans. Undefined references still
    belong to their provider. This does not validate section ownership or
    emulate COMMON symbol selection, allocation, COPY, contents or execution.
    Call after the original admission checks and raw/tool correspondence.
    """
    _check_data_symbols(data, program_headers, records, 'COMMON', allocated=True)


def check_symbol_sections(records, checked_table):
    """Bound ordinary DYNSYM section indices by the checked raw table.

    Records already agree with raw symbol bytes. Reuse the conventional
    section envelope instead of trusting readelf's numeric index rendering.
    SHN_XINDEX needs an associated SHT_SYMTAB_SHNDX interpretation that this
    audit does not implement. Other special/reserved indices keep their
    existing policies. COMMON definitions additionally need SHF_ALLOC and
    containment in their indexed section, not merely some LOAD. This does
    not prove section-to-LOAD mapping, contents, lookup or ARM execution.
    """
    count = len(checked_table[0])
    for record in records:
        section = record['section']
        if not section.isdecimal():
            continue
        index = int(section)
        if index == 0xffff:
            raise ValueError('unsupported extended dynamic symbol section index')
        if 0 < index < 0xff00 and index >= count:
            raise ValueError('dynamic symbol section index outside section table')
        if record['kind'] == 'COMMON' and 0 < index < count:
            section = checked_table[0][index]
            start, size = section[3], section[5]
            value, length = record['value'], record['size']
            if not section[2] & 2:
                raise ValueError('defined COMMON symbol section is not allocated')
            if not start <= value <= start+size or value+length > start+size:
                raise ValueError('defined COMMON symbol outside indexed section')


def _check_symbol_section_mappings(data, program_headers, records, checked_table, symbol_kind):
    """Require indexed symbol sections to have coherent LOAD storage.

    Run after the existing symbol extent/index gates. File sections must map
    their complete bytes at sh_addr from sh_offset; NOBITS only needs memory
    coverage, and its conceptual file offset is ignored. Adjacent LOAD spans
    may cooperate, but file spans must have the same offset/address delta.
    Empty sections require a covered address or one-past boundary, not file
    bytes. SHF_TLS is per-thread storage and cannot back ordinary image data.
    Permissions, page aliases, byte contents and loader execution are not
    inferred. Build at most two bounded LOAD indexes and visit each section
    once; no allocation depends on section addresses or sizes.
    """
    seen = set()
    memory = files = memory_starts = file_starts = None
    for record in records:
        section = record['section']
        if (record['kind'] != symbol_kind or not section.isdecimal() or
                not 0 < int(section) < min(0xff00, len(checked_table[0]))):
            continue
        index = int(section)
        if index in seen:
            continue
        seen.add(index)
        _, kind, flags, address, offset, size, _, _, _, _ = checked_table[0][index]
        if flags & 0x400:
            raise ValueError('defined '+symbol_kind+' symbol section uses TLS storage')
        if memory is None:
            memory, files = [], []
            for load_offset, start, length, extent, _ in _loads(program_headers, len(data)):
                if extent:
                    if memory and memory[-1][1] == start:
                        memory[-1] = (memory[-1][0], start+extent)
                    else:
                        memory.append((start, start+extent))
                if length:
                    delta = load_offset-start
                    if files and files[-1][1] == start and files[-1][2] == delta:
                        files[-1] = (files[-1][0], start+length, delta)
                    else:
                        files.append((start, start+length, delta))
            memory_starts = [span[0] for span in memory]
            file_starts = [span[0] for span in files]
        position = bisect_right(memory_starts, address)-1
        if position < 0 or address > memory[position][1] or size > memory[position][1]-address:
            raise ValueError('defined '+symbol_kind+' symbol section outside LOAD memory')
        if kind != 8 and size:
            position = bisect_right(file_starts, address)-1
            if (position < 0 or address+size > files[position][1] or
                    offset-address != files[position][2]):
                raise ValueError('defined '+symbol_kind+' symbol section LOAD file mapping mismatch')


def check_common_section_mappings(data, program_headers, records, checked_table):
    """Check COMMON section storage after the existing extent/index gates."""
    _check_symbol_section_mappings(data, program_headers, records, checked_table, 'COMMON')


def check_object_section_mappings(data, program_headers, records, checked_table):
    """Check ordinary OBJECT section storage after its ownership gate.

    Reuse COMMON's bounded mapping policy without changing its diagnostics.
    This binds complete section extents, not only each symbol's bytes. It
    proves neither actual page mappings, contents, lookup nor ARM execution.
    """
    _check_symbol_section_mappings(data, program_headers, records, checked_table, 'OBJECT')


def check_function_section_mappings(data, program_headers, records, checked_table):
    """Bind ordinary FUNC sections to coherent LOAD memory and file bytes.

    Run after FUNC ownership admission (allocated executable, non-TLS file
    storage, minimum entry instruction). Reuse the complete-section mapping
    policy and bounded indexes used for data; do not infer whole functions,
    instruction contents, page permissions, runtime lookup or ARM execution.
    """
    _check_symbol_section_mappings(data, program_headers, records, checked_table, 'FUNC')


def check_function_symbol_sections(records, checked_table):
    """Bind ordinary FUNC entries to their indexed section, not just a LOAD.

    Reuse the checked raw table after index and entry admission. The project
    requires allocated executable file storage, excluding TLS and NOBITS.
    Normalize the Thumb tag before checking a minimum instruction (2 bytes
    Thumb, 4 bytes ARM). st_size is not an instruction decoder or body proof.
    UND/ABS/COM/reserved indices and IFUNC retain their previous policies.
    This O(S)-time/O(1)-space gate does not establish section-to-LOAD mapping,
    contents, whole functions, actual lookup, runtime code or ARM execution.
    """
    _check_code_symbol_sections(records, checked_table, 'FUNC')


def check_ifunc_sections(data, program_headers, records, checked_table):
    """Bind ordinary IFUNC resolver definitions to coherent code sections.

    Apply the same indexed ownership and complete-section LOAD mapping policy
    as FUNC, after all original IFUNC entry and raw/tool/index checks. Special
    indices retain their existing resolver-entry policy. Do not resolve or call
    IFUNCs, validate instructions, or infer the eventual implementation body.
    Ownership is O(S)/O(1); mapping reuses bounded per-section LOAD indexes.
    """
    _check_code_symbol_sections(records, checked_table, 'IFUNC')
    _check_symbol_section_mappings(data, program_headers, records, checked_table, 'IFUNC')


def _check_code_symbol_sections(records, checked_table, symbol_kind):
    table = checked_table[0]
    for record in records:
        index = record['section']
        if (record['kind'] != symbol_kind or not index.isdecimal() or
                not 0 < int(index) < min(0xff00, len(table))):
            continue
        section = table[int(index)]
        if section[2] & 6 != 6:
            raise ValueError('defined '+symbol_kind+' symbol section is not allocated executable storage')
        if section[1] == 8 or section[2] & 0x400:
            raise ValueError('defined '+symbol_kind+' symbol section lacks ordinary file storage')
        value = record['value']
        address, length = value & ~1, 2 if value & 1 else 4
        start, size = section[3], section[5]
        if not start <= address <= start+size or length > start+size-address:
            raise ValueError('defined '+symbol_kind+' entry outside indexed section')


def check_object_symbol_sections(records, checked_table):
    """Require ordinary dynamic OBJECT definitions to belong to image storage.

    LOAD coverage alone cannot establish the section named by st_shndx.
    Reuse the checked raw table after the original index/COMMON gates. This
    project admission policy requires allocated, non-TLS storage and complete
    containment in that section. Zero/unknown size may name either endpoint.
    UND/ABS/COM/reserved indices retain their prior policies. NOBITS is valid;
    no file bytes, permissions, alignment, section-to-LOAD coherence, symbol
    selection or target execution are inferred. Only O(S) time/O(1) storage.
    """
    table = checked_table[0]
    for record in records:
        index = record['section']
        if (record['kind'] != 'OBJECT' or not index.isdecimal() or
                not 0 < int(index) < min(0xff00, len(table))):
            continue
        section = table[int(index)]
        if not section[2] & 2:
            raise ValueError('defined OBJECT symbol section is not allocated')
        if section[2] & 0x400:
            raise ValueError('defined OBJECT symbol section uses TLS storage')
        start, size = section[3], section[5]
        value, length = record['value'], record['size']
        if not start <= value <= start+size or length > start+size-value:
            raise ValueError('defined OBJECT symbol outside indexed section')


def _check_data_symbols(data, program_headers, records, kind, *, allocated=False):
    spans = starts = None
    for row in records:
        if row['kind'] != kind or row['section'] in ('UND', '0'):
            continue
        if not row['section'].isdecimal() or not 0 < int(row['section']) < 0xff00:
            if allocated:
                raise ValueError('defined '+kind+' symbol requires allocated section: '+row['name'])
            continue
        if spans is None:
            spans = []
            for _, address, _, memory, _ in _loads(program_headers, len(data)):
                if not memory:
                    continue
                end = address+memory
                if spans and spans[-1][1] == address:
                    spans[-1] = (spans[-1][0], end)
                else:
                    spans.append((address, end))
            starts = [span[0] for span in spans]
        value, size = row['value'], row['size']
        index = bisect_right(starts, value)-1
        if index < 0 or value > spans[index][1] or size > spans[index][1]-value:
            raise ValueError('defined '+kind+' symbol outside LOAD memory: '+row['name'])


def _check_defined_code_symbols(data, program_headers, records, kind, label, *, indexed_only=False):
    loads = starts = None
    image_error = None
    for row in records:
        if row['kind'] != kind or row['section'] == 'UND':
            continue
        if indexed_only and (not row['section'].isdecimal() or
                             not 0 < int(row['section']) < 0xff00):
            continue
        if loads is None:
            loads = [load for load in _loads(program_headers, len(data)) if load[3]]
            starts = [load[1] for load in loads]
        entry = row['value']
        width = 2 if entry & 1 else 4
        entry &= ~1
        index = bisect_right(starts, entry)-1
        if entry % width:
            raise ValueError('unaligned ARM defined '+label+': '+row['name'])
        if (index < 0 or entry+width > loads[index][1]+loads[index][3] or
                'E' not in loads[index][4]):
            raise ValueError('ARM defined '+label+' outside executable LOAD memory: '+row['name'])
        if entry+width > loads[index][1]+loads[index][2]:
            image_error = 'ARM defined '+label+' outside LOAD file image: '+row['name']
    # Preserve existing alignment/memory errors, including later definitions.
    if image_error:
        raise ValueError(image_error)


def check_relro_headers(data, program_headers):
    """Bind optional GNU_RELRO and conservatively bound its memory extent.

    glibc 2.25 records p_vaddr/p_memsz, then protects a page-rounded range
    after relocation. Require one unambiguous raw/tool record and, for a
    nonempty range, complete byte coverage by ordered LOAD memory spans.
    Adjacent spans and BSS are allowed; gaps and ELF32 overflow are refused.
    Zero memsz disables protection, so unused address/file/alignment fields
    impose no invented mapping requirement. File fields are bound to the
    tool view but not dereferenced: the loader does not use them for RELRO.
    This is conservative byte-range admission, not page mapping, load-bias,
    effective protection, lazy-fixup or target mprotect/execution proof.
    """
    raw = [record[1:] for record in _raw_program_headers(data) if record[0] == 0x6474e552]
    if raw != _tool_program_headers(program_headers, 'GNU_RELRO'):
        raise ValueError('GNU_RELRO raw/tool program header mismatch')
    if len(raw) > 1:
        raise ValueError('duplicate GNU_RELRO program header')
    if not raw or not raw[0][4]:
        return
    _, address, _, _, memory, _, _ = raw[0]
    end = address+memory
    if end > 0x100000000:
        raise ValueError('GNU_RELRO memory range exceeds ELF32')
    cursor = address
    for _, start, _, size, _ in _loads(program_headers, len(data)):
        if not size or start+size <= cursor:
            continue
        if start > cursor:
            break
        cursor = min(end, start+size)
        if cursor == end:
            return
    raise ValueError('GNU_RELRO memory range outside LOAD coverage')


def check_phdr_headers(data, program_headers):
    """Bind optional PT_PHDR to the actual, readable program header table.

    The loader records p_vaddr, so a plausible readelf segment alone cannot
    establish where the in-memory table resides. Require a unique declaration
    before LOAD entries, covering the table at e_phoff, and a single readable
    file-backed LOAD for the actual table bytes. Declared padding is allowed;
    its file bounds and ELF32 memory extent are checked without allocating it.
    No PHDR is required when absent. This does not infer the loader's fallback
    pointer, page mappings, load bias, auxv or actual target readability.
    """
    records = _raw_program_headers(data)
    raw = [record[1:] for record in records if record[0] == 6]
    if raw != _tool_program_headers(program_headers, 'PHDR'):
        raise ValueError('PHDR raw/tool program header mismatch')
    if len(raw) > 1:
        raise ValueError('duplicate PHDR program header')
    if not raw:
        return
    seen_load = False
    for record in records:
        if record[0] == 1:
            seen_load = True
        elif record[0] == 6 and seen_load:
            raise ValueError('PHDR must precede LOAD program headers')
    order = '<' if data[5] == 1 else '>'
    table_offset = struct.unpack_from(order+'I', data, 28)[0]
    table_size = 32*len(records)
    offset, address, _, files, memory, _, alignment = raw[0]
    if (offset != table_offset or files < table_size or files > memory or
            offset+files > len(data) or address+memory > 0x100000000):
        raise ValueError('invalid PHDR table bounds or extent')
    if alignment > 1 and (alignment & (alignment-1) or address % alignment != offset % alignment):
        raise ValueError('invalid PHDR alignment')
    _file_mapping(_loads(program_headers, len(data)), address, offset, table_size, 'PHDR')


def check_startup_images(data, program_headers, *, entry_required=False):
    """Require static code evidence for direct startup/shutdown entry points.

    Call after the existing entry/initializer envelope checks. A minimum ARM
    (4B) or Thumb (2B) instruction must fit wholly in one executable LOAD's
    file prefix; executable zero-fill is no evidence of code. This conservative
    admission rule does not decode instructions, emulate relocation writes or
    prove that an entry is invoked. Relocated array elements remain opaque.
    An ordinary DSO's zero e_entry stays optional; explicit INIT/FINI zero and
    a required zero e_entry are addresses, never absence markers.
    """
    _raw_program_headers(data)
    order = '<' if data[5] == 1 else '>'
    entry = struct.unpack_from(order+'I', data, 24)[0]
    loads = [row for row in _loads(program_headers, len(data)) if row[3]]
    starts = [row[1] for row in loads]

    def image(value, label):
        width = 2 if value & 1 else 4
        address = value & ~1
        index = bisect_right(starts, address)-1
        if (address % width or index < 0 or 'E' not in loads[index][4] or
                address+width > loads[index][1]+loads[index][2]):
            raise ValueError(label+' outside executable LOAD file image')

    if entry or entry_required:
        image(entry, 'ELF entry point')
    for tag, value in _dynamic_entries(data):
        if tag in (12, 13):
            image(value, 'initializer '+('INIT' if tag == 12 else 'FINI'))


def check_load_page_alignment(data):
    """Apply the glibc 2.25 LOAD alignment checks at ARM's 4KiB floor.

    Call after raw/tool LOAD and all original envelope checks. A declared
    power-of-two alignment alone is insufficient: dl-load also requires it
    to be a multiple of the runtime page size. Zero is special there: the
    address/offset test uses the full ELF32 mask, requiring exact equality.
    Include empty LOADs, as that loader path does. Applying the same policy
    to the kernel-loaded candidate/loader is conservative audit admission,
    not a statement that every kernel rejects the same files. This floor
    does not establish OEM page size, page remapping, permissions or loading.
    No segment data is copied and no address-sized allocation is made.
    """
    for kind, offset, address, _, _, _, _, alignment in _raw_program_headers(data):
        if kind != 1:
            continue
        if alignment & 0xfff:
            raise ValueError('LOAD alignment is not a multiple of ARM 4KiB page granularity')
        if (address-offset) & ((alignment-1) & 0xffffffff):
            raise ValueError('LOAD page address/offset alignment mismatch')


def check_relro_executable_pages(data):
    """Refuse RELRO protection that removes declared LOAD execution access.

    Call after all original checks, including RELRO byte coverage and LOAD
    alignment. glibc 2.25 rounds both RELRO endpoints DOWN and applies
    PROT_READ, so the protected prefix page may include code outside the
    declared RELRO bytes. Conversely, an incomplete final page is not
    protected. Writable data inside RELRO is intentional and stays allowed.

    Use the existing conservative ARM 4KiB admission floor for every role.
    This is not OEM page-size/load-bias, READ_IMPLIES_EXEC, mprotect success,
    late relocation, W^X or execution certification. No page contents are read
    and no allocation depends on a segment address or extent.
    """
    records = _raw_program_headers(data)
    region = next((row for row in records if row[0] == 0x6474e552), None)
    if region is None or not region[5]:
        return
    start = region[2] & ~0xfff
    end = (region[2]+region[5]) & ~0xfff
    if start == end:
        return
    for kind, _, address, _, _, memory, flags, _ in records:
        if (kind == 1 and memory and flags & 1 and
                address < end and start < address+memory):
            raise ValueError('GNU_RELRO protected pages remove LOAD execution permission')


def check_relro_lazy_targets(data, program_headers):
    """Refuse normal lazy PLT fixups into pages made read-only by RELRO.

    Call after the existing raw/tool, relocation and RELRO gates. ARM's lazy
    JUMP_SLOT fixup writes one word; lazy TLS_DESC resolution updates both
    descriptor words. Setup runs before RELRO protection, but these later
    writes cannot use the temporary TEXTREL exemption. Reserved GOT setup
    words are intentionally not treated as deferred fixups.

    Raw NOW declarations select the existing normal eager-binding policy.
    Environment/profiling/audit overrides and actual binding mode remain
    uncertified. As with the executable-page gate, use the conservative 4KiB
    floor, round both RELRO endpoints down, and make no OEM/load-bias or ARM
    execution claim. No page/target contents or address-sized allocations.
    """
    region = next((row for row in _raw_program_headers(data) if row[0] == 0x6474e552), None)
    if region is None or not region[5]:
        return
    start, end = region[2] & ~0xfff, (region[2]+region[5]) & ~0xfff
    if start == end:
        return
    values = dict(_dynamic_entries(data))
    if (24 in values or values.get(30, 0) & 8 or values.get(0x6ffffffb, 0) & 1 or
            not values.get(2, 0)):
        return
    address, size = values[23], values[2]
    stride = 8 if values[20] == 17 else 12
    # Earlier gates proved the complete descriptor group and record format.
    # Reuse their bounded file mapping rather than following virtual pointers.
    loads = _loads(program_headers, len(data))
    containing = next(row for row in loads if row[1] <= address and address+size <= row[1]+row[2])
    offset = containing[0]+address-containing[1]
    order = '<' if data[5] == 1 else '>'
    for position in range(offset, offset+size, stride):
        target, info = struct.unpack_from(order+'II', data, position)
        kind = info & 0xff
        width = 8 if kind == 13 else 4  # Validated lazy kinds: TLS_DESC/JUMP_SLOT.
        if target < end and start < target+width:
            raise ValueError('GNU_RELRO protected pages overlap ARM lazy PLT fixup target')


def check_lazy_jump_entries(data, program_headers, *, bootstrap=False):
    """Bound the initial code pointer selected by normal ARM lazy JUMP_SLOT.

    Call after all existing gates. glibc 2.25 runtime setup selects nonzero
    PLTGOT[1] for prelinked objects; otherwise lazy relocation adds load bias
    to the initial REL slot word. ARM's ELF_MACHINE_PLT_REL selects the
    ordinary handler for RELA, so it has no initial-slot requirement. Check the
    selected link-time ARM/Thumb pointer against one executable LOAD file
    prefix, including its minimum instruction. Read at most four bytes per
    source word and zero-fill its BSS suffix. Zero is an address here.

    Bootstrap does not use this lazy handler; raw NOW selects the existing
    normal eager policy. Empty PLT and TLS_DESC impose no JUMP_SLOT pointer
    requirement. This conservative initial-image gate does not simulate prior
    writes, bias arithmetic, code, prelink undo, profiling/audit overrides or
    execution. Storage aliases and actual OEM binding remain unproven.
    """
    if bootstrap:
        return
    values = dict(_dynamic_entries(data))
    if (not values.get(2, 0) or values[20] != 17 or 24 in values or values.get(30, 0) & 8 or
            values.get(0x6ffffffb, 0) & 1):
        return
    loads = [row for row in _loads(program_headers, len(data)) if row[3]]
    starts = [row[1] for row in loads]
    order = '<' if data[5] == 1 else '>'

    def word(address):
        # Earlier relocation/storage checks proved this complete memory span.
        row = loads[bisect_right(starts, address)-1]
        length = max(0, min(4, row[1]+row[2]-address))
        offset = row[0]+address-row[1]
        return int.from_bytes(data[offset:offset+length]+b'\0'*(4-length),
                              'little' if order == '<' else 'big')

    def image(value):
        width = 2 if value & 1 else 4
        address = value & ~1
        index = bisect_right(starts, address)-1
        if (address % width or index < 0 or 'E' not in loads[index][4] or
                address+width > loads[index][1]+loads[index][2]):
            raise ValueError('ARM lazy JUMP_SLOT entry outside executable LOAD file image')

    address, size = values[23], values[2]
    row = loads[bisect_right(starts, address)-1]
    offset = row[0]+address-row[1]
    prelinked = None
    for position in range(offset, offset+size, 8):
        target, info = struct.unpack_from(order+'II', data, position)
        if info & 0xff != 22:
            continue
        if prelinked is None:
            prelinked = word(values[3]+4)
            if prelinked:
                image(prelinked)
        if not prelinked:
            image(word(target))


def check_relocation_table_writes(data, program_headers, records):
    """Keep audited relocation records separate from possible loader writes.

    Call after the existing descriptor, kind, symbol and extent gates. glibc
    iterates the mapped REL/RELA/JMPREL records directly, including a second
    pass for deferred resolvers; lazy fixup also consumes JMPREL later. Refuse
    every potential relocation write intersecting any nonempty table, even
    when a particular record may already have been consumed. This is a
    conservative separation policy, not simulation of relocation ordering.

    Use the previously validated COPY destination size, both TLS_DESC words,
    and no destination for NONE or zero-sized COPY. Reserved GOT setup writes
    are checked as a possible lazy path even with NOW, matching the existing
    resolver storage gate. GOT[0] is read rather than written by that setup.
    No targets are read, no resolvers run, and no address-sized allocations or
    new subprocesses are needed. Other metadata, cross-object aliases, load
    bias, actual writes and OEM/ARM execution remain separate evidence.
    """
    values = dict(_dynamic_entries(data))
    tables = _write_tables(values)
    _check_loader_writes(data, program_headers, records, values, tables,
        [(address, size) for address, size, _ in tables],
        'ARM loader write overlaps relocation table')


def check_lookup_table_writes(data, program_headers, records, checked_sections):
    """Preserve the seven already audited symbol-lookup table images.

    Call after every original gate, including raw/tool section and dynamic
    pointer/extent correspondence. Reuse that checked raw section table; do
    not parse another tool view or infer an extent from an unchecked count.
    Protect DYNSYM, its DT_STRTAB, HASH/GNU_HASH and VERSYM/VERDEF/VERNEED.
    Other strings, dynamic entries (including loader-owned DT_DEBUG), code,
    init arrays and unrelated sections are outside this separation policy.

    The original relocation-table gate retains priority. Both checks share
    the same conservative potential-write enumerator: COPY size, TLS_DESC
    two words, NONE/zero COPY, GOT setup and TLSDESC_GOT have one definition.
    No byte writes are simulated. Cross-object aliases, actual binding and
    OEM/ARM execution remain unproven, even when all initial tables survive.
    """
    values = dict(_dynamic_entries(data))
    kinds = {11, 5, 0x6ffffff6, 0x6fffffff, 0x6ffffffd, 0x6ffffffe}
    protected = [(row[3], row[5]) for row in checked_sections[0]
                 if row[5] and row[2] & 2 and (row[1] in kinds or
                     (row[1] == 3 and row[3] == values.get(5)))]
    _check_loader_writes(data, program_headers, records, values,
        _write_tables(values), protected, 'ARM loader write overlaps symbol lookup table')


def check_dynamic_table_writes(data, program_headers, records):
    """Separate explicit relocation/setup destinations from PT_DYNAMIC.

    Call after all prior gates: the unique raw dynamic segment is already
    bound to the section/tool view and one readable file mapping. glibc keeps
    l_info pointers into these entries for later relocation and lazy lookup.
    Reuse the complete checked segment extent, including NULL and padding;
    do not derive the protected region from the set of recognized tags.

    This conservative policy concerns the existing potential-write enumerator
    only. It does not model the loader's own dynamic-pointer adjustments or
    DT_DEBUG update, neither of which is an explicit relocation/setup write.
    An explicit relocation into DT_DEBUG still refuses. No new parser, tools,
    target reads or write-order emulation; earlier refusals retain priority.
    Other metadata/code, cross-object aliases and OEM/ARM execution remain
    separate evidence.
    """
    values = dict(_dynamic_entries(data))
    protected = [(row[2], row[4]) for row in _raw_program_headers(data) if row[0] == 2]
    _check_loader_writes(data, program_headers, records, values,
        _write_tables(values), protected, 'ARM loader write overlaps dynamic table')


def check_resolver_state_writes(data, program_headers, records):
    """Keep explicit relocations from replacing reserved resolver state.

    After all earlier gates, protect the two runtime-setup PLTGOT words and
    the independent TLSDESC_GOT resolver word. Their setup values have distinct
    meanings, so the TLS word must also be separate from both PLT words.
    GOT[0] is not runtime-setup state and remains available to relocations.

    Like the existing storage gate, conservatively check the possible lazy
    path even with NOW or an empty JMPREL. Do not count initialization itself
    as an overwrite. Reuse the checked COPY/TLS/NONE destination rules without
    reading target contents or simulating ordering. This does not prove actual
    binding, cross-object aliases, resolver execution or OEM/ARM loading.
    """
    values = dict(_dynamic_entries(data))
    protected = [(values[3]+4, 8)] if 23 in values else []
    if 0x6ffffef7 in values:
        address = values[0x6ffffef7]
        if protected and address < protected[0][0]+8 and protected[0][0] < address+4:
            raise ValueError('ARM resolver setup slots overlap')
        protected.append((address, 4))
    _check_loader_writes(data, program_headers, records, values,
        _write_tables(values), protected, 'ARM relocation write overlaps resolver state',
        include_setup=False)


def check_phdr_table_writes(data, program_headers, records):
    """Preserve every LOAD file mapping of the raw program header table.

    Call after all previous gates. PT_PHDR, when present, has already been
    bound to this exact table, but its absence does not make mapped table
    bytes disposable. Protect each LOAD file-prefix intersection, including
    partial mappings and multiple virtual mappings of the same file bytes.
    Unmapped table bytes and PHDR padding beyond e_phnum are not inferred to
    be runtime table storage. This is conservative separation, not proof of
    which mapped or separately allocated copy a target loader actually uses.

    Reuse the existing potential REL/RELA/JMPREL and resolver setup writes.
    TEXTREL permits ordinary text destinations, not table corruption. No
    target reads, page mapping, write-order emulation or new tools. Bounded
    LOAD intervals plus indexed overlap checks avoid P-by-R target scans;
    actual loader metadata updates, aliases and OEM/ARM loading remain open.
    """
    headers = _raw_program_headers(data)
    order = '<' if data[5] == 1 else '>'
    start = struct.unpack_from(order+'I', data, 28)[0]
    end = start+32*len(headers)
    protected = []
    for offset, address, files, _, _ in _loads(program_headers, len(data)):
        first, last = max(start, offset), min(end, offset+files)
        if first < last:
            protected.append((address+first-offset, last-first))
    values = dict(_dynamic_entries(data))
    _check_loader_writes(data, program_headers, records, values,
        _write_tables(values), protected, 'ARM loader write overlaps program header table')


def check_relocation_symbol_types(data, program_headers, records):
    """Bind active ARM TLS/address relocations to checked reference types.

    Call after all existing gates, using the raw-bound dynamic symbols and
    already checked conventional tables. A nonzero TLS relocation reference
    must be STT_TLS; an ordinary address/COPY reference cannot be STT_TLS.
    Provider/reference compatibility alone misses an equally mistyped pair.
    NOTYPE supplies no TLS evidence, but remains unspecified for non-TLS
    address relocations. Symbol zero retains the loader's special semantics;
    NONE, RELATIVE and IRELATIVE do not acquire invented type requirements.

    This is conservative reference admission, not resolution, instruction or
    signature analysis, TLS allocation, addend/offset certification or ARM
    execution. No targets are read or address-sized buffers allocated. Earlier
    descriptor/index/kind/extent/permission/metadata errors retain priority.
    """
    values = dict(_dynamic_entries(data))
    loads = _loads(program_headers, len(data))
    order = '<' if data[5] == 1 else '>'
    for address, size, stride in _write_tables(values):
        row = next(row for row in loads if row[1] <= address and
                   address+size <= row[1]+row[2])
        offset = row[0]+address-row[1]
        for position in range(offset, offset+size, stride):
            info = struct.unpack_from(order+'I', data, position+4)[0]
            kind, symbol = info & 0xff, info >> 8
            if not symbol or kind in (0, 23, 160):
                continue
            tls = records[symbol-1]['kind'] == 'TLS'
            if kind in (13, 17, 18, 19):
                if not tls:
                    raise ValueError('ARM TLS relocation references non-TLS symbol')
            elif tls:
                raise ValueError('ARM address relocation references TLS symbol')


def _write_tables(values):
    """Conventional nonempty tables, after descriptor and bounds validation."""
    return [(values[pointer], values[length], stride)
            for pointer, length, stride in ((17, 18, 8), (7, 8, 12),
                (23, 2, 8 if values.get(20) == 17 else 12))
            if values.get(length, 0)]


def _check_loader_writes(data, program_headers, records, values, tables, protected, error,
                         *, include_setup=True):
    """Check bounded potential writes against previously validated regions."""
    if not protected:
        return
    # Indexed prefix ends handle overlapping regions as well as disjoint
    # LOAD mappings. Work/storage depends on region count, never addresses.
    starts, ends = [], []
    for start, size in sorted(protected):
        if size:
            starts.append(start)
            ends.append(max(start+size, ends[-1] if ends else 0))

    def separate(address, width):
        if width:
            index = bisect_right(starts, address+width-1)-1
            if index >= 0 and ends[index] > address:
                raise ValueError(error)

    for address, width in _loader_write_spans(data, program_headers, records, values, tables,
                                             include_setup=include_setup):
        separate(address, width)


def _loader_write_spans(data, program_headers, records, values, tables, *, include_setup=True):
    """Yield the existing conservative write extents after all capacity gates.

    Shared by storage separation and resource inventory: no second relocation
    handler/width policy. Table aliases may yield repeated potential writes;
    no claim is made about actual dispatch, symbol selection or write order.
    """
    # Runtime setup precedes the table walks. Its existing capacity gate
    # covers all three GOT words; only the final two are written here.
    if include_setup and 23 in values:
        yield values[3]+4, 8
    if include_setup and 0x6ffffef7 in values:
        yield values[0x6ffffef7], 4
    loads = _loads(program_headers, len(data))
    order = '<' if data[5] == 1 else '>'
    for address, size, stride in tables:
        row = next(row for row in loads if row[1] <= address and
                   address+size <= row[1]+row[2])
        offset = row[0]+address-row[1]
        for position in range(offset, offset+size, stride):
            target, info = struct.unpack_from(order+'II', data, position)
            kind, symbol = info & 0xff, info >> 8
            if kind == 0:
                width = 0
            elif kind == 20:
                width = records[symbol-1]['size'] if symbol else 0
            else:
                width = 8 if kind == 13 else 4
            yield target, width


def loader_write_usage(data, program_headers, records, *, _usage=None):
    """Inventory potential loader target bytes/pages, never dirty memory/RSS.

    Call after all original relocation, setup and storage admission. Reuse
    the same extents as the separation gates, including GOT/TLS setup, COPY
    destination capacity, two-word TLS_DESC and word writes. NONE/zero COPY
    have no footprint. Union target intervals independently of table order;
    aliases/repeated writes increase references, not unique byte/page counts.
    Uses the existing 4KiB zero-bias projection. Does not simulate relocation
    dispatch, resolver code, lazy/eager execution, COW, page cache or loading.
    O(P + R log R + T*P) time/O(P+R) space with the existing table mapper
    (P headers, R declared records, T<=3 tables); never allocate by a target
    address, COPY size or page count. No file reads or target execution.
    """
    if _usage is None:
        values = dict(_dynamic_entries(data))
        spans = sorted((address, address+width)
                       for address, width in _loader_write_spans(
                           data, program_headers, records, values, _write_tables(values)) if width)
    else:
        spans = _usage.writes()
    byte_end = page_end = unique = pages = referenced = 0
    for start, end in spans:
        unique += max(0, end-max(start, byte_end))
        byte_end = max(byte_end, end)
        first, last = start & ~0xfff, (end+0xfff) & ~0xfff
        pages += max(0, last-max(first, page_end))
        page_end = max(page_end, last)
        referenced += end-start
    return dict(page_size_bytes=4096, potential_write_count=len(spans),
                potential_write_bytes_sum=referenced, unique_target_bytes=unique,
                overlap_target_bytes=referenced-unique, target_page_bytes=pages,
                rounding_bytes=pages-unique)


def _merge_intervals(spans):
    """Union ordered half-open intervals without enumerating their contents."""
    result = []
    for first, last in spans:
        if last <= first:
            continue
        if result and first <= result[-1][1]:
            result[-1] = (result[-1][0], max(last, result[-1][1]))
        else:
            result.append((first, last))
    return result


def _interval_overlap_bytes(left, right):
    """Intersect two ordered disjoint interval unions."""
    i = j = total = 0
    while i < len(left) and j < len(right):
        a, b = left[i]
        c, d = right[j]
        total += max(0, min(b, d)-max(a, c))
        if b <= d:
            i += 1
        else:
            j += 1
    return total


def _loader_mutation_page_intervals(data, program_headers, records, *, _usage=None):
    """Reuse one raw-header decode and the original loader write-width policy."""
    if _usage is not None:
        return _usage.mutations()
    headers = _raw_program_headers(data)
    values = dict(_dynamic_entries(data, headers=headers))
    targets = _merge_intervals(sorted((address & ~0xfff, (address+width+0xfff) & ~0xfff)
        for address, width in _loader_write_spans(
            data, program_headers, records, values, _write_tables(values)) if width))
    zero = _merge_intervals(((address+files) & ~0xfff, (address+memory+0xfff) & ~0xfff)
        for kind, _, address, _, files, memory, _, _ in headers if kind == 1 and memory > files)
    combined = _merge_intervals(sorted([*zero, *targets]))
    return headers, zero, targets, combined


def loader_mutation_page_usage(data, program_headers, records, *, _usage=None):
    """Union declared zero fill and potential relocation/setup target pages.

    Run after all original admission gates. These two inventories overlap,
    including BSS sharing initialized boundary pages, and must not be added
    as independent memory allocations. Reuse the existing write-width policy
    and 4KiB zero-bias projection; do not infer actual mutation, COW or RSS.
    Permission flags do not remove declared coverage. Counts remain per graph
    entry, without guessing cross-object mapping identity or physical sharing.
    One raw header decode and write-span walk; O((P+R) log(P+R) + T*P) time,
    O(P+R) space, T<=3. Never allocate by address/extent/page count, read target
    contents, create files/tools or introduce admission decisions.
    """
    headers, zero, targets, combined = _loader_mutation_page_intervals(data, program_headers, records, _usage=_usage)
    initialized = _merge_intervals((address & ~0xfff, (address+files+0xfff) & ~0xfff)
        for kind, _, address, _, files, _, _, _ in headers if kind == 1 and files)
    memory = _merge_intervals((address & ~0xfff, (address+extent+0xfff) & ~0xfff)
        for kind, _, address, _, _, extent, _, _ in headers if kind == 1 and extent)
    total = sum(last-first for first, last in combined)
    in_initialized = _interval_overlap_bytes(combined, initialized)
    in_memory = _interval_overlap_bytes(combined, memory)
    return dict(page_size_bytes=4096,
                zero_fill_page_bytes=sum(last-first for first, last in zero),
                relocation_setup_page_bytes=sum(last-first for first, last in targets),
                shared_page_bytes=_interval_overlap_bytes(zero, targets),
                combined_page_bytes=total, initialized_page_bytes=in_initialized,
                zero_only_page_bytes=in_memory-in_initialized,
                outside_load_page_bytes=total-in_memory)


def loader_mutation_relro_usage(data, program_headers, records, *, _usage=None):
    """Intersect combined potential mutation pages with declared RELRO pages.

    Call only after original LOAD/RELRO/relocation admission. Floor BOTH
    RELRO endpoints as in the existing 4KiB, zero-bias policy. RELRO is a
    later protection declaration, not evidence that startup pages remain
    clean or shared: never subtract this intersection from the mutation
    budget. Deduplicate zero fill and relocation/setup before intersecting.
    Missing, empty and nonempty but sub-page declarations remain distinct.
    No effective permissions, mprotect, execution, COW or RSS are inferred.
    One header decode/write-span walk, O((P+R)log(P+R)+T*P) time/O(P+R)
    space, T<=3; no address/extent-sized allocations, new reads or tools.
    """
    headers, zero, targets, combined = _loader_mutation_page_intervals(data, program_headers, records, _usage=_usage)
    region = next((row for row in headers if row[0] == 0x6474e552), None)
    size = region[5] if region is not None else 0
    protection = [(region[2] & ~0xfff, (region[2]+size) & ~0xfff)] if size else []
    total = sum(last-first for first, last in combined)
    covered = _interval_overlap_bytes(combined, protection)
    zero_covered = _interval_overlap_bytes(zero, protection)
    targets_covered = _interval_overlap_bytes(targets, protection)
    return dict(page_size_bytes=4096, relro_segment_count=int(region is not None),
                declared_relro_bytes=size,
                protection_page_bytes=sum(last-first for first, last in protection),
                combined_page_bytes=total, relro_page_bytes=covered,
                outside_relro_page_bytes=total-covered,
                zero_fill_relro_page_bytes=zero_covered,
                relocation_setup_relro_page_bytes=targets_covered,
                shared_relro_page_bytes=zero_covered+targets_covered-covered)


def loader_write_backing_usage(data, program_headers, records, *, _usage=None):
    """Classify potential write pages by static LOAD/RELRO page coverage.

    Call after the original admission gates. Reuse their write-width policy;
    do not infer actual writes or COW. A page intersecting any initialized
    LOAD byte belongs to the initialized subset, even when the write itself
    is to BSS on that page. Zero-only excludes those shared boundary pages.
    RELRO is an independent subset with both endpoints floored, as in the
    original 4KiB zero-bias policy. No RSS or mprotect effects are inferred.
    O(P + R log R + T*P) time/O(P+R) space, T<=3; never enumerate pages.
    """
    if _usage is None:
        values = dict(_dynamic_entries(data))
        targets = _merge_intervals(sorted((address & ~0xfff, (address+width+0xfff) & ~0xfff)
            for address, width in _loader_write_spans(
                data, program_headers, records, values, _write_tables(values)) if width))
        headers = _raw_program_headers(data)
    else:
        headers, _, targets, _ = _usage.mutations()
    memory = _merge_intervals((address & ~0xfff, (address+extent+0xfff) & ~0xfff)
        for kind, _, address, _, _, extent, _, _ in headers if kind == 1 and extent)
    initialized = _merge_intervals((address & ~0xfff, (address+files+0xfff) & ~0xfff)
        for kind, _, address, _, files, _, _, _ in headers if kind == 1 and files)
    protection = [(address & ~0xfff, (address+extent) & ~0xfff)
        for kind, _, address, _, _, extent, _, _ in headers
        if kind == 0x6474e552 and extent]
    total = sum(last-first for first, last in targets)
    in_memory = _interval_overlap_bytes(targets, memory)
    in_initialized = _interval_overlap_bytes(targets, initialized)
    in_relro = _interval_overlap_bytes(targets, protection)
    return dict(page_size_bytes=4096, target_page_bytes=total,
                initialized_page_bytes=in_initialized,
                zero_only_page_bytes=in_memory-in_initialized,
                outside_load_page_bytes=total-in_memory,
                relro_page_bytes=in_relro, outside_relro_page_bytes=total-in_relro)


def check_load_page_permissions(data):
    """Preserve earlier LOAD R/W/X requirements across later file mappings.

    Call after raw/tool, ordered disjoint byte spans, alignment, file-image
    and zero-fill checks. A same-source shared page can still lose access
    when mmap replaces it using the later segment's protection. Require
    that protection to include every earlier live byte's declared R/W/X.
    Include unaligned empty LOADs; aligned empty file mappings do nothing.

    Ordered starts mean each nonempty file mapping ends beyond all earlier
    starts. Thus only the latest live end for each of three permission bits
    is needed, including when empty rows occur inside an earlier long span.
    One bounded header pass, constant state, no content/page scan or tools.
    This conservative 4KiB policy also covers kernel-loaded roles. It does
    not prove effective OEM permissions, implied access, RELRO/mprotect,
    anonymous mappings, load bias or ARM execution; extra access is not a
    W^X or least-privilege certification.
    """
    ends = [0, 0, 0]
    for kind, _, address, _, files, memory, flags, _ in _raw_program_headers(data):
        if kind != 1:
            continue
        start = address & ~0xfff
        end = (address+files+0xfff) & ~0xfff
        for index, bit in enumerate((1, 2, 4)):
            if start < end and ends[index] > start and not flags & bit:
                raise ValueError('LOAD file page removes earlier LOAD permissions')
            if memory and flags & bit:
                ends[index] = address+memory


def check_load_zero_pages(data):
    """Refuse later file page mappings over an earlier LOAD's zero-fill.

    Call after bounds/order, raw/tool, alignment and file-page checks. glibc
    2.25 clears each segment's BSS before mapping the next segment. Even the
    same file-page translation replaces that private zero-fill; zero bytes in
    the file are not used as evidence of a safe layout. Include unaligned
    zero-filesz/empty LOAD mappings, which can also replace a preceding page.

    Ordered disjoint nonempty byte spans make the latest zero-fill span
    sufficient: a later file mapping reaching an older span must already
    have crossed it when that latest LOAD was mapped. Empty/file-only rows
    must not discard it. One bounded header pass, constant tracked state;
    no page contents, allocation by address, or new tool invocation. This is
    conservative 4KiB admission, including kernel-loaded roles, not a proof
    of anonymous mappings, effective permissions, OEM pages or ARM loading.
    """
    previous = None
    for kind, _, address, _, files, memory, _, _ in _raw_program_headers(data):
        if kind != 1:
            continue
        start = address & ~0xfff
        end = (address+files+0xfff) & ~0xfff
        if previous is not None:
            zero, zeroend = previous
            if start < end and start < zeroend and zero < end:
                raise ValueError('LOAD file page remaps earlier LOAD zero-fill')
        if memory > files:
            previous = address+files, address+memory


def check_load_file_pages(data):
    """Refuse later file mappings that replace earlier LOAD file bytes.

    Call after the existing bounds/order, raw/tool and page-alignment gates.
    glibc 2.25 rounds each LOAD's file mapping to pages, even a zero-filesz
    LOAD starting within a page. Disjoint byte spans do not prevent an earlier
    file image from being remapped from a different file page. Shared pages
    with the same virtual-to-file translation remain admissible. Compare
    translations, not coincidentally equal content or relocation results.

    Ordered byte-disjoint nonempty LOADs make the most recent file span
    sufficient: overlapping leading pages must already have agreed with it.
    Empty/BSS-only LOADs must not erase that state. No page-sized scan, copy
    or address-sized allocation is needed. This 4KiB necessary check does
    not simulate BSS zeroing, permissions, RELRO, bias or actual OEM loading.
    """
    previous = None
    for kind, offset, address, _, files, _, _, _ in _raw_program_headers(data):
        if kind != 1:
            continue
        start = address & ~0xfff
        end = (address+files+0xfff) & ~0xfff
        if previous is not None:
            old_address, old_files, old_delta = previous
            if (start < end and start < old_address+old_files and
                    old_address < end and offset-address != old_delta):
                raise ValueError('LOAD file page remaps earlier LOAD file image')
        if files:
            previous = address, files, offset-address


def check_section_table(data):
    """Require the conventional ELF32 section envelope used by this audit.

    A tool's section view alone does not establish the raw table envelope.
    Require the target ABI's 40-byte stride and complete bounded records.
    Extended counts/indices and compressed name tables are not supported;
    this checks raw bounds/names, not raw/tool field correspondence or loading.
    """
    if len(data) < 52 or data[:5] != b'\x7fELF\x01' or data[5] not in (1, 2):
        raise ValueError('section table requires ELF32 byte order and header')
    order = '<' if data[5] == 1 else '>'
    offset = struct.unpack_from(order+'I', data, 32)[0]
    stride, count, names_index = struct.unpack_from(order+'HHH', data, 46)
    if (offset < 52 or stride != 40 or not 2 <= count < 0xff00 or
            not 0 < names_index < count or offset+stride*count > len(data)):
        raise ValueError('invalid ELF32 section table bounds, stride, count or name index')
    records = list(struct.iter_unpack(order+'10I', data[offset:offset+stride*count]))
    if any(records[0]):
        raise ValueError('nonzero conventional ELF32 null section')
    names = records[names_index]
    start, size = names[4], names[5]
    if (names[1] != 3 or names[2] & 0x800 or not size or
            start+size > len(data)):
        raise ValueError('invalid section name string table bounds or encoding')
    end = start+size
    if data[start] or data[end-1]:
        raise ValueError('section name string table boundary must be null')
    for record in records:
        # The final NUL guarantees termination for every in-bounds index,
        # including suffixes/empty names, without scanning the strings again.
        if record[0] >= size:
            raise ValueError('section name index outside bounded string table')
    for record in records[1:]:
        _, kind, flags, address, offset, length, _, _, alignment, _ = record
        # NOBITS has a conceptual offset but occupies no file bytes. Do not
        # reject valid BSS merely because that conceptual extent exceeds EOF.
        if kind != 8 and offset+length > len(data):
            raise ValueError('section payload outside file bounds')
        if flags & 2 and address+length > 0x100000000:
            raise ValueError('allocated section exceeds ELF32 address space')
        if alignment > 1 and (alignment & (alignment-1) or address % alignment):
            raise ValueError('invalid section address alignment')
    return records, (start, end)


def check_section_headers(data, section_headers, checked_table):
    """Bind audited dynamic-table section rows to the checked raw ELF32 table.

    Reuse the envelope already checked by check_section_table. Only the eight
    conventional tables consumed by this audit are interpreted here; unrelated
    processor/debug sections retain their original bounds-only policy. readelf
    collapses unknown flags into x/o/p, so refuse those bits on audited tables
    rather than claiming a lossless correspondence. This does not load ELF or
    establish dynamic tag, relocation or page-mapping semantics.
    """
    types = {b'.dynstr': ('STRTAB', 3), b'.dynsym': ('DYNSYM', 11),
             b'.dynamic': ('DYNAMIC', 6), b'.hash': ('HASH', 5),
             b'.gnu.hash': ('GNU_HASH', 0x6ffffff6),
             b'.gnu.version': ('VERSYM', 0x6fffffff),
             b'.gnu.version_d': ('VERDEF', 0x6ffffffd),
             b'.gnu.version_r': ('VERNEED', 0x6ffffffe)}
    # STRTAB alone also describes ordinary .strtab/.shstrtab, not audited here.
    special_types = {kind for _, kind in types.values()} - {3}
    special_text = {label for label, kind in types.values() if kind != 3}
    flags = dict(W=1, A=2, X=4, M=0x10, S=0x20, I=0x40, L=0x80,
                 O=0x100, G=0x200, T=0x400, C=0x800, R=0x200000,
                 E=0x80000000, y=0x20000000)
    mask = sum(flags.values())
    name_limit = max(map(len, types))+1
    records, (start, end) = checked_table
    raw = []
    for index, record in enumerate(records):
        # A long unrelated name must not cause a repeated whole-table scan.
        name = bytes(data[start+record[0]:min(end, start+record[0]+name_limit)]).split(b'\0', 1)[0]
        if name not in types and record[1] not in special_types:
            continue
        if name not in types or record[1] != types[name][1]:
            raise ValueError('audited raw section name/type mismatch')
        if record[2] & ~mask:
            raise ValueError('unsupported audited raw section flags')
        raw.append((index, name, *record[1:]))
    tool = []
    for line in section_headers.splitlines():
        prefix = re.match(r'^\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)', line)
        if prefix is None or (prefix[2].encode('utf-8') not in types and prefix[3] not in special_text):
            continue
        row = re.fullmatch(r'\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)\s+'
            r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+'
            r'([0-9a-fA-F]+)\s+([A-Za-z]*)\s+([0-9]+)\s+([0-9]+)\s+([0-9]+)\s*', line)
        if row is None:
            raise ValueError('malformed audited section metadata')
        name, letters = row[2].encode('utf-8'), row[8]
        if (name not in types or row[3] != types[name][0] or
                len(set(letters)) != len(letters) or any(letter not in flags for letter in letters)):
            raise ValueError('unsupported audited section name, type or flags')
        address, offset, size, entry = (int(row[n], 16) for n in range(4, 8))
        tool.append((int(row[1]), name, types[name][1], sum(flags[letter] for letter in letters),
                     address, offset, size, int(row[9]), int(row[10]), int(row[11]), entry))
    if raw != tool:
        raise ValueError('audited section raw/tool header mismatch')


def _dynamic_entries(data, *, headers=None):
    """Yield bounded ELF32 dynamic entries, stopping at the first DT_NULL."""
    # Internal callers may reuse the raw table just decoded from these bytes.
    segments = [row for row in (_raw_program_headers(data) if headers is None else headers) if row[0] == 2]
    if len(segments) != 1:
        raise ValueError('missing or duplicate dynamic program header')
    _, offset, _, _, size, _, _, _ = segments[0]
    if not size or size % 8 or offset+size > len(data):
        raise ValueError('invalid raw dynamic tag table bounds')
    order = '<' if data[5] == 1 else '>'
    for tag, value in struct.iter_unpack(order+'II', data[offset:offset+size]):
        if tag == 0:
            return
        yield tag, value
    raise ValueError('dynamic table lacks bounded DT_NULL')


def check_dynamic_tags(data, dynamic):
    """Bind consumed numeric dynamic tags to the bounded raw PT_DYNAMIC.

    Call after the segment/section mapping checks. Stop at the first DT_NULL,
    as the loader does; bytes after it do not declare additional tags. Only
    pointers/counts already consumed by this audit are matched to the tool.
    Enforce the existing RPATH/RUNPATH ban on raw tags too, even for an empty
    or invalid string index. Refuse filter/audit object selectors because the
    NEEDED/interpreter closure does not resolve them. This does not validate
    other tags, relocations or actual loader behavior.
    """
    tags = {4: ('HASH', 'hex'), 5: ('STRTAB', 'hex'), 6: ('SYMTAB', 'hex'),
            10: ('STRSZ', 'bytes'), 11: ('SYMENT', 'bytes'),
            0x6ffffef5: ('GNU_HASH', 'hex'), 0x6ffffff0: ('VERSYM', 'hex'),
            0x6ffffffc: ('VERDEF', 'hex'), 0x6ffffffd: ('VERDEFNUM', 'decimal'),
            0x6ffffffe: ('VERNEED', 'hex'), 0x6fffffff: ('VERNEEDNUM', 'decimal')}
    raw = []
    for tag, value in _dynamic_entries(data):
        if tag in (15, 29):  # DT_RPATH, DT_RUNPATH; never follow their strings.
            raise ValueError('runtime search path forbidden in raw dynamic table')
        # These string-valued selectors can load objects outside DT_NEEDED.
        # Do not certify an incomplete closure, even if their index is empty
        # or malformed, or if the selected filename is already in the graph.
        if tag in (0x7ffffffd, 0x7fffffff, 0x6ffffefb, 0x6ffffefc):
            raise ValueError('unsupported runtime object selector in raw dynamic table')
        if tag in tags:
            raw.append((tag, value))
    by_name = {name: (tag, style) for tag, (name, style) in tags.items()}
    patterns = {'hex': r'0x[0-9a-fA-F]+', 'bytes': r'[0-9]+ \(bytes\)', 'decimal': r'[0-9]+'}
    tool = []
    for line in dynamic.splitlines():
        # Only the primary tag selects a row. A SONAME/NEEDED string may
        # itself contain parentheses, including an audited tag spelling.
        label = re.search(r'\(([^()]*)\)', line)
        if label is None or label[1] not in by_name:
            continue
        row = re.fullmatch(r'\s*(?:(0x[0-9a-fA-F]+)\s+)?\(([^()]*)\)\s+(.+?)\s*', line)
        if row is None or row[2] not in by_name:
            raise ValueError('malformed audited dynamic tag')
        tag, style = by_name[row[2]]
        if not re.fullmatch(patterns[style], row[3]) or (row[1] and int(row[1], 16) != tag):
            raise ValueError('malformed audited dynamic tag: '+row[2])
        value = int(row[3].split()[0], 16 if style == 'hex' else 10)
        if value > 0xffffffff:
            raise ValueError('audited dynamic tag outside ELF32: '+row[2])
        tool.append((tag, value))
    if raw != tool:
        raise ValueError('audited dynamic raw/tool tag mismatch')


def check_entry_point(data, program_headers, *, required=False):
    """Bound the raw ARM/Thumb entry by one executable LOAD memory span.

    Zero denotes no entry for an ordinary DSO. A PIE candidate and its loader
    must instead supply an executable address, including zero if mapped there.
    Check only the minimum instruction extent (ARM 4B, Thumb 2B); this does not
    decode instructions, establish file-backed code or prove process startup.
    Call after raw/tool LOAD correspondence, within the input readback gate.
    """
    _raw_program_headers(data)
    order = '<' if data[5] == 1 else '>'
    entry = struct.unpack_from(order+'I', data, 24)[0]
    if not entry and not required:
        return
    width = 2 if entry & 1 else 4
    address = entry & ~1
    if address % width:
        raise ValueError('unaligned ELF entry point')
    for _, start, _, memory, flags in _loads(program_headers, len(data)):
        if memory and start <= address and address+width <= start+memory and 'E' in flags:
            return
    raise ValueError('ELF entry point outside executable LOAD memory')


def check_initializers(data, program_headers):
    """Bound raw INIT/FINI entries and constructor/destructor array envelopes.

    Arrays contain relocated function pointers: check their readable memory
    capacity, not their unrelocated elements or execution. Empty paired arrays
    need no storage. Reject orphan/duplicate descriptors conservatively. This
    does not prove that the executable CRT actually invokes its constructors.
    """
    labels = {12: 'INIT', 13: 'FINI', 25: 'INIT_ARRAY', 26: 'FINI_ARRAY',
              27: 'INIT_ARRAYSZ', 28: 'FINI_ARRAYSZ',
              32: 'PREINIT_ARRAY', 33: 'PREINIT_ARRAYSZ'}
    values = {}
    for tag, value in _dynamic_entries(data):
        if tag in labels:
            if tag in values:
                raise ValueError('duplicate raw initializer descriptor: '+labels[tag])
            values[tag] = value
    if not values:
        return
    loads = [row for row in _loads(program_headers, len(data)) if row[3]]
    starts = [row[1] for row in loads]

    def span(address, size, permission, label):
        index = bisect_right(starts, address)-1
        if (index < 0 or address+size > 0x100000000 or
                address+size > loads[index][1]+loads[index][3] or
                permission not in loads[index][4]):
            raise ValueError('initializer '+label+' outside '+permission+' LOAD memory')

    for pointer, size in ((25, 27), (26, 28), (32, 33)):
        if pointer not in values and size not in values:
            continue
        label = labels[pointer]
        if pointer not in values or size not in values:
            raise ValueError('incomplete raw initializer descriptors: '+label)
        address, length = values[pointer], values[size]
        if length % 4:
            raise ValueError('invalid initializer array size: '+label)
        if length:
            if address % 4:
                raise ValueError('unaligned initializer array: '+label)
            span(address, length, 'R', label)
    for tag in (12, 13):
        if tag in values:
            address = values[tag]
            # AAELF32 function pointers carry the Thumb state in bit zero.
            width = 2 if address & 1 else 4
            address &= ~1
            if address % width:
                raise ValueError('unaligned initializer entry: '+labels[tag])
            span(address, width, 'E', labels[tag])


def check_relocations(data, program_headers, dynsym_count, records=None, bootstrap=False):
    """Check conventional REL/RELA/PLT envelopes, indices and target extents.

    Consume raw tags exclusively, not a second tool relocation view. Descriptor
    groups must be complete and unique, and nonempty tables must lie wholly in
    one readable file-backed LOAD. ARM relative-prefix counts are bounded and
    contain only symbol-zero R_ARM_RELATIVE records. Empty tables and PLT-only
    entry-size declarations are valid. Refuse known compressed formats rather
    than accepting a partial audit of their conventional tables. Known ARM word
    writes and two-word TLS descriptors must fit one LOAD memory span, including
    BSS. COPY uses the reference symbol's checked st_size as its destination
    capacity (the OEM handler copies at most that size). The caller supplies
    records already bound to raw DYNSYM bytes by check_symbol_mapping.
    Reject kinds outside the normal glibc 2.25 ARM REL/RELA handlers (the
    prelink conflict tool's RELA TLS_DESC is not a runtime handler).
    Without a raw NOW declaration, JMPREL must also use a kind accepted by
    ARM's lazy handler. NOW keeps the ordinary-handler policy; profiling/audit
    overrides and the actual runtime binding mode are not certified. This does
    not resolve relocations or generally validate permissions/alignment/addends. The
    fixed interpreter additionally requires bootstrap-compatible REL kinds;
    its nonempty RELA tables and normal-only handlers are refused. This is
    necessary bootstrap dispatch coverage, not a bootstrap execution proof
    (versioning, combreloc configuration and local symbol resolution remain
    separate), and does not certify OEM loader behavior. Overlapping tables
    must have the same format and JMPREL must be a complete record-aligned
    suffix of the ordinary table; disjoint tables and exact aliases remain
    valid for ordinary objects. Bootstrap unconditionally combines the ranges,
    so nonempty PLT also needs a REL anchor and must follow it immediately or
    share its suffix. Bootstrap RELATIVE records must be in the counted REL
    prefix: HAVE_Z_COMBRELOC removes the fallback ARM handler, and this audit
    has no OEM configuration evidence allowing that fallback. This checks
    dispatch/range assumptions, not write ordering or the actual OEM config.
    Bootstrap RESOLVE_MAP always selects the interpreter itself; an external
    definition in the dependency graph cannot satisfy its active references.
    Only the ARM GLOB_DAT/JUMP_SLOT zero-valued weak-undefined special case
    is retained. Active, locally defined IFUNC references are invoked even
    during bootstrap: their ARM/Thumb resolver entry must fit one executable
    LOAD memory span. Only the minimum instruction extent is checked; resolver
    contents, return values and execution are not certified. Ordinary IRELATIVE
    entries also require an aligned resolver in executable LOAD memory. REL
    reads at most four initial target bytes (zero-filling BSS); RELA uses its
    explicit ELF32 addend. This conservative input check does not emulate
    earlier relocation writes or certify the eventual runtime entry.
    Both resolver paths additionally require their minimum instruction wholly
    in the containing executable LOAD's file image. A valid memory extent is
    insufficient for this conservative admission policy; zero-fill or runtime
    initialization is no evidence of code. No instruction decoder is run.
    Potential writes must target a writable LOAD, unless a normal object has
    raw DT_TEXTREL or DF_TEXTREL. Bootstrap does not run dl-reloc.c's temporary
    mprotect path, so that declaration is no exemption for the interpreter.
    This is segment-level admission, not page permission/RELRO emulation or
    proof that a declared text relocation can actually execute on the target.
    """
    if type(dynsym_count) is not int or not 1 <= dynsym_count <= 65536:
        raise ValueError('relocations require bounded dynamic symbol count')
    # ELF32 dynamic tags from LLVM BinaryFormat/DynamicTags.def. The OEM 2.25
    # audit only covers conventional tables. Even a lone zero size/entry tag
    # declares an unsupported format; never dereference/decompress its value.
    compressed = {35, 36, 37,  # RELRSZ, RELR, RELRENT
                  0x6000000f, 0x60000010, 0x60000011, 0x60000012,  # Android REL/A
                  0x6fffe000, 0x6fffe001, 0x6fffe003,  # Android RELR
                  0x40000026}  # Experimental LLVM CREL; no future-value claim.
    known = {2, 7, 8, 9, 17, 18, 19, 20, 22, 23, 24, 30,
             0x6ffffff9, 0x6ffffffa, 0x6ffffffb}
    values = {}
    for tag, value in _dynamic_entries(data):
        if tag in compressed:
            raise ValueError('unsupported compressed relocation format in raw dynamic table')
        if tag in known:
            if tag in values:
                raise ValueError('duplicate raw relocation descriptor')
            values[tag] = value
    order = '<' if data[5] == 1 else '>'
    tables = []
    for pointer, size, entry, count, stride, label in (
            (17, 18, 19, 0x6ffffffa, 8, 'REL'),
            (7, 8, 9, 0x6ffffff9, 12, 'RELA')):
        if entry in values and values[entry] != stride:
            raise ValueError('invalid raw relocation entry size: '+label)
        if pointer in values or size in values or count in values:
            if any(tag not in values for tag in (pointer, size, entry)):
                raise ValueError('incomplete raw relocation descriptors: '+label)
            tables.append((values[pointer], values[size], stride, values.get(count, 0), label))
    if any(tag in values for tag in (2, 20, 23)):
        if any(tag not in values for tag in (2, 20, 23)) or values[20] not in (7, 17):
            raise ValueError('incomplete or invalid raw PLT relocation descriptors')
        # DT_PLTREL supplies the ABI format even when a PLT-only ELF has no
        # DT_RELENT/DT_RELAENT (normal GNU ld output). Any explicit entry-size
        # declaration was independently checked above.
        stride = 8 if values[20] == 17 else 12
        tables.append((values[23], values[2], stride, 0, 'JMPREL'))
    loads = _loads(program_headers, len(data))
    # _loads already proved ordered, disjoint memory spans. Ignore empty LOADs
    # so one at the same address cannot conceal a containing nonempty segment.
    # Binary search keeps target lookup O(log L), rather than scanning L LOADs
    # for every relocation. This is a host audit; never dereference r_offset.
    memory_loads = [row for row in loads if row[3]]
    memory_spans = [(row[1], row[1]+row[3]) for row in memory_loads]
    memory_starts = [start for start, _ in memory_spans]
    memory_executable = ['E' in row[4] for row in loads if row[3]]
    # glibc-2.25/sysdeps/arm/dl-machine.h: elf_machine_rel / elf_machine_rela.
    # R_ARM_REL32 is a static-link relocation, not a case in those handlers.
    # PC24 reads/writes a complete instruction word; range/fixup code is not
    # emulated here. RELA TLS_DESC exists only in RESOLVE_CONFLICT_FIND_MAP.
    common_kinds = {0, 1, 2, 17, 18, 19, 20, 21, 22, 23, 160}
    # get-dynamic-info.h maps DF_BIND_NOW / DF_1_NOW to DT_BIND_NOW.
    # DT_BIND_NOW is selected by presence, including a zero d_val. Other flag
    # bits, environment overrides and tool-rendered flag names are no evidence
    # that this ELF requests eager binding. dl-reloc.c's profiling exception
    # remains outside this normal-load check.
    bind_now = 24 in values or bool(values.get(30, 0) & 8 or values.get(0x6ffffffb, 0) & 1)
    # get-dynamic-info.h translates DF_TEXTREL to DT_TEXTREL only outside
    # RTLD_BOOTSTRAP. The ordinary dl-reloc.c path temporarily makes non-W
    # LOADs writable; rtld.c's initial ELF_DYNAMIC_RELOCATE call has no such
    # wrapper. Presence of DT_TEXTREL matters, not its unused d_val.
    textrel = not bootstrap and (22 in values or bool(values.get(30, 0) & 4))
    # AAELF32 data/instruction words and glibc 2.25 ARM IRELATIVE use 4 bytes.
    # ARM TLS_DESC is argument+entry (two ELF32 words in glibc 2.25).
    # COPY has a variable byte extent; NONE never writes a target.
    word_kinds = common_kinds - {0, 20}
    uncounted_bootstrap_relative = False
    bootstrap_symbol_error = None
    bootstrap_ifunc_error = None
    irelative_error = None
    resolver_image_error = None
    permission_error = None
    relative_start = values.get(17, 0)
    relative_end = relative_start + values.get(0x6ffffffa, 0)*8
    for address, size, stride, relative_count, label in tables:
        if (size % stride or address+size > 0x100000000 or
                relative_count > size//stride or (size and address % 4)):
            raise ValueError('invalid raw relocation table bounds or count: '+label)
        if not size:
            continue
        touching = [row for row in loads if address < row[1]+row[3] and row[1] < address+size]
        if len(touching) != 1:
            raise ValueError('missing or ambiguous relocation LOAD mapping: '+label)
        offset = touching[0][0]+address-touching[0][1]
        _file_mapping(loads, address, offset, size, 'relocation '+label)
        # _loads bounds the containing LOAD in the input file; no virtual
        # address dereference or unbounded allocation based on a tag value.
        for index, position in enumerate(range(offset, offset+size, stride)):
            info = struct.unpack_from(order+'I', data, position+4)[0]
            if index < relative_count and info != 23:  # R_ARM_RELATIVE, symbol zero
                raise ValueError('invalid ARM relative relocation prefix: '+label)
            # Even R_ARM_NONE reaches the generic loader's symbol/version
            # indexing before the architecture handler can ignore the kind.
            if info >> 8 >= dynsym_count:
                raise ValueError('relocation symbol index outside dynamic symbol table: '+label)
            kind, symbol = info & 0xff, info >> 8
            if kind not in common_kinds and not (stride == 8 and kind == 13):
                raise ValueError('unsupported ARM runtime relocation kind '+str(kind)+': '+label)
            width, target_label = 0, 'word'
            if kind in word_kinds:
                width = 4
            elif kind == 13:  # R_ARM_TLS_DESC
                width, target_label = 8, 'TLS descriptor'
            elif kind == 20:  # R_ARM_COPY
                # The validated null symbol has size zero. Do not allocate or
                # read destination bytes for a zero-sized copy. Nonzero symbols
                # require the same complete, raw-bound records as the caller's
                # export/reference checks; a count alone is not size evidence.
                if symbol:
                    if records is None or len(records) != dynsym_count-1:
                        raise ValueError('COPY relocation requires checked dynamic symbols: '+label)
                    width = records[symbol-1]['size']
                    if type(width) is not int or not 0 <= width <= 0xffffffff:
                        raise ValueError('invalid COPY relocation symbol size: '+label)
                target_label = 'COPY'
            if width:
                target = struct.unpack_from(order+'I', data, position)[0]
                segment = bisect_right(memory_starts, target)-1
                if segment < 0 or target+width > memory_spans[segment][1]:
                    raise ValueError('relocation '+target_label+' target outside LOAD memory: '+label)
                if 'W' not in memory_loads[segment][4] and not textrel:
                    permission_error = 'relocation '+target_label+' target in non-writable LOAD: '+label
            # Keep the original index/kind/extent errors before this narrower
            # dispatch check. Even NONE reaches elf_machine_lazy_rel's error
            # branch; the normal handler's no-op does not apply to lazy PLT.
            if label == 'JMPREL' and not bind_now and kind not in (13, 22):
                raise ValueError('unsupported ARM lazy PLT relocation kind '+str(kind))
            if kind == 160 and not bootstrap:  # R_ARM_IRELATIVE
                # ARM's normal REL/RELA handlers invoke l_addr + addend,
                # independently of a symbol provider. Use this object's LOAD
                # mapping, never a tool addend or an address in another DSO.
                if stride == 12:
                    entry = struct.unpack_from(order+'I', data, position+8)[0]
                else:
                    file_offset, start, files, _, _ = memory_loads[segment]
                    backed = min(4, max(0, start+files-target))
                    file_position = file_offset+target-start
                    initial = data[file_position:file_position+backed] if backed else b''
                    entry = int.from_bytes(initial+b'\0'*(4-backed),
                                           'little' if order == '<' else 'big')
                instruction = 2 if entry & 1 else 4
                entry &= ~1
                resolver_segment = bisect_right(memory_starts, entry)-1
                if entry % instruction:
                    irelative_error = 'unaligned ARM IRELATIVE resolver'
                elif (resolver_segment < 0 or entry+instruction > memory_spans[resolver_segment][1] or
                      not memory_executable[resolver_segment]):
                    irelative_error = 'ARM IRELATIVE resolver outside executable LOAD memory'
                elif entry+instruction > memory_loads[resolver_segment][1]+memory_loads[resolver_segment][2]:
                    resolver_image_error = 'ARM IRELATIVE resolver outside LOAD file image'
            # rtld.c relocates the interpreter itself with RTLD_BOOTSTRAP
            # before ordinary dependency relocation. ARM compiles out RELA,
            # NONE, DTPMOD32/DTPOFF32/TPOFF32 and IRELATIVE in that phase.
            # Apply this in addition to the normal gate; never infer bootstrap
            # compatibility from the later ordinary handler accepting a kind.
            if bootstrap:
                if stride == 12:
                    raise ValueError('unsupported ARM bootstrap RELA relocation table: '+label)
                if kind in (0, 17, 18, 19, 160):
                    raise ValueError('unsupported ARM bootstrap relocation kind '+str(kind)+': '+label)
                # do-rel.h handles the counted prefix before elf_machine_rel.
                # With HAVE_Z_COMBRELOC the latter has no RELATIVE case during
                # bootstrap. Use the original REL prefix address even when
                # JMPREL aliases its suffix; the ranges are combined above.
                if kind == 23 and not relative_start <= address+index*stride < relative_end:
                    uncounted_bootstrap_relative = True
                if symbol and kind != 23:
                    if (records is None or len(records) != dynsym_count-1 or
                            any(key not in records[symbol-1] for key in ('section', 'binding', 'value', 'kind'))):
                        bootstrap_symbol_error = 'ARM bootstrap relocation requires checked dynamic symbols'
                    else:
                        row = records[symbol-1]
                        # rtld.c's bootstrap RESOLVE_MAP never searches other
                        # objects. ARM explicitly writes zero only for these
                        # two kinds when a weak undefined symbol has value 0;
                        # ABS32/PC24/COPY/TLS_DESC do not share that exception.
                        if (row['section'] == 'UND' and not
                                (row['binding'] == 'WEAK' and row['value'] == 0 and kind in (21, 22))):
                            bootstrap_symbol_error = 'ARM bootstrap relocation references undefined symbol'
                        if row['kind'] == 'IFUNC' and row['section'] != 'UND':
                            # ARM elf_machine_rel invokes a defined IFUNC
                            # before its relocation switch, including COPY
                            # and TLS_DESC. rtld.c's bootstrap call does not
                            # skip IFUNC. Bound the local st_value, clearing
                            # only the Thumb state bit, without calling it.
                            entry = row['value']
                            width = 2 if entry & 1 else 4
                            entry &= ~1
                            segment = bisect_right(memory_starts, entry)-1
                            if entry % width:
                                bootstrap_ifunc_error = 'unaligned ARM bootstrap IFUNC resolver'
                            elif (segment < 0 or entry+width > memory_spans[segment][1] or
                                  not memory_executable[segment]):
                                bootstrap_ifunc_error = 'ARM bootstrap IFUNC resolver outside executable LOAD memory'
                            elif entry+width > memory_loads[segment][1]+memory_loads[segment][2]:
                                resolver_image_error = 'ARM bootstrap IFUNC resolver outside LOAD file image'
    # dynamic-link.h subtracts PLTRELSZ when the two ranges end together,
    # otherwise processing them independently (or joining adjacent ranges).
    # A prefix/interior/overhanging PLT repeats part of an ordinary table;
    # an oversized suffix can underflow the ordinary size. Never interpret
    # shared bytes using two formats or two different record boundaries.
    # Keep all original per-table errors ahead of this cross-table check.
    for index, (address, size, stride, _, label) in enumerate(tables):
        if not size:
            continue
        for other, other_size, other_stride, _, other_label in tables[index+1:]:
            if not other_size or address >= other+other_size or other >= address+size:
                continue
            if stride != other_stride:
                raise ValueError('overlapping relocation tables use different formats')
            # Construction puts REL/RELA before the only possible JMPREL.
            if (other_label != 'JMPREL' or label not in ('REL', 'RELA') or
                    other < address or other+other_size != address+size or
                    (other-address) % stride):
                raise ValueError('overlapping JMPREL is not a record-aligned relocation suffix')
    # RTLD_BOOTSTRAP unconditionally adds PLTRELSZ to ranges[0].size and
    # processes only ranges[0]; it does not retain a separate PLT start. A gap
    # or reversed disjoint range would read different bytes from those audited
    # above. Without DT_REL the start remains absolute zero, not D_PTR(JMPREL),
    # so refuse a missing anchor rather than assume a particular load bias.
    # The earlier overlap gate already proved alignment/bounds for a suffix.
    # Empty PLT adds no bytes and imposes no new anchor/adjacency requirement.
    if bootstrap and values.get(2, 0):
        if 17 not in values:
            raise ValueError('ARM bootstrap PLT requires REL range anchor')
        end = values[17]+values[18]
        if not (values[23] == end or
                (values[18] and values[23] >= values[17] and values[23]+values[2] == end)):
            raise ValueError('ARM bootstrap PLT is not contiguous with REL range')
    if uncounted_bootstrap_relative:
        raise ValueError('ARM bootstrap RELATIVE outside counted REL prefix')
    if bootstrap_symbol_error:
        raise ValueError(bootstrap_symbol_error)
    if bootstrap_ifunc_error:
        raise ValueError(bootstrap_ifunc_error)
    if irelative_error:
        raise ValueError(irelative_error)
    if resolver_image_error:
        raise ValueError(resolver_image_error)
    # Preserve all original per-record and cross-table errors before this
    # additional admission rule, even when a later record has the old error.
    if permission_error:
        raise ValueError(permission_error)


def check_resolver_storage(data, program_headers, bootstrap=False):
    """Bound ARM lazy-resolver storage selected by raw dynamic descriptors.

    glibc 2.25 ARM runtime setup reads/writes the three reserved PLT GOT words
    whenever DT_JMPREL is present and lazy binding is chosen, even for an empty
    relocation table. A declared DT_TLSDESC_GOT separately selects a word slot.
    Check the possible lazy path regardless of NOW flags; no execution policy
    or environment can waive this offline capacity gate. An unused PLTGOT is
    not assigned an invented size. Call after the conventional relocation gate.
    Potential setup writes also need W in the containing LOAD, with the same
    ordinary raw TEXTREL exemption as explicit relocations. The interpreter
    gets no temporary-mprotect exemption. Keep all original capacity errors
    before permission errors. This conservative possible-lazy-path gate does
    not interpret GOT contents, emulate load bias/page permissions/RELRO or
    certify runtime binding mode, resolver code or actual target loading.
    """
    values = {}
    for tag, value in _dynamic_entries(data):
        if tag in (3, 22, 23, 30, 0x6ffffef7):  # GOT, TEXTREL, JMPREL, FLAGS, TLS GOT
            if tag in values:
                raise ValueError('duplicate raw resolver storage descriptor')
            values[tag] = value
    spans = []
    if 23 in values:
        if 3 not in values:
            raise ValueError('ARM lazy PLT requires PLTGOT storage descriptor')
        spans.append((values[3], 12, 'PLTGOT'))
    if 0x6ffffef7 in values:
        spans.append((values[0x6ffffef7], 4, 'TLSDESC_GOT'))
    if not spans:
        return
    loads = _loads(program_headers, len(data))
    textrel = not bootstrap and (22 in values or bool(values.get(30, 0) & 4))
    permission_error = None
    for address, width, label in spans:
        if address % 4:
            raise ValueError('unaligned ARM resolver storage: '+label)
        containing = next((row for row in loads
                           if row[3] and row[1] <= address and address+width <= row[1]+row[3]), None)
        if containing is None:
            raise ValueError('ARM resolver storage outside LOAD memory: '+label)
        if 'W' not in containing[4] and not textrel:
            permission_error = 'ARM resolver storage in non-writable LOAD: '+label
    if permission_error:
        raise ValueError(permission_error)


def _file_mapping(loads, address, offset, size, label):
    touching = [load for load in loads if address < load[1] + load[3] and load[1] < address + size]
    if len(touching) != 1:
        raise ValueError('missing or ambiguous '+label+' LOAD mapping')
    load_offset, load_address, files, memory, flags = touching[0]
    if ('R' not in flags or address < load_address or address + size > load_address + files or
            offset != load_offset + address - load_address):
        raise ValueError(label+' section is not readable file-backed LOAD data')


def check_string_mapping(data, dynamic, section_headers, program_headers, version_text):
    """Bind the observed .dynstr to DT_STRTAB/STRSZ and readable file bytes.

    The existing audit uses conventional .dynsym metadata. Require its linked
    string table and version definitions/needs to use this same .dynstr. This
    deliberately conservative audit does not implement dynamic symbol lookup
    or prove that PT_DYNAMIC is loader-visible. Return the checked file extent
    for the raw string-reference check, never an address to dereference.
    """
    if data[:5] != b'\x7fELF\x01' or len(data) < 16 or data[5] not in (1, 2):
        raise ValueError('dynamic strings require ELF32 byte order')
    values = {}
    for tag, pattern, base in (('STRTAB', r'0x[0-9a-fA-F]+', 16), ('STRSZ', r'[0-9]+ \(bytes\)', 10)):
        rows = re.findall(r'\('+tag+r'\)\s+('+pattern+r')\s*$', dynamic, re.M)
        if dynamic.count('('+tag+')') != 1 or len(rows) != 1:
            raise ValueError('missing, duplicate or malformed dynamic string tag: '+tag)
        values[tag] = int(rows[0].split()[0], base)
        if not 0 < values[tag] <= 0xffffffff:
            raise ValueError('dynamic string tag outside ELF32: '+tag)
    sections = []
    for line in section_headers.splitlines():
        prefix = re.match(r'^\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)', line)
        if prefix is None or (prefix[2] not in ('.dynstr', '.dynsym') and
                               prefix[3] not in ('VERDEF', 'VERNEED')):
            continue
        row = re.fullmatch(r'\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)\s+'
            r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+'
            r'([0-9a-fA-F]+)\s+([A-Za-z]*)\s+([0-9]+)\s+([0-9]+)\s+([0-9]+)\s*', line)
        if row is None:
            raise ValueError('malformed dynamic string section metadata')
        sections.append(row)
    strings = [row for row in sections if row[2] == '.dynstr']
    symbols = [row for row in sections if row[2] == '.dynsym']
    if len(strings) != 1 or len(symbols) != 1:
        raise ValueError('missing or duplicate dynamic string/symbol section')
    row = strings[0]
    index = int(row[1])
    address, offset, size, entry = (int(row[n], 16) for n in range(4, 8))
    flags, link, info, alignment = row[8], int(row[9]), int(row[10]), int(row[11])
    if (row[3] != 'STRTAB' or 'A' not in flags or 'C' in flags or entry or link or info or
            not index or not size or max(address, offset, size, alignment) > 0xffffffff or
            address != values['STRTAB'] or size != values['STRSZ'] or
            offset+size > len(data) or address+size > 0x100000000 or
            (alignment > 1 and (alignment & (alignment-1) or address % alignment))):
        raise ValueError('inconsistent dynamic string section bounds or tags')
    if symbols[0][3] != 'DYNSYM' or int(symbols[0][9]) != index:
        raise ValueError('dynamic symbol/string section link mismatch')
    if any(int(record[9]) != index for record in sections if record[3] in ('VERDEF', 'VERNEED')):
        raise ValueError('version/string section link mismatch')
    # readelf's version declarations include their own linked section index.
    links = re.findall(r"Version (?:definition|needs) section '[^']+' contains [0-9]+ entr(?:y|ies):\n"
        r'\s*Addr: 0x[0-9a-fA-F]+\s+Offset: 0x[0-9a-fA-F]+\s+Link: ([0-9]+) \([^)]*\)', version_text)
    if any(int(value) != index for value in links):
        raise ValueError('version/string declaration link mismatch')
    _file_mapping(_loads(program_headers, len(data)), address, offset, size, 'dynamic string')
    if data[offset] != 0 or data[offset+size-1] != 0:
        raise ValueError('dynamic string table boundary must be null')
    return offset, size


def check_string_references(data, extent, references):
    """Check byte indices into the already mapped .dynstr, without repair.

    ELF string indices may name suffixes or the empty string; they need not
    point to the start of a separately stored string or to a UTF-8 boundary.
    Never let a tool's corruption placeholder stand in for a raw valid index.
    This checks bounds/termination, not name equivalence or symbol lookup.
    """
    offset, size = extent
    if not (0 <= offset <= len(data) and 0 < size <= len(data)-offset):
        raise ValueError('invalid dynamic string reference extent')
    for label, index in references:
        if type(index) is not int or not 0 <= index < size:
            raise ValueError('dynamic string index outside table: '+label)
        if data.find(b'\0', offset+index, offset+size) < 0:
            raise ValueError('unterminated dynamic string reference: '+label)


def check_dynamic_names(data, dynamic, string_extent, references):
    """Bind NEEDED/SONAME tool names to the already mapped raw references.

    Consume the ordered indices returned by check_dynamic_mapping, which stops
    at the first DT_NULL. Compare exact bytes, including the terminator, within
    the checked .dynstr; do not decode, normalize or repair raw library names.
    Suffix/empty indices retain string-table semantics. Dependency admission
    and resolution remain the caller's original policy, not a loader claim.
    """
    check_string_references(data, string_extent, references)
    labels = {'NEEDED': (1, 'Shared library: '), 'SONAME': (14, 'Library soname: ')}
    tool = []
    for line in dynamic.splitlines():
        label = re.search(r'\(([^()]*)\)', line)
        if label is None or label[1] not in labels:
            continue
        tag, description = labels[label[1]]
        row = re.fullmatch(r'\s*(?:(0x[0-9a-fA-F]+)\s+)?\('+label[1]+r'\)\s+'
            r'(?:'+description+r')?\[([^\]\r\n]*)\]\s*', line)
        if row is None or (row[1] and int(row[1], 16) != tag):
            raise ValueError('malformed audited dynamic name: '+label[1])
        tool.append(('DT_'+label[1], row[2].encode('utf-8')+b'\0'))
    if len(tool) != len(references):
        raise ValueError('dynamic name raw/tool count mismatch')
    offset, size = string_extent
    for (label, index), (tool_label, name) in zip(references, tool):
        # Bound the comparison by the tool name, avoiding an additional full
        # suffix scan for every repeated reference into a large string table.
        if (label != tool_label or len(name) > size-index or
                data[offset+index:offset+index+len(name)] != name):
            raise ValueError('dynamic name raw/tool content mismatch: '+label)


def check_symbol_names(data, string_extent, symbol_references, records):
    """Bind tool base names to checked st_name bytes before aggregate admission.

    A tool version decoration is not part of st_name. Compare exact raw names
    first (including literal @), then the base before a nonempty @/@@ suffix.
    This does not validate that suffix against VERSYM/VERDEF/VERNEED. Keep that
    limitation separate from the base-name check; never repair names or decode
    raw bytes with replacement characters. Consume only the existing extents.
    For unnamed LOCAL SECTION entries readelf prints the section's name; these
    numbered local entries cannot supply an external definition or reference.
    """
    if len(symbol_references) != len(records)+1:
        raise ValueError('dynamic symbol raw/tool name count mismatch')
    check_string_references(data, string_extent, symbol_references)
    offset, size = string_extent
    names = {}
    for number, ((_, index), record) in enumerate(zip(symbol_references[1:], records), 1):
        if index not in names:
            names[index] = data[offset+index:data.find(b'\0', offset+index, offset+size)]
        raw = names[index]
        if (not raw and record.get('kind') == 'SECTION' and record.get('binding') == 'LOCAL' and
                str(record.get('section', '')).isdigit() and int(record['section']) > 0):
            continue
        tool = record['name'].encode('utf-8')
        decorated = re.fullmatch(rb'([^@]+)@@?([^@]+)', tool)
        if tool != raw and not (decorated and decorated[1] == raw):
            raise ValueError('dynamic symbol raw/tool base name mismatch: '+str(number))


def check_symbol_mapping(data, dynamic, section_headers, program_headers, dynsym_count, *, records=None):
    """Bind the audited DYNSYM extent to DT_SYMTAB/SYMENT and readable bytes.

    Return raw st_name references for the common string-table bounds check.
    When tool records are supplied, bind their non-name fields to the same raw
    entries before using their export/reference policy. Names/version suffixes,
    section contents and relocation/loader binding remain separate checks.
    """
    if data[:5] != b'\x7fELF\x01' or len(data) < 16 or data[5] not in (1, 2):
        raise ValueError('dynamic symbols require ELF32 byte order')
    if type(dynsym_count) is not int or not 1 <= dynsym_count <= 65536:
        raise ValueError('invalid dynamic symbol count')
    values = {}
    for tag, pattern, base in (('SYMTAB', r'0x[0-9a-fA-F]+', 16), ('SYMENT', r'[0-9]+ \(bytes\)', 10)):
        rows = re.findall(r'\('+tag+r'\)\s+('+pattern+r')\s*$', dynamic, re.M)
        if dynamic.count('('+tag+')') != 1 or len(rows) != 1:
            raise ValueError('missing, duplicate or malformed dynamic symbol tag: '+tag)
        values[tag] = int(rows[0].split()[0], base)
    if not 0 < values['SYMTAB'] <= 0xffffffff or values['SYMENT'] != 16:
        raise ValueError('invalid ELF32 dynamic symbol pointer or entry size')
    symbols, strings = [], []
    for line in section_headers.splitlines():
        prefix = re.match(r'^\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)', line)
        if prefix is None or (prefix[2] not in ('.dynsym', '.dynstr') and prefix[3] != 'DYNSYM'):
            continue
        row = re.fullmatch(r'\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)\s+'
            r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+'
            r'([0-9a-fA-F]+)\s+([A-Za-z]*)\s+([0-9]+)\s+([0-9]+)\s+([0-9]+)\s*', line)
        if row is None:
            raise ValueError('malformed dynamic symbol section metadata')
        (strings if row[2] == '.dynstr' else symbols).append(row)
    if len(symbols) != 1 or len(strings) != 1:
        raise ValueError('missing or duplicate dynamic symbol/string section')
    row = symbols[0]
    address, offset, size, entry = (int(row[n], 16) for n in range(4, 8))
    flags, link, info, alignment = row[8], int(row[9]), int(row[10]), int(row[11])
    if (row[2] != '.dynsym' or row[3] != 'DYNSYM' or not int(row[1]) or
            'A' not in flags or 'C' in flags or entry != 16 or size != dynsym_count*16 or
            link != int(strings[0][1]) or not link or not 1 <= info <= dynsym_count or
            max(address, offset, size, alignment) > 0xffffffff or
            address != values['SYMTAB'] or offset+size > len(data) or address+size > 0x100000000 or
            alignment < 4 or alignment & (alignment-1) or address % alignment or offset % alignment):
        raise ValueError('inconsistent dynamic symbol section bounds, count or tags')
    _file_mapping(_loads(program_headers, len(data)), address, offset, size, 'dynamic symbol')
    if any(data[offset:offset+16]):
        raise ValueError('dynamic null symbol bytes must be zero')
    order = '<' if data[5] == 1 else '>'
    raw = list(struct.iter_unpack(order+'IIIBBH', data[offset:offset+size]))
    if records is not None:
        if len(records) != dynsym_count-1:
            raise ValueError('dynamic symbol raw/tool count mismatch')
        kinds = {'NOTYPE': 0, 'OBJECT': 1, 'FUNC': 2, 'SECTION': 3,
                 'FILE': 4, 'COMMON': 5, 'TLS': 6, 'IFUNC': 10}
        bindings = {'LOCAL': 0, 'GLOBAL': 1, 'WEAK': 2, 'UNIQUE': 10}
        visibility = {'DEFAULT': 0, 'INTERNAL': 1, 'HIDDEN': 2, 'PROTECTED': 3}
        special = {'UND': 0, 'ABS': 0xfff1, 'COM': 0xfff2}
        for number, (entry, record) in enumerate(zip(raw[1:], records), 1):
            _, value, length, info_byte, other, section = entry
            expected_section = special.get(record['section'])
            if expected_section is None and record['section'].isdecimal():
                expected_section = int(record['section'])
            if (value != record['value'] or length != record['size'] or
                    info_byte >> 4 != bindings.get(record['binding']) or
                    info_byte & 15 != kinds.get(record['kind']) or
                    other & 3 != visibility.get(record['visibility']) or section != expected_section):
                raise ValueError('dynamic symbol raw/tool fields mismatch: '+str(number))
    return [('symbol '+str(number), record[0]) for number, record in enumerate(raw)]


def check_dynamic_mapping(data, section_headers, program_headers):
    """Bind the audited .dynamic section to the file-backed PT_DYNAMIC.

    A section-based tool view alone can survive a missing or redirected program
    header. Require one conventional table with identical extents, inside one
    readable LOAD, and a bounded raw DT_NULL. This is a conservative offline
    layout check, not a loader, relocation or dynamic-tag semantics validator.
    """
    if data[:5] != b'\x7fELF\x01' or len(data) < 16 or data[5] not in (1, 2):
        raise ValueError('dynamic mapping requires ELF32 byte order')
    segments = []
    for line in program_headers.splitlines():
        if not re.match(r'^\s*DYNAMIC\b', line):
            continue
        row = re.fullmatch(r'\s*DYNAMIC\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+'
            r'(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+'
            r'([RWE ]+)\s+(0x[0-9a-fA-F]+)\s*', line)
        if row is None:
            raise ValueError('malformed dynamic program header')
        offset, address, physical, files, memory = (int(row[n], 16) for n in range(1, 6))
        flags, alignment = row[6].replace(' ', ''), int(row[7], 16)
        if (max(offset, address, physical, files, memory, alignment) > 0xffffffff or
                not files or files % 8 or memory != files or offset+files > len(data) or
                address+memory > 0x100000000 or 'R' not in flags or
                len(set(flags)) != len(flags) or
                (alignment > 1 and (alignment & (alignment-1) or
                                    address % alignment != offset % alignment))):
            raise ValueError('invalid dynamic program header bounds or alignment')
        segments.append((offset, address, files))
    if len(segments) != 1:
        raise ValueError('missing or duplicate dynamic program header')
    tables, strings = [], []
    for line in section_headers.splitlines():
        prefix = re.match(r'^\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)', line)
        if prefix is None or (prefix[2] not in ('.dynamic', '.dynstr') and prefix[3] != 'DYNAMIC'):
            continue
        row = re.fullmatch(r'\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)\s+'
            r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+'
            r'([0-9a-fA-F]+)\s+([A-Za-z]*)\s+([0-9]+)\s+([0-9]+)\s+([0-9]+)\s*', line)
        if row is None:
            raise ValueError('malformed dynamic section metadata')
        (strings if row[2] == '.dynstr' else tables).append(row)
    if len(tables) != 1 or len(strings) != 1:
        raise ValueError('missing or duplicate dynamic section')
    row = tables[0]
    address, offset, size, entry = (int(row[n], 16) for n in range(4, 8))
    flags, link, info, alignment = row[8], int(row[9]), int(row[10]), int(row[11])
    if (row[2] != '.dynamic' or row[3] != 'DYNAMIC' or not int(row[1]) or
            'A' not in flags or 'C' in flags or entry != 8 or info or
            link != int(strings[0][1]) or not link or
            max(address, offset, size, alignment) > 0xffffffff or
            (offset, address, size) != segments[0] or
            alignment < 4 or alignment & (alignment-1) or address % alignment or offset % alignment):
        raise ValueError('dynamic section/program header mismatch')
    _file_mapping(_loads(program_headers, len(data)), address, offset, size, 'dynamic table')
    order = '<' if data[5] == 1 else '>'
    references = []
    for tag, value in struct.iter_unpack(order+'II', data[offset:offset+size]):
        if tag == 0:
            return references
        if tag in (1, 14):  # DT_NEEDED and DT_SONAME; paths are forbidden upstream.
            references.append(('DT_NEEDED' if tag == 1 else 'DT_SONAME', value))
    raise ValueError('dynamic table lacks bounded DT_NULL')


def check_sysv_hash(data, dynamic, section_headers, program_headers, dynsym_count):
    """Check a declared ELF32 DT_HASH layout and bounded chain topology.

    GNU-hash-only files remain outside this check. Neither table topology nor
    section symbols prove that a name is reachable through the loader's lookup.
    Reuse the original LOAD check; do not load ELF or repair corrupt indices.
    """
    tags = re.findall(r'\(HASH\)\s+(0x[0-9a-fA-F]+)\s*$', dynamic, re.M)
    sections, symbols = [], []
    for line in section_headers.splitlines():
        prefix = re.match(r'^\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)', line)
        if prefix is None or (prefix[2] not in ('.hash', '.dynsym') and prefix[3] != 'HASH'):
            continue
        row = re.fullmatch(r'\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)\s+'
            r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+'
            r'([0-9a-fA-F]+)\s+([A-Za-z]*)\s+([0-9]+)\s+([0-9]+)\s+([0-9]+)\s*', line)
        if row is None:
            raise ValueError('malformed SysV hash section metadata')
        (symbols if row[2] == '.dynsym' else sections).append(row)
    if not dynamic.count('(HASH)') and not sections:
        return
    if dynamic.count('(HASH)') != 1 or len(tags) != 1 or len(sections) != 1 or len(symbols) != 1:
        raise ValueError('missing, duplicate or malformed SysV hash tag/section')
    if data[:5] != b'\x7fELF\x01' or len(data) < 16 or data[5] not in (1, 2):
        raise ValueError('SysV hash requires ELF32 byte order')
    if type(dynsym_count) is not int or not 1 <= dynsym_count <= 65536:
        raise ValueError('invalid SysV hash symbol count')
    row = sections[0]
    address, offset, size, entry = (int(row[n], 16) for n in range(4, 8))
    flags, link, info, alignment = row[8], int(row[9]), int(row[10]), int(row[11])
    if (row[2] != '.hash' or row[3] != 'HASH' or not int(row[1]) or
            symbols[0][3] != 'DYNSYM' or 'A' not in flags or 'C' in flags or
            entry != 4 or info or link != int(symbols[0][1]) or not link or
            max(address, offset, size, alignment) > 0xffffffff or
            not 0 < address == int(tags[0], 16) or size < 16 or size % 4 or
            offset+size > len(data) or address+size > 0x100000000 or
            alignment < 4 or alignment & (alignment-1) or address % alignment or offset % alignment):
        raise ValueError('inconsistent SysV hash section bounds, link or tag')
    _file_mapping(_loads(program_headers, len(data)), address, offset, size, 'SysV hash')
    order = '<' if data[5] == 1 else '>'
    buckets, count = struct.unpack_from(order+'II', data, offset)
    if not buckets or count != dynsym_count or size != 8+4*(buckets+count):
        raise ValueError('SysV hash bucket/chain count or extent mismatch')
    chain_offset = offset+8+4*buckets
    chains = [word[0] for word in struct.iter_unpack(order+'I', data[chain_offset:offset+size])]
    if chains[0] or any(index >= count for index in chains):
        raise ValueError('SysV hash chain index outside symbols or nonzero null chain')
    for (index,) in struct.iter_unpack(order+'I', data[offset+8:chain_offset]):
        if index >= count:
            raise ValueError('SysV hash bucket index outside symbols')
    # Three colours visit every chain once, including unreachable records.
    # Avoid recursive traversal and quadratic walks on long shared tails.
    colours = bytearray(count)
    colours[0] = 2
    for start in range(1, count):
        current = start
        while colours[current] == 0:
            colours[current] = 1
            current = chains[current]
        if colours[current] == 1:
            raise ValueError('SysV hash chain cycle')
        current = start
        while colours[current] == 1:
            colours[current] = 2
            current = chains[current]
    return dict(order=order, buckets=buckets, symbol_count=count,
                bucket_offset=offset+8, chain_offset=chain_offset)


def sysv_name_hash(name):
    """ELF/SysV hash over unsigned bytes (also used for version names)."""
    value = 0
    for byte in name:
        value = ((value << 4) + byte) & 0xffffffff
        high = value & 0xf0000000
        value = (value ^ (high >> 24)) & ~high
    return value


def check_sysv_hash_names(data, layout, string_extent, symbol_references):
    """Check name/bucket membership of the validated reachable SysV chains.

    This does not require all symbols to be included, decide export eligibility,
    resolve duplicate versions/interposition or simulate relocations/the loader.
    Unreferenced chains remain outside this name check, but the layout check
    already validated their bounds and termination. Each reached symbol is
    visited once; shared tails cannot cause quadratic bucket walks.
    Return the validated per-symbol bucket owners for the caller's export
    coverage policy; -1 means not reachable, including the null symbol.
    """
    if layout is None:
        return
    if len(symbol_references) != layout['symbol_count']:
        raise ValueError('SysV hash names require complete symbol references')
    check_string_references(data, string_extent, symbol_references)
    offset, size = string_extent
    word = lambda position: struct.unpack_from(layout['order']+'I', data, position)[0]
    owners = [-1]*layout['symbol_count']
    cache = {}
    for bucket in range(layout['buckets']):
        number = word(layout['bucket_offset']+4*bucket)
        while number:
            if owners[number] != -1:
                if owners[number] != bucket:
                    raise ValueError('SysV hash symbol shared by different buckets')
                break
            index = symbol_references[number][1]
            if index not in cache:
                end = data.find(b'\0', offset+index, offset+size)
                cache[index] = sysv_name_hash(memoryview(data)[offset+index:end])
            if cache[index] % layout['buckets'] != bucket:
                raise ValueError('SysV hash name belongs to a different bucket')
            owners[number] = bucket
            number = word(layout['chain_offset']+4*number)
    return owners


def check_gnu_hash(data, dynamic, section_headers, program_headers, dynsym_count):
    """Check declared ELF32 GNU hash extents and bounded bucket chains.

    This conventional-table audit checks layout, not bloom bits, name hashes
    or actual loader lookup. Empty tables may omit all chain words even when
    undefined symbols follow symoffset. Nonempty tables cover the dynsym tail.
    """
    tags = re.findall(r'\(GNU_HASH\)\s+(0x[0-9a-fA-F]+)\s*$', dynamic, re.M)
    sections, symbols = [], []
    for line in section_headers.splitlines():
        prefix = re.match(r'^\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)', line)
        if prefix is None or (prefix[2] not in ('.gnu.hash', '.dynsym') and prefix[3] != 'GNU_HASH'):
            continue
        row = re.fullmatch(r'\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)\s+'
            r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+'
            r'([0-9a-fA-F]+)\s+([A-Za-z]*)\s+([0-9]+)\s+([0-9]+)\s+([0-9]+)\s*', line)
        if row is None:
            raise ValueError('malformed GNU hash section metadata')
        (symbols if row[2] == '.dynsym' else sections).append(row)
    if not dynamic.count('(GNU_HASH)') and not sections:
        return
    if dynamic.count('(GNU_HASH)') != 1 or len(tags) != 1 or len(sections) != 1 or len(symbols) != 1:
        raise ValueError('missing, duplicate or malformed GNU hash tag/section')
    if data[:5] != b'\x7fELF\x01' or len(data) < 16 or data[5] not in (1, 2):
        raise ValueError('GNU hash requires ELF32 byte order')
    if type(dynsym_count) is not int or not 1 <= dynsym_count <= 65536:
        raise ValueError('invalid GNU hash symbol count')
    row = sections[0]
    address, offset, size, entry = (int(row[n], 16) for n in range(4, 8))
    flags, link, info, alignment = row[8], int(row[9]), int(row[10]), int(row[11])
    if (row[2] != '.gnu.hash' or row[3] != 'GNU_HASH' or not int(row[1]) or
            symbols[0][3] != 'DYNSYM' or 'A' not in flags or 'C' in flags or
            entry != 4 or info or link != int(symbols[0][1]) or not link or
            max(address, offset, size, alignment) > 0xffffffff or
            not 0 < address == int(tags[0], 16) or size < 24 or size % 4 or
            offset+size > len(data) or address+size > 0x100000000 or
            alignment < 4 or alignment & (alignment-1) or address % alignment or offset % alignment):
        raise ValueError('inconsistent GNU hash section bounds, link or tag')
    _file_mapping(_loads(program_headers, len(data)), address, offset, size, 'GNU hash')
    order = '<' if data[5] == 1 else '>'
    buckets, first, bloom, shift = struct.unpack_from(order+'4I', data, offset)
    prefix_size = 16+4*(bloom+buckets)
    if (not buckets or not 1 <= first <= dynsym_count or not bloom or bloom & (bloom-1) or
            shift >= 32 or prefix_size > size):
        raise ValueError('invalid GNU hash header counts, shift or extent')
    # Validate the extent before slicing/iterating attacker-controlled counts.
    chain_count = (size-prefix_size)//4
    bucket_offset, chain_offset = offset+16+4*bloom, offset+prefix_size
    starts = set()
    for (index,) in struct.iter_unpack(order+'I', data[bucket_offset:chain_offset]):
        if index:
            if not first <= index < dynsym_count:
                raise ValueError('GNU hash bucket index outside symbol tail')
            if index in starts:
                raise ValueError('GNU hash duplicate bucket chain')
            starts.add(index)
    if not starts:
        if chain_count:
            raise ValueError('GNU hash empty buckets have unreferenced chains')
    elif chain_count != dynsym_count-first:
        raise ValueError('GNU hash chain extent disagrees with symbol tail')
    # Every bucket owns one disjoint contiguous chain; all serialized tail
    # words must belong to it, ending before the next bucket's start. One pass
    # bounds work by section bytes, even for many buckets or a 65535-word tail.
    beginning, groups = True, 0
    for index, (value,) in enumerate(struct.iter_unpack(order+'I', data[chain_offset:offset+size]), first):
        if beginning != (index in starts):
            raise ValueError('GNU hash bucket boundary or chain terminator mismatch')
        if beginning:
            groups += 1
        beginning = bool(value & 1)
    if not beginning or groups != len(starts):
        raise ValueError('GNU hash unterminated bucket chain')
    return dict(order=order, buckets=buckets, first=first, bloom=bloom, shift=shift,
                bloom_offset=offset+16, bucket_offset=bucket_offset,
                chain_offset=chain_offset, chain_count=chain_count, symbol_count=dynsym_count)


def gnu_name_hash(name):
    """32-bit GNU hash over unsigned name bytes, without text decoding."""
    value = 5381
    for byte in name:
        value = (value*33 + byte) & 0xffffffff
    return value


def check_gnu_hash_names(data, layout, string_extent, symbol_references):
    """Check names in the validated serialized GNU tail against its lookup data.

    Consume only the original layout/string/symbol checks' evidence. This does
    not decide which symbols should have been included in the tail, perform
    version/visibility/interposition resolution, apply relocations or load ELF.
    Bloom false positives and the valid no-chain table remain permitted.
    """
    if layout is None or not layout['chain_count']:
        return
    if len(symbol_references) != layout['symbol_count']:
        raise ValueError('GNU hash names require complete symbol references')
    check_string_references(data, string_extent, symbol_references)
    offset, size = string_extent
    order = layout['order']
    word = lambda position: struct.unpack_from(order+'I', data, position)[0]
    cache = {}
    bucket = None
    beginning = True
    for number in range(layout['first'], layout['symbol_count']):
        index = symbol_references[number][1]
        if index not in cache:
            end = data.find(b'\0', offset+index, offset+size)
            cache[index] = gnu_name_hash(memoryview(data)[offset+index:end])
        hashed = cache[index]
        chain = word(layout['chain_offset']+4*(number-layout['first']))
        if (chain & ~1) != (hashed & ~1):
            raise ValueError('GNU hash chain/name hash mismatch')
        actual_bucket = hashed % layout['buckets']
        if beginning:
            bucket = actual_bucket
            if word(layout['bucket_offset']+4*bucket) != number:
                raise ValueError('GNU hash name/bucket start mismatch')
        elif bucket != actual_bucket:
            raise ValueError('GNU hash name belongs to a different bucket')
        bloom_word = word(layout['bloom_offset']+4*((hashed//32) & (layout['bloom']-1)))
        mask = (1 << (hashed % 32)) | (1 << ((hashed >> layout['shift']) % 32))
        if bloom_word & mask != mask:
            raise ValueError('GNU hash bloom omits name bits')
        beginning = bool(chain & 1)


def check_mapping(version_text, section_headers, program_headers, file_size):
    """Bind declared version extents to one readable file-backed LOAD.

    C-locale ELF32 readelf metadata only; not an ELF loader. Refuse ambiguous
    overlapping LOAD spans rather than selecting a mapping.
    """
    loads = _loads(program_headers, file_size)

    observed = {}
    for match in re.finditer(r"Version (symbols|definition|needs) section '([^']+)' contains ([0-9]+) entr(?:y|ies):\n"
            r'\s*Addr: (0x[0-9a-fA-F]+)\s+Offset: (0x[0-9a-fA-F]+)\s+Link: ([0-9]+) \([^)]*\)', version_text):
        kind, name, count, address, offset, link = match.groups()
        if name in observed:
            raise ValueError('duplicate version mapping section')
        observed[name] = (kind, int(count), int(address, 16), int(offset, 16), int(link))
    if not observed:
        raise ValueError('version mapping declarations missing')
    types = {'symbols': 'VERSYM', 'definition': 'VERDEF', 'needs': 'VERNEED'}
    found, extents = set(), {}
    for line in section_headers.splitlines():
        prefix = re.match(r'^\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)', line)
        if prefix is None or (prefix[2] not in observed and prefix[3] not in types.values()):
            continue
        row = re.fullmatch(r'\s*\[\s*([0-9]+)\]\s+(\S+)\s+(\S+)\s+'
            r'([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+'
            r'([0-9a-fA-F]+)\s+([A-Za-z]*)\s+([0-9]+)\s+([0-9]+)\s+([0-9]+)\s*', line)
        if row is None or row[2] not in observed or row[2] in found:
            raise ValueError('malformed or duplicate version section mapping')
        name = row[2]
        kind, count, expected_address, expected_offset, link = observed[name]
        address, offset, size, entry_size = (int(row[n], 16) for n in range(4, 8))
        flags, actual_link, info, alignment = row[8], int(row[9]), int(row[10]), int(row[11])
        if (row[3] != types[kind] or 'A' not in flags or 'C' in flags or
                address != expected_address or offset != expected_offset or actual_link != link or
                not size or max(address, offset, size, entry_size, alignment) > 0xffffffff or
                offset + size > file_size or address + size > 0x100000000 or
                (alignment > 1 and (alignment & (alignment - 1) or address % alignment)) or
                (kind == 'symbols' and (entry_size != 2 or size != count * 2)) or
                (kind != 'symbols' and info != count)):
            raise ValueError('inconsistent version section mapping or bounds')
        _file_mapping(loads, address, offset, size, 'version')
        found.add(name)
        extents[kind] = (offset, size, count)
    if found != set(observed):
        raise ValueError('version section mapping missing')
    return extents


def check_record_chains(data, extents, *, include_records=False, include_record_offsets=False):
    """Check raw Verdef/Verneed and auxiliary traversal inside mapped sections.

    Consume only extents returned by check_mapping. Optionally retain the raw
    fields for check_record_metadata without traversing the tables twice.
    Return raw name references for the common string-table check. Never follows a raw
    offset outside its original section, including the normally elided final
    next pointers. This does not implement string lookup or an ELF loader.
    """
    if data[:5] != b'\x7fELF\x01' or len(data) < 16 or data[5] not in (1, 2):
        raise ValueError('version records require ELF32 byte order')
    order = '<' if data[5] == 1 else '>'
    references, records = [], {'definition': [], 'needs': []}
    offsets = {'definition': [], 'needs': []}
    for kind in ('definition', 'needs'):
        if kind not in extents:
            continue
        offset, size, count = extents[kind]
        if not (0 <= offset <= len(data) and 0 < size <= len(data)-offset and
                1 <= count <= 65536):
            raise ValueError('invalid version record section extent')
        section = memoryview(data)[offset:offset+size]
        main_size, aux_size = (20, 8) if kind == 'definition' else (16, 16)
        intervals, starts = [], set()

        def read(position, fmt, length):
            if position < 0 or position % 4 or position + length > size:
                raise ValueError('version record outside section or unaligned')
            if position in starts:
                raise ValueError('overlapping version records')
            starts.add(position)
            intervals.append((position, position+length))
            return struct.unpack_from(order+fmt, section, position)

        def advance(position, delta, length, last):
            if last:
                if delta:
                    raise ValueError('version record terminal next must be zero')
                return 0
            if delta < length:
                raise ValueError('version record chain ends early or overlaps')
            target = position + delta
            if target % 4 or target + length > size:
                raise ValueError('version record next outside section or unaligned')
            return target

        position = 0
        for number in range(count):
            if kind == 'definition':
                revision, flags, ndx, aux_count, hashed, aux_delta, delta = read(position, 'HHHHIII', main_size)
            else:
                revision, aux_count, name, aux_delta, delta = read(position, 'HHIII', main_size)
                references.append(('version provider', name))
            if revision != 1 or not 1 <= aux_count <= min(32767, size // aux_size):
                raise ValueError('invalid version record revision or auxiliary count')
            # aux offsets are relative to the main record; auxiliary next is
            # relative to the current auxiliary record, not the section start.
            if aux_delta < main_size:
                raise ValueError('version auxiliary overlaps main record')
            auxiliary = position + aux_delta
            names, requirements, auxiliary_offsets = [], [], []
            for index in range(aux_count):
                auxiliary_offsets.append(auxiliary)
                values = read(auxiliary, 'II' if kind == 'definition' else 'IHHII', aux_size)
                references.append(('version '+kind+' name', values[0] if kind == 'definition' else values[3]))
                if include_records:
                    if kind == 'definition':
                        names.append(values[0])
                    else:
                        requirements.append((values[2], values[1], values[0], values[3]))
                auxiliary = advance(auxiliary, values[-1], aux_size, index == aux_count-1)
            if include_records:
                records[kind].append((ndx, flags, hashed, names[0], names[1:]) if kind == 'definition'
                                     else (name, requirements))
            # readelf elides the first Verdaux (the definition's own name).
            # All displayed offsets are relative to the original section.
            offsets[kind].append((position, auxiliary_offsets[1:] if kind == 'definition'
                                 else auxiliary_offsets))
            position = advance(position, delta, main_size, number == count-1)
        intervals.sort()
        if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
            raise ValueError('overlapping version records')
    if include_record_offsets:
        records['offsets'] = offsets
    return (references, records) if include_records else references


def check_record_metadata(data, string_extent, records, expected):
    """Compare captured raw version fields/names with the unique tool parser.

    Counts and ordering are carried by the main/auxiliary lists; revisions and
    all links were checked by the original traversal. Resolve only checked raw
    string indices, compare exact bytes, and retain full index/flag/hash words.
    Rendered record offsets, symbol decorations and loader lookup are separate.
    """
    references = []
    for _, _, _, name, parents in records['definition']:
        references.extend(('version definition name', index) for index in [name, *parents])
    for provider, needs in records['needs']:
        references.append(('version provider', provider))
        references.extend(('version needs name', row[3]) for row in needs)
    check_string_references(data, string_extent, references)
    offset, size = string_extent
    def name(index):
        return data[offset+index:data.find(b'\0', offset+index, offset+size)]
    actual = {
        'definition': [(ndx, flags, hashed, name(index), [name(parent) for parent in parents])
                       for ndx, flags, hashed, index, parents in records['definition']],
        'needs': [(name(provider), [(ndx, flags, hashed, name(index))
                                   for ndx, flags, hashed, index in needs])
                  for provider, needs in records['needs']]}
    wanted = {
        'definition': [(ndx, flags, hashed, label.encode('utf-8'), [p.encode('utf-8') for p in parents])
                       for ndx, flags, hashed, label, parents in expected['definition']],
        'needs': [(provider.encode('utf-8'), [(ndx, flags, hashed, label.encode('utf-8'))
                                            for ndx, flags, hashed, label in needs])
                  for provider, needs in expected['needs']]}
    for kind in ('definition', 'needs'):
        if actual[kind] != wanted[kind]:
            raise ValueError('version record raw/tool metadata mismatch: '+kind)


def check_record_offsets(records, expected):
    """Compare section-relative display positions with the original raw walk.

    The first Verdaux has no display row; parent and all Vernaux rows do.
    Never infer positions from packed sizes: valid chains may contain gaps.
    """
    if records['offsets'] != expected:
        raise ValueError('version record raw/tool offset mismatch')


def elf_hash(name):
    """ELF/SysV name hash used by vd_hash/vna_hash, not the GNU hash table."""
    return sysv_name_hash(name.encode('utf-8'))


def _check_hashes(text, definitions, needs):
    """Cross-check objdump -p version records against readelf's declarations.

    Ignore unrelated private headers, but require exact, complete version blocks.
    Parents are declaration metadata, never additional hash-bearing definitions.
    """
    seen, current, provider = set(), None, None
    actual_definitions, actual_needs, providers = [], [], []
    for raw in text.splitlines():
        line = raw.strip()
        if line in ('Version definitions:', 'Version References:'):
            if line in seen:
                raise ValueError('duplicate version hash metadata block')
            seen.add(line)
            current, provider = line, None
            continue
        if not line or line.startswith('private flags ='):
            current = None
            continue
        if current == 'Version definitions:':
            row = re.fullmatch(r'([0-9]+) (0x[0-9a-fA-F]+) (0x[0-9a-fA-F]{1,8}) (\S+)', line)
            if row:
                ndx, flags, hashed, name = row.groups()
                if int(hashed, 16) != elf_hash(name):
                    raise ValueError('version name hash mismatch: '+name)
                actual_definitions.append((int(ndx), int(flags, 16), name, []))
            elif raw.startswith('\t') and actual_definitions and re.fullmatch(r'\S+(?:\s+\S+)*', line):
                actual_definitions[-1][3].extend(line.split())
            else:
                raise ValueError('malformed version definition hash metadata')
        elif current == 'Version References:':
            header = re.fullmatch(r'required from (\S+):', line)
            row = re.fullmatch(r'(0x[0-9a-fA-F]{1,8}) (0x[0-9a-fA-F]+) ([0-9]+) (\S+)', line)
            if header:
                provider = header[1]
                providers.append(provider)
            elif row and provider:
                hashed, flags, ndx, name = row.groups()
                if int(hashed, 16) != elf_hash(name):
                    raise ValueError('version name hash mismatch: '+name)
                actual_needs.append((provider, int(ndx), int(flags, 16), name))
            else:
                raise ValueError('malformed version requirement hash metadata')
    if (actual_definitions != definitions or actual_needs != needs or
            providers != list(dict.fromkeys(row[0] for row in needs)) or
            ('Version definitions:' in seen) != bool(definitions) or
            ('Version References:' in seen) != bool(needs)):
        raise ValueError('version hash metadata/declaration mismatch')


def _check_symbol_indices(count, lines, definitions, needs, dynsym_count):
    """Validate the complete readelf versym listing, not loader resolution.

    GNU readelf prints row offsets and indices in hex; declaration indices are
    decimal. The `h` suffix is the separate 0x8000 non-default-version bit.
    An optional independently parsed dynsym count includes the null symbol.
    """
    if dynsym_count is not None and (type(dynsym_count) is not int or
            not 1 <= dynsym_count <= 65536 or count != dynsym_count):
        raise ValueError('version symbols/dynsym count mismatch')
    names = {0: '*local*', 1: '*global*'}
    names.update((ndx, name) for ndx, _, name, _ in definitions if ndx != 1)
    names.update((ndx, name) for _, ndx, _, name in needs)
    seen, indices = 0, []
    for line in lines:
        row = re.fullmatch(r'([0-9a-fA-F]+):\s+(.+)', line)
        if row is None or int(row[1], 16) != seen:
            raise ValueError('invalid version symbol row offset')
        values, remaining = [], row[2]
        while remaining:
            if len(values) == 4:
                raise ValueError('extra version symbol row entries')
            entry = re.match(r'([0-9a-fA-F]{1,4})(h?)\s*\(([^\s()]+)\)(?:\s+|$)', remaining)
            if entry is None:
                raise ValueError('malformed version symbol index metadata')
            ndx, hidden, name = int(entry[1], 16), bool(entry[2]), entry[3]
            if ndx > 32767 or ndx not in names or names[ndx] != name:
                raise ValueError('undeclared or inconsistent version symbol index')
            if (seen + len(values) == 0 and (ndx != 0 or hidden)) or (ndx < 2 and hidden):
                raise ValueError('invalid reserved version symbol index')
            values.append(ndx)
            indices.append(ndx | (0x8000 if hidden else 0))
            remaining = remaining[entry.end():]
        if len(values) != min(4, count - seen):
            raise ValueError('incomplete or extra version symbol row')
        seen += len(values)
    if seen != count:
        raise ValueError('incomplete version symbol metadata')
    return indices


def check_symbol_versions(data, extents, indices):
    """Bind the validated tool indices, including the hidden bit, to VERSYM.

    Only consumes original mapped extents and the existing parser's output.
    This does not bind version names/definitions or decorated symbol names,
    select a provider, resolve relocations or establish loader behavior.
    """
    extent = extents.get('symbols')
    if extent is None:
        if indices is not None:
            raise ValueError('version symbol raw/tool table presence mismatch')
        return
    if indices is None:
        raise ValueError('version symbol raw/tool table presence mismatch')
    if data[:5] != b'\x7fELF\x01' or len(data) < 16 or data[5] not in (1, 2):
        raise ValueError('version symbols require ELF32 byte order')
    offset, size, count = extent
    if (not 0 <= offset <= len(data) or not 1 <= count <= 65536 or
            size != count*2 or size > len(data)-offset or len(indices) != count or
            any(type(value) is not int or not 0 <= value <= 0xffff for value in indices)):
        raise ValueError('invalid version symbol raw/tool extent or count')
    order = '<' if data[5] == 1 else '>'
    for number, ((raw,), expected) in enumerate(zip(
            struct.iter_unpack(order+'H', memoryview(data)[offset:offset+size]), indices)):
        if raw != expected:
            raise ValueError('version symbol raw/tool index mismatch: '+str(number))


def check_symbol_decorations(data, string_extent, symbol_references, records, contract, raw_records):
    """Bind decorated tool names to the already checked version-table evidence.

    Consume the original parser's indices/records after their raw-byte checks;
    do not parse a second version listing or infer a version from a suffix.
    For a declared VERSYM, reserved indices have no decoration, definitions
    use @@ for default and @ for hidden versions, and needs use @. A defined
    copy symbol may refer to VERNEED, so section != UND alone is insufficient.
    A definition sharing st_name with its own version name is displayed bare;
    compare the original string indices, not just equal text.
    Files without VERSYM retain the existing base-name check; absence and the
    numeric display annotation are outside this check, as is loader binding.
    """
    indices = contract['symbol_indices']
    if indices is None:
        return
    if len(indices) != len(records)+1 or len(symbol_references) != len(indices):
        raise ValueError('dynamic symbol version decoration count mismatch')
    check_string_references(data, string_extent, symbol_references)
    definitions = {index: name for index, _, _, name, _ in contract['record_metadata']['definition']}
    definition_names = {index: name for index, _, _, name, _ in raw_records['definition']}
    needs = {index: name for _, rows in contract['record_metadata']['needs']
             for index, _, _, name in rows}
    offset, size = string_extent
    for number, ((_, index), record, word) in enumerate(
            zip(symbol_references[1:], records, indices[1:]), 1):
        raw = data[offset+index:data.find(b'\0', offset+index, offset+size)]
        version = word & 0x7fff
        if version < 2:
            if (not raw and record['kind'] == 'SECTION' and record['binding'] == 'LOCAL' and
                    str(record['section']).isdigit() and int(record['section']) > 0):
                continue  # The original base-name gate validates this exception.
            expected = raw
        else:
            if version in needs:
                if word & 0x8000:
                    raise ValueError('unsupported hidden version need decoration: '+str(number))
                name, marker = needs[version], b'@'
            elif version in definitions and record['section'] != 'UND':
                name = definitions[version]
                marker = b'@' if word & 0x8000 else b'@@'
            else:
                raise ValueError('undeclared dynamic symbol decoration index: '+str(number))
            expected = (raw if version in definitions and index == definition_names[version]
                        else raw+marker+name.encode('utf-8'))
        if record['name'].encode('utf-8') != expected:
            raise ValueError('dynamic symbol version decoration mismatch: '+str(number))


def version_contract(text, dynamic, *, private_headers=None, dynsym_count=None,
                     include_symbol_indices=False, include_record_metadata=False,
                     include_record_offsets=False):
    """Read C-locale wide readelf version definitions/needs, fail on ambiguity.

    Tables must match the loader's dynamic pointers. The production caller also
    supplies objdump private headers for version-name hash checks; a standalone
    metadata parse without them does not establish hashes. Versym indices and
    labels must match declarations; production also supplies the independently
    parsed dynsym count. Optional indices and record metadata are internal
    evidence for raw byte comparisons, not public protocol or report fields.
    Segment mapping, relocations and lookup remain separate.
    """
    sections = {}
    current, no_versions = None, False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        header = re.fullmatch(r"Version (symbols|definition|needs) section '[^']+' contains ([0-9]+) entr(?:y|ies):", line)
        if header:
            current, count = header[1], int(header[2])
            if no_versions or current in sections or not 1 <= count <= 65536:
                raise ValueError('invalid version section count')
            sections[current] = (count, [])
        elif current is not None:
            sections[current][1].append(line)
        elif line == 'No version information found in this file.' and not no_versions:
            no_versions = True
        else:
            raise ValueError('unrecognized version metadata')

    # readelf can render section tables even when the loader's dynamic pointer
    # addresses different bytes. Bind each observed table to that exact pointer,
    # including VERSYM; this is not a PT_LOAD mapping or symbol-index audit.
    addresses = {}
    for section, (_, lines) in sections.items():
        address = re.fullmatch(r'Addr: (0x[0-9a-fA-F]+)\s+Offset: 0x[0-9a-fA-F]+\s+Link: [0-9]+ \([^)]*\)', lines[0]) if lines else None
        if address is None or not 0 < int(address[1], 16) <= 0xffffffff:
            raise ValueError('version section address metadata missing or outside ELF32')
        addresses[section] = int(address[1], 16)

    # Count tags bind definitions/needs to the tables visible to the loader.
    for section, tag in (('definition', 'VERDEF'), ('needs', 'VERNEED')):
        address = re.findall(r'\('+tag+r'\)\s+(0x[0-9a-fA-F]+)\s*$', dynamic, re.M)
        counts = re.findall(r'\('+tag+r'NUM\)\s+([0-9]+)\s*$', dynamic, re.M)
        present = section in sections
        if (dynamic.count('('+tag+')') != len(address) or
                dynamic.count('('+tag+'NUM)') != len(counts) or
                len(address) != int(present) or len(counts) != int(present) or
                (present and (int(address[0], 16) != addresses[section] or int(counts[0]) != sections[section][0]))):
            raise ValueError('version dynamic tags/section mismatch')

    symbols = re.findall(r'\(VERSYM\)\s+(0x[0-9a-fA-F]+)\s*$', dynamic, re.M)
    if (dynamic.count('(VERSYM)') != len(symbols) or len(symbols) != int('symbols' in sections) or
            (symbols and int(symbols[0], 16) != addresses['symbols'])):
        raise ValueError('version dynamic tags/section mismatch')

    definitions, needs, indices = set(), [], set()
    definition_hash_rows, need_hash_rows = [], []
    record_offsets = {'definition': [], 'needs': []}

    def record_offset(line):
        value = int(line.split(':', 1)[0], 16)
        if value > 0xffffffff:
            raise ValueError('version record offset outside ELF32')
        return value
    def rows(section):
        count, lines = sections[section]
        return count, lines[1:]

    def index(value):
        value = int(value)
        if not 1 <= value <= 32767 or value in indices:
            raise ValueError('invalid or duplicate version index')
        indices.add(value)
        return value

    if 'definition' in sections:
        count, lines = rows('definition')
        actual, parents = 0, 0
        for line in lines:
            match = re.fullmatch(r'(?:0x)?[0-9a-fA-F]+:\s+Rev: 1\s+Flags: (none|BASE|WEAK)\s+Index: ([0-9]+)\s+Cnt: ([0-9]+)\s+Name: (\S+)', line)
            if match:
                if parents:
                    raise ValueError('incomplete version definition parents')
                flags, ndx, cnt, name = match.groups()
                ndx, cnt = index(ndx), int(cnt)
                if not 1 <= cnt <= 32767 or (ndx == 1) != (flags == 'BASE') or name in definitions:
                    raise ValueError('invalid version definition')
                definitions.add(name)
                definition_hash_rows.append((ndx, {'none': 0, 'BASE': 1, 'WEAK': 2}[flags], name, []))
                record_offsets['definition'].append((record_offset(line), []))
                parents, parent_number = cnt - 1, 1
                actual += 1
            else:
                parent = re.fullmatch(r'(?:0x)?[0-9a-fA-F]+:\s+Parent ([0-9]+): (\S+)', line)
                if not parent or not parents or int(parent[1]) != parent_number:
                    raise ValueError('malformed version definition metadata')
                parents -= 1
                parent_number += 1
                definition_hash_rows[-1][3].append(parent[2])
                record_offsets['definition'][-1][1].append(record_offset(line))
        if actual != count or parents:
            raise ValueError('incomplete version definition metadata')

    if 'needs' in sections:
        count, lines = rows('needs')
        actual, remaining, providers = 0, 0, set()
        for line in lines:
            match = re.fullmatch(r'(?:0x)?[0-9a-fA-F]+:\s+Version: 1\s+File: (\S+)\s+Cnt: ([0-9]+)', line)
            if match:
                provider, remaining_new = match[1], int(match[2])
                if (remaining or not 1 <= remaining_new <= 32767 or provider in providers or
                        Path(provider).name != provider or provider in ('.', '..')):
                    raise ValueError('invalid version provider metadata')
                providers.add(provider)
                remaining, names = remaining_new, set()
                record_offsets['needs'].append((record_offset(line), []))
                actual += 1
            else:
                need = re.fullmatch(r'(?:0x)?[0-9a-fA-F]+:\s+Name: (\S+)\s+Flags: (none|WEAK)\s+Version: ([0-9]+)', line)
                if not need or not remaining or need[1] in names or index(need[3]) == 1:
                    raise ValueError('malformed version requirement metadata')
                names.add(need[1])
                needs.append(dict(provider=provider, version=need[1], weak=need[2] == 'WEAK'))
                need_hash_rows.append((provider, int(need[3]), 2 if need[2] == 'WEAK' else 0, need[1]))
                record_offsets['needs'][-1][1].append(record_offset(line))
                remaining -= 1
        if actual != count or remaining:
            raise ValueError('incomplete version requirement metadata')
    if private_headers is not None:
        _check_hashes(private_headers, definition_hash_rows, need_hash_rows)
    symbol_indices = None
    if 'symbols' in sections:
        if not re.search(r'Link: [0-9]+ \(\.dynsym\)$', sections['symbols'][1][0]):
            raise ValueError('version symbols must link to dynsym metadata')
        count, lines = rows('symbols')
        symbol_indices = _check_symbol_indices(count, lines, definition_hash_rows, need_hash_rows, dynsym_count)
    contract = dict(definitions=definitions, needs=needs)
    if include_symbol_indices:
        contract['symbol_indices'] = symbol_indices
    if include_record_metadata:
        grouped = {}
        for provider, ndx, flags, name in need_hash_rows:
            grouped.setdefault(provider, []).append((ndx, flags, elf_hash(name), name))
        contract['record_metadata'] = {
            'definition': [(ndx, flags, elf_hash(name), name, parents.copy())
                           for ndx, flags, name, parents in definition_hash_rows],
            'needs': list(grouped.items())}
    if include_record_offsets:
        contract['record_offsets'] = record_offsets
    return contract


def check_providers(contracts):
    """Exact observed filenames only; never borrow another DSO's version name.

    Strong needs require declared evidence even for unversioned replacement
    libraries (stricter than glibc's compatibility warning). Weak version needs
    may be absent and are reported, separately from ELF weak symbol binding.
    """
    checked, missing_weak = [], []
    for origin, contract in contracts.items():
        for need in contract['needs']:
            provider = contracts.get(need['provider'])
            if provider is None:
                raise ValueError('version provider not in observed OEM graph: '+need['provider'])
            row = dict(origin='candidate' if origin is None else origin, **need)
            if need['version'] not in provider['definitions']:
                if not need['weak']:
                    raise ValueError('OEM provider version missing: '+row['origin']+': '+need['provider']+': '+need['version'])
                missing_weak.append(row)
            checked.append(row)
    return dict(scope='named observed provider version declarations only; not symbol lookup, version hashes/indices or ARM load',
                requirements=checked, missing_weak_versions=missing_weak)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-sha',required=True)
    p.add_argument('--sysroot',type=Path,required=True)
    p.add_argument('--components',nargs='+',required=True)
    p.add_argument('--attempt',type=Path,required=True)
    p.add_argument('--relink',action='store_true')
    p.add_argument('--expected-sysroot-sha256')
    p.add_argument('--opus-prefix',type=Path,help='explicit offline target headers/static Opus; never fetched')
    a=p.parse_args()
    try:
        if a.relink:
            if not a.expected_sysroot_sha256:
                raise ValueError('OEM content pin required')
            relink(a.source_sha,a.sysroot,a.components,a.attempt,a.expected_sysroot_sha256,a.opus_prefix)
        else:
            preflight(a.source_sha,a.sysroot,a.components,a.attempt,a.opus_prefix)
    except (ValueError,OSError,subprocess.SubprocessError):
        p.exit(2,'build refused; no ARM/device acceptance recorded\n')
    print('ABI checked; ARM load pending' if a.relink else 'preflight only; relink pending')
