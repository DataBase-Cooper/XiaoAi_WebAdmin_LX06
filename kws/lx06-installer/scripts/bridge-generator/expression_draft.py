"""LX06_TEST_FIXTURE_ONLY: generator consumes the one native expression parser.

No Python pattern parser/matcher, runtime caps check, persistence or script
emission. The caller explicitly supplies its privately built fixture library.
"""
import ctypes as C
from dataclasses import dataclass
import re

from settings_draft import Invalid, Ref, VAR, bounded, parse_row

LX06_TEST_FIXTURE_ONLY = True


class Node(C.Structure):
    _fields_ = [(k, C.c_uint16) for k in
                ('kind', 'left', 'right', 'branches', 'has_and', 'offset', 'length', 'slot')]


class Program(C.Structure):
    _fields_ = [('magic', C.c_uint32), *[(k, C.c_uint16) for k in
                ('root', 'count', 'used', 'slots', 'branches', 'syntax')],
                ('names', (C.c_char * 17) * 4), ('lists', C.c_ubyte * 4),
                ('nodes', Node * 128), ('literals', C.c_char * 8193)]


class Condition(C.Structure):
    _fields_ = [('count', C.c_uint16), ('atoms', C.c_uint16 * 64)]


class Branch(C.Structure):
    _fields_ = [('count', C.c_uint16), ('slot_mask', C.c_uint16),
                ('list_mask', C.c_uint16), ('conditions', Condition * 8)]


class Span(C.Structure):
    _fields_ = [('offset', C.c_uint32), ('length', C.c_uint32)]


@dataclass(frozen=True)
class Alternative:
    # Private declaration inspection; not an executable action or public schema.
    slots: frozenset
    lists: frozenset
    conditions: tuple  # tuples of ('literal', normalized) / ('slot', name)


@dataclass(frozen=True)
class Compiled:
    slots: tuple
    alternatives: tuple
    pattern_layer: bool


class NativeCompiler:
    def __init__(self, library):
        try:
            self.lib = lib = C.CDLL(str(library))
            lib.lx06_expr_program_size.restype = C.c_size_t
            lib.lx06_expr_branch_size.restype = C.c_size_t
            lib.lx06_expr_compile.argtypes = [C.c_char_p, C.c_size_t, C.POINTER(Program)]
            lib.lx06_expr_branch.argtypes = [C.POINTER(Program), C.c_uint, C.POINTER(Branch)]
            lib.lx06_expr_split.argtypes = [C.c_char_p, C.c_size_t, C.c_int,
                                           C.POINTER(Span), C.c_size_t, C.POINTER(C.c_size_t)]
            if (lib.lx06_expr_program_size() != C.sizeof(Program) or
                    lib.lx06_expr_branch_size() != C.sizeof(Branch)):
                raise Invalid('expression_library')
        except (OSError, AttributeError):
            raise Invalid('expression_library') from None

    def compile(self, source):
        bounded(source, 'expression')
        p = Program()
        rc = self.lib.lx06_expr_compile(source.encode('utf-8'), len(source.encode('utf-8')), C.byref(p))
        if rc:
            raise Invalid('expression_capacity' if rc == -2 else 'expression_syntax')
        names = tuple(bytes(p.names[i]).split(b'\0', 1)[0].decode('ascii') for i in range(p.slots))
        values = []
        for index in range(p.branches):
            b = Branch()
            if self.lib.lx06_expr_branch(C.byref(p), index, C.byref(b)):
                raise Invalid('expression_branch')
            conditions = []
            for condition in b.conditions[:b.count]:
                atoms = []
                for ni in condition.atoms[:condition.count]:
                    node = p.nodes[ni]
                    if node.kind == 1:
                        value = C.string_at(C.addressof(p) + Program.literals.offset + node.offset,
                                            node.length).decode('utf-8')
                        atoms.append(('literal', value))
                    else:
                        atoms.append(('slot', names[node.slot]))
                conditions.append(tuple(atoms))
            values.append(Alternative(frozenset(n for i, n in enumerate(names) if b.slot_mask & (1 << i)),
                                      frozenset(n for i, n in enumerate(names) if b.list_mask & (1 << i)),
                                      tuple(conditions)))
        return Compiled(names, tuple(values), bool(p.syntax or p.slots))

    def _split(self, source, mode):
        if type(source) is not str or '\0' in source:
            raise Invalid('expression_list')
        try:
            raw = source.encode('utf-8')
        except UnicodeError:
            raise Invalid('expression_list') from None
        if len(raw) > 65536:
            raise Invalid('expression_capacity')
        spans, count = (Span * 1024)(), C.c_size_t()
        rc = self.lib.lx06_expr_split(raw, len(raw), ord(mode), spans, len(spans), C.byref(count))
        if rc:
            raise Invalid('expression_capacity' if rc == -2 else 'expression_list')
        return tuple(raw[s.offset:s.offset+s.length].decode('utf-8') for s in spans[:count.value])

    def compile_list(self, source, separator):
        if separator not in ('|', ','):
            raise Invalid('expression_separator')
        # All items validated before returning anything; no truncated or partly
        # compiled candidate list can replace an earlier valid declaration.
        return tuple(self.compile(item) for item in self._split(source, separator))

    def compile_row(self, source, *, completion=(), condition_only=()):
        left, right = self._split(source, '=')
        compiled = self.compile(left)
        return compiled, mappings(compiled, right.strip(), completion=completion,
                                  condition_only=condition_only)


def mappings(compiled, actions, *, completion=(), condition_only=()):
    """Validate ordered B mappings with the original single-step RHS parser.

    actions is one shared RHS string or one RHS per complete branch. Missing
    required refs need explicit completion names; unused captures must be
    declared condition_only. No defaults are filled and no caps grant is made.
    Lists remain typed declaration metadata; this adapter rejects their scalar
    assignment until the existing effective mapping owner supports list values.
    """
    if type(compiled) is not Compiled:
        raise Invalid('expression_compiled')
    if isinstance(actions, str):
        actions = (actions,) * len(compiled.alternatives)
    else:
        actions = tuple(actions)
    if len(actions) != len(compiled.alternatives):
        raise Invalid('expression_mapping_coverage')
    completion, condition_only = frozenset(completion), frozenset(condition_only)
    if (any(type(n) is not str or not re.fullmatch('[a-z_]{1,16}', n)
            for n in completion | condition_only) or
            not condition_only <= set(compiled.slots)):
        raise Invalid('expression_mapping_names')
    result = []
    for branch, right in zip(compiled.alternatives, actions):
        bounded(right, 'expression_mapping')
        # This only constructs a reference context for the EXISTING RHS parser.
        # It never parses/matches the source pattern or manufactures captures.
        refs = tuple(dict.fromkeys(VAR.findall(right)))
        row = parse_row(('X'.join('{' + n + '}' for n in refs) or 'X') + ' => ' + right)
        used = frozenset(value.name for _, value in row.args if isinstance(value, Ref))
        if (used - branch.slots - completion or branch.slots - used - condition_only or
                used & condition_only):
            raise Invalid('expression_mapping_refs')
        if used & branch.lists:
            raise Invalid('expression_list_mapping_pending')
        result.append((row.op, row.args))
    return tuple(result)
