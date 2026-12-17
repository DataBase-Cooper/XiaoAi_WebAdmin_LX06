"""LX06_TEST_FIXTURE_ONLY: explicit rev11 emitter, original native consumption.

No settings overlay, runtime authorization, executable bridge, or second parser.
The historical emitter and its authority pin remain unchanged.
"""
import ctypes as C
import hashlib
from dataclasses import dataclass
import tempfile

from settings_draft import Invalid, parse_row
import template_table_draft as table


class _Field(C.Structure):
    _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]


class _Candidate(C.Structure):
    _fields_ = [("scope", C.c_int), ("line", C.c_int),
                ("phrase", C.c_char_p), ("ctl_row", C.c_char_p)]


class _Summary(C.Structure):
    _fields_ = [("entries", C.c_size_t), ("counts", C.c_size_t * 4),
                ("phrase_bytes", C.c_size_t),
                ("channel_start_ms", C.c_uint), ("channel_max_ms", C.c_uint),
                ("control_start_ms", C.c_uint), ("control_max_ms", C.c_uint),
                ("control_enabled", C.c_int), ("local_window", C.c_int),
                ("official_channel", C.c_int)]


@dataclass(frozen=True)
class Declaration:
    # Private host object, not a product serialization or user settings record.
    fields: tuple
    candidates: tuple
    extension: str | None = None

    def header(self):
        header = "".join("# " + key + ": " + value + "\n" for key, value in self.fields)
        if self.extension is not None:
            # Serialize the original comment block only. Schema parsing and
            # completion approval remain with the original native owner.
            raw = _bytes(self.extension)
            if (not raw or b"\r" in raw or any(line.strip() in
                    ("LX06-EXTENSION-BEGIN", "LX06-EXTENSION-END")
                    for line in self.extension.split("\n"))):
                raise Invalid("declaration_extension")
            # The original extension reader scans a bounded leading block.
            # Keep schema first even when complete metadata spans 40KiB;
            # metadata order and all original limits remain unchanged.
            block = "# LX06-EXTENSION-BEGIN\n"
            block += "".join("# " + line + "\n" for line in self.extension.split("\n"))
            header = block + "# LX06-EXTENSION-END\n" + header
        return header


def qishui_declaration(*, official=True, local=True, ctl=False, plan=table.PLAN):
    master = table.qishui(plan)
    values = table.qishui_targets(master, official=official, local=local, ctl=ctl)
    # Transport placeholders are deliberately unresolved. The script cannot run.
    fields = [
        ("LX06-AUDIO-MODE", "phone-bridge"), ("LX06-BRIDGE", "on"),
        ("LX06-BRIDGE-PROTO", "2.0"), ("LX06-LOCALWAKEUP", "on"),
        ("LX06-OFFICIALWAKEUP", "on"), ("LX06-PHONE-APPS", "qishui"),
        ("LX06-PHONE-HOST", "@@HOST@@"), ("LX06-PHONE-PORT", "@@PORT@@"),
        ("LX06-PHONE-TOKEN", "@@TOKEN@@"),
    ]
    for key, value in values.items():
        if isinstance(value, tuple):
            fields.extend((key, row) for row in value)
        else:
            fields.append((key, value))
    fields.extend([
        ("LX06-CONN-QISHUI", "|".join(master.connections)),
        ("LX06-EXIT-QISHUI", "退出|退出播放|关闭音乐|别播了"),
        ("LX06-QISHUI-AUDIO", "mic=close,speaker=open,ring=close"),
        ("LX06-CHANNEL-WINDOW-START-MS", "5000"),
        ("LX06-CHANNEL-WINDOW-MAX-MS", "10000"),
    ])
    # Unselected CTL contributes neither rules nor timing/timeout declarations.
    if ctl:
        fields.extend([
            ("LX06-QISHUI-CTL-WINDOW-START-MS", "5000"),
            ("LX06-QISHUI-CTL-WINDOW-MAX-MS", "10000"),
            ("LX06-QISHUI-CTL-TIMEOUT", "resume"), ("LX06-QISHUI-BARGEIN", ""),
        ])
    candidates = []
    for scope, key, separator in ((0, "小爱通道唤醒词", ","),
                                  (1, "LX06-LOCAL-CHANNEL", "|"),
                                  (2, "LX06-QISHUI-PLAY-TPL", "|")):
        candidates.extend((scope, i, phrase, None) for i, phrase in
                          enumerate(values[key].split(separator) if values[key] else ()))
    for i, raw in enumerate(values["LX06-QISHUI-CTL"]):
        candidates.extend((3, i, phrase, raw) for phrase in parse_row(raw).phrases)
    return Declaration(tuple(fields), tuple(candidates))


