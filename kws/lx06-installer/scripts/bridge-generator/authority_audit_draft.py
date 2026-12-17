"""A-01 read-only official-baseline reconciliation; host fixture only.

Reports metadata, hashes and repository paths, never declarations or values.
Historical manifest pins remain evidence of their own inputs, not authority.
No caps, runtime, parser, build, device or Git mutation is performed.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath

import template_table_draft as finite
from settings_draft import Invalid

ROOT = Path(__file__).resolve().parents[4]
PLAN_PATH = "docs/plan/LX06-总方案-latest.md"
OFFICIAL_SHA = "be709e93b20fc58dc103db69f124aaaf3aa7f6014af7a84760f53a291a805461"
OFFICIAL_COMMIT = "18228d814707b913ae813707fdd9be4d5316e09d"
REVIEWED_TARGET_SHA = "b0fc7b1528041532a802331dad5d9bda82745adb4c26cfced9a0e7251a9cb7fd"
BASE = "bf7c21b73ef66fb4a013c3d60ab091900d1f280d"
CONTRACT_ROOT = "docs/plan/parallel-contracts-20261110"
EVIDENCE_ROOT = "docs/plan/parallel-evidence/a"
GENERATOR_ROOT = "kws/lx06-installer/scripts/bridge-generator"
MANIFESTS = tuple(f"{CONTRACT_ROOT}/{k}/manifest.json" for k in ("K1", "K2", "K4")) + (
    f"{EVIDENCE_ROOT}/settings-draft/inputs.json",
    f"{EVIDENCE_ROOT}/wt1-draft/inputs.json",
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _read(root, relative):
    # Manifest paths are untrusted metadata. Never follow one outside this clone.
    name = PurePosixPath(relative)
    if name.is_absolute() or ".." in name.parts or "\\" in relative or ":" in relative:
        raise Invalid("audit_path")
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()):
        raise Invalid("audit_path")
    return path.read_bytes()


def _constant(raw, name):
    # Inspect source constants; do not execute historical generators.
    tree = ast.parse(raw)
    values = [ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)]
    if len(values) != 1 or type(values[0]) is not str:
        raise Invalid("audit_constant")
    return values[0]


def reconcile(root=ROOT):
    root = Path(root)
    raw = _read(root, PLAN_PATH)
    # G01 is a raw byte requirement. Unlike the finite-table LF reader, this
    # audit rejects a CRLF copy, BOM or extra newline as BASE_MISMATCH.
    if sha(raw) != OFFICIAL_SHA:
        raise Invalid("BASE_MISMATCH")
    master = finite.qishui(root / PLAN_PATH)
    targets = finite.qishui_targets(master, ctl=True)
    finite.verify_qishui_targets(targets, master, ctl=True)
    # Independent of the emitter being audited: comparing two calls to the
    # same changed projection would otherwise approve a consistently wrong RHS.
    if finite.ordered_digest(targets) != REVIEWED_TARGET_SHA:
        raise Invalid("authority_projection_review")
    manifests = []
    for relative in MANIFESTS:
        content = _read(root, relative)
        data = json.loads(content)
        if data["base"] != BASE:
            raise Invalid("manifest_base")
        record = dict(path=relative, sha256=sha(content), status=data["status"],
                      scope="historical-inputs-not-current-authority", files=[], source_refs=[])
        for name, expected in data.get("files", {}).items():
            # Every contract member is checked; hash-only manifest updates do
            # not become frozen contracts or validate any runtime capability.
            actual = sha(_read(root, str(PurePosixPath(relative).parent / name)))
            if actual != expected:
                raise Invalid("contract_content")
            record["files"].append(dict(path=name, sha256=actual))
        if "authority_sha256" in data:
            record["historical_authority_sha256"] = data["authority_sha256"]
        for name, expected in data.get("source_refs", {}).items():
            source = _read(root, name)
            actual = sha(source)
            record["source_refs"].append(dict(path=name, historical_sha256=expected,
                                             current_sha256=actual,
                                             current_lf_sha256=sha(source.replace(b"\r\n", b"\n")),
                                             comparison="raw-bytes",
                                             matches_historical=actual == expected,
                                             role="authority" if name == PLAN_PATH else "source"))
        record["missing_source_refs"] = data.get("missing_source_refs", [])
        record["external_reference_commit"] = data.get("external_reference_commit")
        record["external_consumption"] = "not-read-or-validated-by-this-audit"
        manifests.append(record)
    consumers = []
    for file, constant, scope in (
        ("template_table_draft.py", "AUTHORITY_LF", "current-finite-content-reviewed"),
        ("generate_draft.py", "AUTHORITY", "historical-eight-row-gate"),
    ):
        relative = f"{GENERATOR_ROOT}/{file}"
        content = _read(root, relative)
        pin = _constant(content, constant)
        if file == "template_table_draft.py" and pin != OFFICIAL_SHA:
            raise Invalid("current_consumer_pin")
        consumers.append(dict(path=relative, sha256=sha(content), scope=scope,
                              pin=pin, matches_official=pin == OFFICIAL_SHA))
    # Batch manifests are immutable historical receipts. Inventory their own
    # identity, never treat an old output hash as a claim about current source.
    history = []
    for path in sorted((root / EVIDENCE_ROOT).glob("batch-*-manifest.json")):
        relative = path.relative_to(root).as_posix()
        content = _read(root, relative)
        data = json.loads(content)
        history.append(dict(path=relative, sha256=sha(content),
                            scope="historical-batch-receipt",
                            authority_sha256=data.get("authority_sha256")))
    return dict(status="offline-reconciled-not-runtime-authorized", base=BASE,
                official_revision=13, official_commit=OFFICIAL_COMMIT, official_raw_sha256=sha(raw),
                BASE_MISMATCH=False, production_link=False, contracts_done=False,
                reviewed_ordered_table=finite.reviewed_table(master),
                target_sha256=finite.ordered_digest(targets),
                template_rows=len(master.templates), exact_words=len(master.connections),
                capacity=finite.capacity_report(targets), consumers=consumers,
                manifests=manifests, historical_batches=history)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-only", action="store_true", required=True)
    parser.parse_args()
    try:
        report = reconcile()
    except (Invalid, OSError, ValueError, KeyError) as error:
        # Do not echo malformed source/configuration or raw exception strings.
        code = str(error) if isinstance(error, Invalid) else "audit_input"
        parser.exit(2, code + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
