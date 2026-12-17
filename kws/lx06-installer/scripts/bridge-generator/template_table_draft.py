"""LX06_TEST_FIXTURE_ONLY: official rev13 finite declaration expansion.

No text recognition, persistence, runtime caps validator or product route.
The current plan is the qishui source; the historical eight-row emitter stays
frozen. Logical targets are private analysis objects, never installable output.
"""
from dataclasses import dataclass
import argparse
import hashlib
import json
from pathlib import Path
import re

from settings_draft import Invalid, VAR, parse_row

ROOT = Path(__file__).resolve().parents[4]
PLAN = ROOT / "docs/plan/LX06-总方案-latest.md"
# Reviewed official revision13 18228d8 against the preceding 8d9b4b3 input:
# all consumed 4.3/4.4/4.6.5 spans, ordered declarations and projections retain
# their independent anchors below. WFP-1 approvals and OEM rules do not grant
# this finite-table fixture array/flow capabilities or production permission.
# This table consumer neither stores expanded overrides nor implements replies.
# This finite-table consumer does not claim the new expression/list language.
AUTHORITY_LF = "be709e93b20fc58dc103db69f124aaaf3aa7f6014af7a84760f53a291a805461"
LX06_TEST_FIXTURE_ONLY = True

# Independent review anchors. Updating the whole-document pin alone must not
# silently accept changed order, execution columns, aliases or mappings. These
# cover the complete consumed source spans and ordered semantic output, rather
# than merely asserting 224/56. They grant no runtime capability.
REVIEWED_SPANS = (
    ("### 4.3 ", "### 4.4 ", "5e8cf2ff2db0194e1991b69f0e434bac149f4b45dd904930ba6ea8d2e1cbec35"),
    ("### 4.4 ", "### 4.5 ", "64bf748e86b259603ed94ce850dac797c6a79ad424fec9a43c82b82d46a1be76"),
    ("#### 4.6.5 ", "示例 2：", "7cca05e400904970bb9205fe459de052063ec7e6b054c5b02a1f93e7f3289d19"),
)
REVIEWED_TABLE = {
    "prefixes": "fcdd6018d3903505910bc01553ca4ee363f8e0288a9ac5c832c3f7441c8fdb7b",
    "templates": "9d039df202d355cb9b16a4661560d3a03c33d917dd9cb039838078790a1faf6a",
    "connections": "8eb192251139758006457017863ea103922aaa8eb99bd4497734c9fc36032a75",
    "controls": "b275d38a3e01dcdca3efa5af7b7c61d5800b22899ebefcebbb8baec0be535960",
}


def ordered_digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()


def reviewed_table(table):
    """Review full ordered declarations, including every RHS and alias."""
    actual = dict(prefixes=ordered_digest(table.prefixes),
                  templates=ordered_digest([r.raw for r in table.templates]),
                  connections=ordered_digest(table.connections),
                  controls=ordered_digest([r.raw for r in table.controls]))
    if actual != REVIEWED_TABLE:
        raise Invalid("authority_mapping_review")
    return actual


@dataclass(frozen=True)
class Frame:
    tail: str
    action: str  # existing CTL right-hand grammar; refs checked by parse_row


def _literal(text):
    if (type(text) is not str or not text or text != text.strip() or
            any(c.isspace() or c in ",|{}[]()^$*+?\\\0" for c in text)):
        raise Invalid("template_literal")
    try:
        text.encode("utf-8")
    except UnicodeError:
        raise Invalid("template_literal") from None


def _row(phrase, action):
    # Validate declaration syntax with the existing A parser. This function
    # does not match input and cannot grant a caps capability.
    if type(phrase) is not str or type(action) is not str:
        raise Invalid("template_declaration")
    residue = VAR.sub("", phrase)
    if residue:
        _literal(residue)
    row = parse_row(phrase + " => " + action)
    if len(row.phrases) != 1 or row.phrases[0] != phrase:
        raise Invalid("template_declaration")
    return row