def _bytes(value):
    if type(value) is not str or "\0" in value:
        raise Invalid("declaration_input")
    try:
        return value.encode("utf-8")
    except UnicodeError:
        raise Invalid("declaration_input") from None


class NativeDeclarationOwner:
    """Explicit private fixture SO. Does not compile or search for a library."""
    verification_symbol = "gen_verify_fd"
    supports_extension = False

    def __init__(self, library):
        try:
            self.lib = C.CDLL(str(library))
            self.verify = getattr(self.lib, self.verification_symbol)
        except (OSError, AttributeError):
            raise Invalid("declaration_library") from None
        self.verify.argtypes = [C.c_int, C.c_char_p, C.POINTER(_Field), C.c_size_t,
                                C.POINTER(_Candidate), C.c_size_t, C.POINTER(_Summary)]
        self.verify.restype = C.c_int

    def consume(self, declaration):
        return self._consume(declaration, _bytes(declaration.header()), "qishui")

    def consume_artifact(self, declaration, artifact, *, app="qishui"):
        # Verify the exact emitted script, including its original wrapper,
        # through the same native declaration reader. Never execute it.
        raw = _bytes(artifact)
        if artifact != _artifact(declaration):
            raise Invalid("declaration_artifact")
        result = self._consume(declaration, raw, app)
        result.update(artifact_utf8_bytes=len(raw),
                      artifact_sha256=hashlib.sha256(raw).hexdigest(),
                      declaration_sha256=hashlib.sha256(_bytes(declaration.header())).hexdigest())
        return result

    def _consume(self, declaration, raw, app):
        if declaration.extension is not None and not self.supports_extension:
            raise Invalid("declaration_extension_owner")
        # One file, one native cfg, all four complete projections. The temporary
        # file is private and closed before returning; no persistent artifact.
        fields = (_Field * len(declaration.fields))(*(
            _Field(_bytes(key), _bytes(value)) for key, value in declaration.fields))
        candidates = (_Candidate * len(declaration.candidates))(*(
            _Candidate(scope, line, _bytes(phrase), None if row is None else _bytes(row))
            for scope, line, phrase, row in declaration.candidates))
        summary = _Summary()
        with tempfile.TemporaryFile() as header:
            header.write(raw)
            header.flush()
            rc = self.verify(header.fileno(), _bytes(app), fields, len(fields),
                             candidates, len(candidates), C.byref(summary))
        if rc:
            raise Invalid("declaration_native_refused")
        return {"revision": 11, "status": "native-checked-inert-fixture",
                "runtime_authorized": False, "caps_status": "unverified",
                "header_utf8_bytes": len(_bytes(declaration.header())), "entries": summary.entries,
                "candidate_counts": list(summary.counts), "phrase_bytes": summary.phrase_bytes,
                "channel_window_ms": [summary.channel_start_ms, summary.channel_max_ms],
                "control_window_ms": [summary.control_start_ms, summary.control_max_ms],
                "control_enabled": bool(summary.control_enabled),
                "local_window": bool(summary.local_window),
                "official_channel": bool(summary.official_channel)}


def _artifact(declaration):
    return ("#!/bin/sh\n# LX06_TEST_FIXTURE_ONLY: revision 11, not installable\n"
            "# caps-status: unverified; no runtime capability granted\n" +
            declaration.header() + "\nexit 2\n")


def render_declaration(owner, declaration, *, app, report_only=False):
    """One original declaration -> exact inert bytes -> original native owner.

    The caller supplies declared mappings, never a provider-name branch or
    executable body. The original native owner must accept the complete result
    before any bytes are returned. Runtime readiness remains a separate owner.
    """
    artifact = _artifact(declaration)
    report = owner.consume_artifact(declaration, artifact, app=app)
    return report if report_only else artifact


def render(owner, *, official=True, local=True, ctl=False, report_only=False):
    declaration = qishui_declaration(official=official, local=local, ctl=ctl)
    return render_declaration(owner, declaration, app="qishui", report_only=report_only)
