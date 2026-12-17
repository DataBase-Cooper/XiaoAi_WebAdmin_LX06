"""Regression checks for the DATA-model OTA system slot."""
import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
import unittest


root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "wake_build_ota", root / "scripts/wake_models/build_ota.py"
)
ota = importlib.util.module_from_spec(spec)
original_path = sys.path[:]
try:
    sys.path.insert(0, str(root / "scripts"))
    spec.loader.exec_module(ota)
finally:
    sys.path[:] = original_path


class SystemImageTest(unittest.TestCase):
    def test_slot_and_superblock(self):
        limit = 39_583_744
        self.assertEqual(limit, ota.ROOTFS_BUDGET_BYTES)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "root.squashfs"
            header = bytearray(96)
            struct.pack_into("<4s", header, 0, b"hsqs")
            struct.pack_into("<I", header, 12, 131072)
            struct.pack_into("<HH", header, 20, 4, 17)
            struct.pack_into("<HH", header, 28, 4, 0)
            struct.pack_into("<Q", header, 40, limit - 32)
            with path.open("wb") as f:
                f.write(header)
                f.truncate(limit)
            ota.verify_system_image(path)
            for offset, fmt, bad in [
                (0, "4s", b"abcd"), (12, "I", 1048576), (20, "H", 1),
                (22, "H", 20), (28, "H", 3), (30, "H", 1),
                (40, "Q", limit + 1), (40, "Q", 0),
            ]:
                with self.subTest(offset=offset, bad=bad):
                    changed = header.copy()
                    struct.pack_into("<" + fmt, changed, offset, bad)
                    with path.open("r+b") as f:
                        f.write(changed)
                    with self.assertRaises(ValueError):
                        ota.verify_system_image(path)
            for size in (limit + 1, 95):
                with path.open("wb") as f:
                    f.write(header)
                    f.truncate(size)
                with self.assertRaises(ValueError):
                    ota.verify_system_image(path)


if __name__ == "__main__":
    unittest.main()