def expand(prefixes, frames, *, complete=(), analysis_budget=4096):
    """Frame-major, prefix-major expansion; identical mappings keep first.

    analysis_budget bounds this private host computation, not product input.
    No normalization/dropping literals, regex evaluation or slot extraction.
    """
    if type(analysis_budget) is not int or not 1 <= analysis_budget <= 65536:
        raise Invalid("expansion_budget")
    prefixes, frames, complete = tuple(prefixes), tuple(frames), tuple(complete)
    if len(prefixes) * sum(len(f) for f in frames) + len(complete) > analysis_budget:
        raise Invalid("expansion_budget")
    for prefix in prefixes:
        _literal(prefix)
    rows, seen = [], {}

    def add(phrase, action):
        row = _row(phrase, action)
        meaning = row.op, frozenset(row.args)
        if phrase in seen:
            if seen[phrase] != meaning:
                raise Invalid("template_conflict")
            return
        seen[phrase] = meaning
        rows.append(row)

    for alternatives in frames:
        for prefix in prefixes:
            for frame in alternatives:
                if not isinstance(frame, Frame):
                    raise Invalid("template_declaration")
                add(prefix + frame.tail, frame.action)
    for row in complete:
        if not isinstance(row, Frame):
            raise Invalid("template_declaration")
        add(row.tail, row.action)
    return tuple(rows)


@dataclass(frozen=True)
class Table:
    prefixes: tuple
    templates: tuple
    connections: tuple
    controls: tuple  # explicitly declared exact controls, not inferred


def qishui(plan=PLAN):
    raw = Path(plan).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != AUTHORITY_LF:
        raise Invalid("authority_sha")
    text = raw.decode("utf-8")
    for start, end, expected in REVIEWED_SPANS:
        if text.count(start) != 1 or text.count(end) != 1:
            raise Invalid("authority_content_review")
        span = text.split(start, 1)[1].split(end, 1)[0]
        if hashlib.sha256(span.encode("utf-8")).hexdigest() != expected:
            raise Invalid("authority_content_review")
    section = text.split("### 4.3 ", 1)[1].split("### 4.4 ", 1)[0]
    groups = re.findall(r"^\| (?:听|播放|放|点歌) \| (.+) \|$", section, re.M)
    prefixes = tuple(p for group in groups for p in re.findall(r"`([^`]+)`", group))
    forms = re.findall(r"^\| T[1-6] \| (.+?) \|", section, re.M)
    if len(groups) != 4 or len(prefixes) != 28 or len(forms) != 6:
        raise Invalid("authority_table")
    frames = []
    for form in forms:
        alternatives = []
        for literal in re.findall(r"`([^`]+)`", form):
            if not literal.startswith("P"):
                raise Invalid("authority_table")
            names = tuple(dict.fromkeys(VAR.findall(literal)))
            if not names:
                raise Invalid("authority_table")
            action = "play " + " ".join(n + "={" + n + "}" for n in names)
            alternatives.append(Frame(literal[1:], action))
        frames.append(tuple(alternatives))
    templates = expand(prefixes, frames)
    exact_section = text.split("### 4.4 ", 1)[1].split("### 4.5 ", 1)[0]
    suffixes = re.search(r"每个 P 分别接「([^」]+)」「([^」]+)」", exact_section)
    if not suffixes:
        raise Invalid("authority_connection")
    connections = tuple(dict.fromkeys(p + s for p in prefixes for s in suffixes.groups()))
    example = text.split("#### 4.6.5 ", 1)[1].split("示例 2：", 1)[0]
    controls = []
    for line in example.splitlines():
        if line.startswith("# LX06-QISHUI-CTL: "):
            value = line.split(": ", 1)[1]
            row = parse_row(value)
            if not VAR.search(value):
                controls.append(row)
    if len(templates) != 224 or len(connections) != 56 or not controls:
        raise Invalid("authority_table")
    table = Table(prefixes, templates, connections, tuple(controls))
    reviewed_table(table)
    return table


