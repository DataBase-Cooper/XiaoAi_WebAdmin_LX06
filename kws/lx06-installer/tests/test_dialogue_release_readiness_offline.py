"""Read-only source inventory, NOT a packaging gate or final-artifact audit.

Run: python -m unittest discover -s tests -p test_dialogue_release_readiness_offline.py -v
No packager is imported or executed. Inventory success is NOT release readiness.
For the actual offline regression diagnostic and BLOCKED status, run
``python3 tests/dialogue_readiness_reporter.py`` on Linux/WSL with private TMPDIR.
Neither this inventory nor the diagnostic enforces a packaging gate.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Search live top-level build/release source only, not archived build trees,
# third-party sources, tests, generated artifacts, or arbitrary external tools.
# These are candidate entrypoints, not proof that no other path exists.
PATTERN = re.compile(
    r"ZipFile\([^\n]*(?:['\"](?:w|x)['\"]|ZIP_DEFLATED)|"
    r"\b(?:mksquashfs|Compress-Archive)\b|"
    r"(?:boot\.img.*root\.squashfs|root\.squashfs.*boot\.img)|"
    r"scripts[\\/]build_release\.py", re.I)
INPUT = re.compile(r'(?i)copytree\(|copy2\(|unsquashfs|(?:BASE|SOURCE|STAGE|IMAGES)\s*=|regular_input\(')
DIRECT = re.compile(r'(?i)dialogue-core|lx06-dialogued|LX06_DIALOGUED')


def inventory():
    files = [ROOT / 'build_windows.bat', ROOT / 'build' / 'package.ps1']
    for dirname in ('scripts', 'tools'):
        files.extend(p for p in (ROOT / dirname).iterdir()
                     if p.is_file() and p.suffix in ('.py', '.sh', '.ps1', '.bat'))
    results = []
    for path in sorted(set(files)):
        if not path.is_file():
            continue
        lines = path.read_text(encoding='utf-8', errors='replace').splitlines()
        hits = [(n, line.strip()[:180]) for n, line in enumerate(lines, 1)
                if PATTERN.search(line)]
        if not hits:
            continue
        direct = [(n, line.strip()[:180]) for n, line in enumerate(lines, 1)
                  if DIRECT.search(line)]
        inputs = [(n, line.strip()[:180]) for n, line in enumerate(lines, 1)
                  if INPUT.search(line)]
        results.append((path.relative_to(ROOT).as_posix(), hits, direct, inputs))
    return results


class OfflineReleaseReadiness(unittest.TestCase):
    def test_inventory_is_read_only_and_shows_uncertainty(self):
        rows = inventory()
        names = {row[0] for row in rows}
        for required in ('scripts/package_rc24.py', 'scripts/package_rc24_spacing.py',
                         'scripts/build_release.py', 'scripts/online_upgrade_package.py',
                         'tools/build_rc24_images.py', 'build/package.ps1'):
            self.assertIn(required, names)
        print('\nSOURCE-ONLY candidate inventory; inclusion UNKNOWN unless final inputs, '
              'nested payloads and selection paths are inspected; not a guard.')
        for name, hits, direct, inputs in rows:
            print(f'{name}: dialogue-core=UNKNOWN (inherited/selected bytes not inspected)')
            for n, line in hits[:2]:
                print(f'  packaging indicator {name}:{n}: {line}')
            for n, line in inputs[:2]:
                print(f'  input/inheritance indicator {name}:{n}: {line}')
            for n, line in direct[:2]:
                print(f'  dialogue reference {name}:{n}: {line}')
        print('Scope excludes external tools, alternate directories, generated/archived scripts, '
              'installer-time modifications and publication mechanisms. Indicators may include '
              'non-packaging helper scripts; absence of a match is not exclusion evidence.')


if __name__ == '__main__':
    unittest.main()
