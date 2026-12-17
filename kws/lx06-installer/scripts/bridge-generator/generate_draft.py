#!/usr/bin/env python3
"""LX06_TEST_FIXTURE_ONLY: T23 canonical-source emitter, no bridge execution.

Generated files exit 2. T10/T14 and B's contracts are still pending. No network,
credentials, workflow grammar, copied caps validator, or firmware build entry.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re

from settings_draft import Invalid, VAR, directives, parse_header, parse_row

ROOT = Path(__file__).resolve().parents[4]
TABLE = ROOT / "kws/lx06-installer/hooks/xiaoai/template-matcher.h"
PLAN = ROOT / "docs/plan/LX06-总方案-latest.md"
AUTHORITY = "e2cc3dbeb6a36b5228a4150fb8784999046f1d8a8c0ef5b30900e5fc3befbaab"
MARKER = "LX06_TEST_FIXTURE_ONLY"


def canonical(table=TABLE, plan=PLAN):
    """Read the existing C table; rev9 is an independent byte-for-byte check."""
    if hashlib.sha256(plan.read_bytes()).hexdigest() != AUTHORITY:
        raise Invalid("authority_sha")
    text = table.read_text(encoding="utf-8")
    match = re.search(r"lx06_qishui_rows\[LX06_QISHUI_ROWS\]\s*=\s*\{(.*?)\};", text, re.S)
    if not match:
        raise Invalid("canonical_table")
    try:
        rows = tuple(json.loads(s) for s in re.findall(r'"(?:[^"\\]|\\.)*"', match[1]))
    except ValueError:
        raise Invalid("canonical_table") from None
    authority = plan.read_text(encoding="utf-8").split("### 4.3 ", 1)[1].split("### 4.4 ", 1)[0]
    expected = tuple(re.findall(r"^\| [1-8] \| `([^`]+)`", authority, re.M))
    if len(rows) != 8 or len(set(rows)) != 8 or rows != expected:
        raise Invalid("canonical_drift")
    if any("," in r or "|" in r for r in rows):
        raise Invalid("canonical_separator")
    conn = re.search(r'^#define LX06_QISHUI_CONN ("[^"\n]+")$', text, re.M)
    if not conn:
        raise Invalid("canonical_connection")
    return rows, json.loads(conn[1])


def mapped(phrase):
    names = list(dict.fromkeys(VAR.findall(phrase)))
    return phrase + " => play " + " ".join(n + "={" + n + "}" for n in names)


def verify_qishui(header, table=TABLE, plan=PLAN):
    rows, conn = canonical(table, plan)
    entries = {}
    for key, value in directives(header):
        entries.setdefault(key, []).append(value)
    expected = {
        "LX06-QISHUI-PLAY-TPL": "|".join(rows),
        "小爱通道唤醒词": ",".join((*rows, *conn.split("|"))),
        "LX06-LOCAL-CHANNEL": "|".join(rows),
    }
    for key, value in expected.items():
        if entries.get(key) != [value]:
            raise Invalid("canonical_target")
    compiled = [parse_row(r) for r in entries.get("LX06-QISHUI-CTL", ())]
    play = [r for r in compiled if r.op == "play"]
    if [r.raw for r in play] != [mapped(r) for r in rows]:
        raise Invalid("canonical_ctl")
    return {"template_rows": len(rows), "targets": 4, "status": "byte-identical"}


def render_qishui():
    rows, conn = canonical()
    lines = [
        "#!/bin/sh", "# " + MARKER + ": offline T21/T23 draft, not installable",
        "# caps-status: unverified; no runtime capability granted",
        "# LX06-AUDIO-MODE: phone-bridge", "# LX06-BRIDGE: on",
        "# LX06-BRIDGE-PROTO: 2.0", "# LX06-LOCALWAKEUP: on",
        "# LX06-OFFICIALWAKEUP: on", "# LX06-PHONE-APPS: qishui",
        "# LX06-PHONE-HOST: @@HOST@@", "# LX06-PHONE-PORT: @@PORT@@",
        "# LX06-PHONE-TOKEN: @@TOKEN@@", "# LX06-LOCAL-CHANNEL: " + "|".join(rows),
        "# 小爱通道唤醒词: " + ",".join((*rows, *conn.split("|"))),
        "# LX06-QISHUI-PLAY-TPL: " + "|".join(rows),
        "# LX06-CONN-QISHUI: " + conn,
        "# LX06-EXIT-QISHUI: 退出|退出播放|关闭音乐|别播了",
        "# LX06-QISHUI-AUDIO: mic=close,speaker=open,ring=close",
        "# LX06-CHANNEL-WINDOW-START-MS: 5000", "# LX06-CHANNEL-WINDOW-MAX-MS: 10000",
        "# LX06-QISHUI-CTL-WINDOW-START-MS: 5000", "# LX06-QISHUI-CTL-WINDOW-MAX-MS: 10000",
        "# LX06-QISHUI-CTL-TIMEOUT: resume", "# LX06-QISHUI-BARGEIN:",
    ]
    # Example declarations only; no App vocabulary in generic settings logic.
    controls = ("下一首|切歌 => control op=next", "上一首 => control op=previous",
                "暂停 => control op=pause", "继续|继续播放 => control op=resume",
                "单曲循环|循环播放|就播这首 => control op=loop mode=2",
                "列表循环 => control op=loop mode=1", "顺序播放|别循环了 => control op=loop mode=0")
    lines += ["# LX06-QISHUI-CTL: " + r for r in (*controls, *(mapped(r) for r in rows))]
    lines += ["", "exit 2", ""]
    header = "\n".join(lines)
    verify_qishui(header)
    parse_header(header, "qishui")
    return header


def render_navigation():
    # Explicitly hypothetical, never a claim that this hook exists on a phone.
    lines = [
        "#!/bin/sh", "# " + MARKER + ": hypothetical navigation hook, not installable",
        "# caps-status: unverified; hypothetical hook has no device acceptance",
        "# LX06-AUDIO-MODE: phone-bridge", "# LX06-BRIDGE: on", "# LX06-BRIDGE-PROTO: 2.0",
        "# LX06-PHONE-APPS: amap", "# LX06-PHONE-HOST: @@HOST@@",
        "# LX06-PHONE-PORT: @@PORT@@", "# LX06-PHONE-TOKEN: @@TOKEN@@",
        "# LX06-LOCAL-CHANNEL: 去{query}|附近的{query}",
        "# 小爱通道唤醒词: 去{query},附近的{query}",
        "# LX06-AMAP-AUDIO: mic=close,speaker=open,ring=close",
        "# LX06-AMAP-CTL: 还有多远|还要多久 => status",
        "# LX06-AMAP-CTL: 换条路|躲开拥堵 => reroute prefer=avoid_jam",
        "# LX06-AMAP-CTL: 去{query} => go dest={query}",
        "# LX06-AMAP-CTL: 附近的{query} => search keyword={query}",
        "# LX06-AMAP-CTL-WINDOW-START-MS: 5000", "# LX06-AMAP-CTL-WINDOW-MAX-MS: 6000",
        "# LX06-AMAP-CTL-TIMEOUT: resume", "# LX06-EXIT-AMAP: 退出导航|结束导航",
        "", "exit 2", "",
    ]
    header = "\n".join(lines)
    parse_header(header, "amap")
    return header


def audit(header, app, owner, *, local_wakes=(), overrides=None, caps=None, k3=None, source="none"):
    """Read the existing K4 effective view; audit does not execute a script."""
    from settings_draft import check_rows, effective
    from preflight_draft import preflight
    spec = importlib.util.spec_from_file_location(
        "a_generator_k4", ROOT / "docs/plan/parallel-contracts-20261110/K4/settings_stub.py")
    k4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k4)
    view = effective("draft.sh", parse_header(header, app), overrides or {}, "command", k4.view_stub)
    checked = check_rows(view["control"]["rows"], app, caps, k3, source)
    report = preflight([("draft.sh", app, view)], local_wakes, owner)
    report["caps_status"] = checked["status"]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-only", action="store_true", required=True)
    parser.add_argument("--profile", choices=("qishui", "navigation"), required=True)
    parser.add_argument("--template-revision", choices=("9", "11"), default="9",
                        help="explicit opt-in; revision 9 keeps its historical authority gate")
    parser.add_argument("--declaration-library", type=Path,
                        help="explicit private rev11 native declaration fixture SO")
    parser.add_argument("--declare-ctl", action="store_true",
                        help="explicitly include revision 11 example control declarations")
    parser.add_argument("--declaration-report", action="store_true",
                        help="metadata-only revision 11 result after native consumption")
    parser.add_argument("--preflight-library", type=Path,
                        help="explicit private host fixture; print a metadata-only audit instead of shell")
    parser.add_argument("--review-bundle-report", type=Path,
                        help="rev11 display-only import of a completed local review report; '-' reads stdin")
    args = parser.parse_args()
    if args.review_bundle_report is not None:
        if (args.template_revision != "11" or args.profile != "qishui" or
                args.declaration_library is not None or args.preflight_library is not None or
                args.declare_ctl or args.declaration_report):
            parser.error("review report import requires revision 11 qishui without generation options")
        from review_report_draft import consume_report
        try:
            result = consume_report(args.review_bundle_report)
        except Invalid:
            parser.exit(2, "review report import refused\n")
        # Fixed local consumer output only. Imported observations never qualify
        # a generated candidate or enter any native write/admission callback.
        import sys
        sys.stdout.buffer.write(result)
        return 0
    if args.template_revision == "11":
        if args.profile != "qishui" or not args.declaration_library or args.preflight_library:
            parser.error("revision 11 requires qishui and --declaration-library; old preflight capacity is insufficient")
        from generate_rev11_draft import NativeDeclarationOwner, render
        try:
            result = render(NativeDeclarationOwner(args.declaration_library), ctl=args.declare_ctl,
                            report_only=args.declaration_report)
        except Invalid as error:
            parser.exit(2, "revision 11 refused: " + str(error) + "\n")
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":"))
              if args.declaration_report else result, end="\n" if args.declaration_report else "")
        return 0
    if args.declaration_library or args.declare_ctl or args.declaration_report:
        parser.error("declaration options require --template-revision 11")
    # Only synthetic placeholders and inert shell text can leave this CLI.
    header = render_qishui() if args.profile == "qishui" else render_navigation()
    if args.preflight_library:
        from preflight_draft import NativeOwner
        result = audit(header, "qishui" if args.profile == "qishui" else "amap",
                       NativeOwner(args.preflight_library))
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        return 0 if result["saveable"] else 2
    print(header, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
