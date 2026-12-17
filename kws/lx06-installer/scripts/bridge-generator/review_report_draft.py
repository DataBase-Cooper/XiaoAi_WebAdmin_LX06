"""LX06_TEST_FIXTURE_ONLY: generator CLI -> existing read-only JS consumer.

Importing a completed local observation does not verify its origin, freshness
or relationship to a generated candidate. No native library, owner or writer
is loaded. Node is a host-only presentation dependency for this explicit mode.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys

from settings_draft import Invalid

MAX_INPUT_BYTES = 16 * 1024 * 1024
DRIVER = Path(__file__).with_name("review_report_draft.cjs")


def consume_report(path):
    try:
        if str(path) == "-":
            raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        else:
            with Path(path).open("rb") as source:
                raw = source.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise Invalid("review_report_import")
        node = shutil.which("node") or shutil.which("node.exe")
        if not node:
            raise Invalid("review_report_import")
        driver = str(DRIVER)
        # WSL may have only the Windows host Node already used by A's tests.
        # Use an argument array and fixed source path, never a shell command.
        if os.name != "nt" and node.lower().endswith(".exe"):
            driver = subprocess.run(["wslpath", "-w", driver], capture_output=True,
                                    check=True, text=True, timeout=5).stdout.strip()
        result = subprocess.run([node, driver], input=raw, capture_output=True, timeout=30)
        if result.returncode or result.stderr or not result.stdout:
            raise Invalid("review_report_import")
        return result.stdout
    except (OSError, ValueError, subprocess.SubprocessError):
        # Local paths, report contents and subprocess exceptions stay private.
        raise Invalid("review_report_import") from None
