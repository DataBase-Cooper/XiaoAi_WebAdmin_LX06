"""Read-only check of A's I0 content pins; not a build or public test framework."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = "bf7c21b73ef66fb4a013c3d60ab091900d1f280d"
AUTHORITY = "e2cc3dbeb6a36b5228a4150fb8784999046f1d8a8c0ef5b30900e5fc3befbaab"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    assert sha(ROOT / "docs/plan/LX06-总方案-latest.md") == AUTHORITY
    for contract in ("K1", "K2", "K4"):
        folder = ROOT / "docs/plan/parallel-contracts-20261110" / contract
        manifest = json.loads((folder / "manifest.json").read_text())
        assert manifest["owner"] == "A" and manifest["base"] == BASE
        assert manifest["status"] == "I0-draft-not-frozen"
        expected = set(manifest["files"])
        actual = {p.name for p in folder.iterdir() if p.is_file() and p.name != "manifest.json"}
        assert actual == expected, (contract, "unindexed files")
        for name, digest in manifest["files"].items():
            assert "/" not in name and "\\" not in name
            path = folder / name
            assert sha(path) == digest, (contract, name, "content changed")
            raw = path.read_bytes()
            assert b"\r" not in raw and raw.endswith(b"\n"), (contract, name, "LF")
            assert all(line.rstrip() == line for line in raw.splitlines()), (contract, name, "whitespace")
        for name, digest in manifest["source_refs"].items():
            assert sha(ROOT / name) == digest, (contract, name, "source pin drift")
        for name in manifest.get("missing_source_refs", []):
            assert not (ROOT / name).exists(), (contract, name, "missing input appeared; review before repinning")
        print(contract, "content/source pins match; I0 only")


if __name__ == "__main__":
    main()