def targets(table, app, *, play_key=None, official=True, local=True, ctl=False, exact_controls=()):
    """Single-source logical lists. Disabled entries retain existing empties.

    Exact connection words do not become CTL without explicit exact_controls.
    No user record is accepted or mutated; applying defaults is a later owner
    transaction. This object is NOT a new file/Wire/config schema.
    """
    if any(type(v) is not bool for v in (official, local, ctl)):
        raise Invalid("template_entry")
    if type(app) is not str or not re.fullmatch(r"[a-z][a-z0-9_]*", app):
        raise Invalid("app")
    if play_key is not None and play_key != "LX06-" + app.upper() + "-PLAY-TPL":
        raise Invalid("template_key")
    for phrase in table.connections:
        _literal(phrase)
    phrases = tuple(r.phrases[0] for r in table.templates)
    entries = (*phrases, *table.connections)
    controls = tuple(exact_controls)
    for row in controls:
        if VAR.search(row.raw) or any(VAR.search(p) for p in row.phrases):
            raise Invalid("exact_control")
        for phrase in row.phrases:
            _literal(phrase)
        if parse_row(row.raw) != row:
            raise Invalid("exact_control")
    if controls and not ctl:
        raise Invalid("undeclared_ctl")
    result = {
        "小爱通道唤醒词": ",".join(entries) if official else "",
        "LX06-LOCAL-CHANNEL": "|".join(entries) if local else "",
        "LX06-" + app.upper() + "-CTL": tuple(r.raw for r in (*table.templates, *controls)) if ctl else (),
    }
    if play_key:
        result = {play_key: "|".join(phrases), **result}
    return result


def qishui_targets(table, *, official=True, local=True, ctl=False):
    # Explicit example policy from §4.4/4.6.5, separate from generic expansion.
    exact = tuple(_row(p, "control op=resume") for p in table.connections)
    return targets(table, "qishui", play_key="LX06-QISHUI-PLAY-TPL",
                   official=official, local=local, ctl=ctl,
                   exact_controls=(*exact, *table.controls) if ctl else ())


def verify_targets(actual, table, app, **options):
    # Full equality includes exact words, entry enablement, alias order and RHS.
    if actual != targets(table, app, **options):
        raise Invalid("template_target_drift")


def verify_qishui_targets(actual, table, **options):
    if actual != qishui_targets(table, **options):
        raise Invalid("template_target_drift")


def legacy_header(values):
    """Measure logical existing-format output; never return it as a script."""
    lines = []
    for key, value in values.items():
        for item in value if isinstance(value, tuple) else (value,):
            lines.append("# " + key + ": " + item)
    return "\n".join(lines) + "\n"


def capacity_report(values):
    """Observe old parser refusals, not a new/smaller product coverage limit."""
    from settings_draft import parse_header
    header = legacy_header(values)
    reason = None
    try:
        parse_header(header + "# LX06-EXIT-QISHUI: 退出\n", "qishui")
    except Invalid as error:
        reason = str(error)
    return dict(status="logical-only-not-installable", header_utf8_bytes=len(header.encode()),
                value_utf8_bytes={k: len(("\n".join(v) if isinstance(v, tuple) else v).encode())
                                  for k, v in values.items()},
                channel_candidates=len(values["LX06-LOCAL-CHANNEL"].split("|"))
                                   if values["LX06-LOCAL-CHANNEL"] else 0,
                ctl_candidates=sum(len(parse_row(r).phrases) for r in values["LX06-QISHUI-CTL"]),
                existing_host_parser_refusal=reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-only", action="store_true", required=True)
    args = parser.parse_args()
    del args
    table = qishui()
    print(json.dumps(dict(template_rows=len(table.templates), exact_words=len(table.connections),
                          **capacity_report(qishui_targets(table, ctl=True))), ensure_ascii=False))


if __name__ == "__main__":
    main()
