import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from bluerose.raw import MANIFEST, acquire
from tools.media_index import terms


class MediaTests(unittest.TestCase):
    def test_raw_snapshot(self):
        rows = json.loads(MANIFEST.read_bytes())
        self.assertEqual(len(rows), 1322)
        self.assertEqual(len({r["path"] for r in rows}), 1322)
        self.assertEqual(sum(r["bytes"] for r in rows), 30021540494)
        for item in rows:
            path = Path(item["path"])
            self.assertFalse(path.is_absolute())
            self.assertNotIn("..", path.parts)
            self.assertTrue(item["url"].startswith("https://"))
            self.assertRegex(item["sha256"], r"^[a-f0-9]{64}$")

    def test_acquire_offline_and_corruption(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = {
                "url": "https://example.org/test.zip",
                "member": "files/one",
                "path": "files/x.mp4",
                "bytes": 3,
                "sha256": hashlib.sha256(b"abc").hexdigest(),
            }
            (root / "bundles").mkdir()
            with ZipFile(root / "bundles/test.zip", "w") as z:
                z.writestr("files/one", b"abc")
            with self.assertRaises(ValueError):
                acquire(root, [row], True)
            self.assertEqual(acquire(root, [row], False), 1)
            self.assertEqual(acquire(root, [row], True), 0)
            path = root / row["path"]
            path.write_bytes(b"xyz")
            with self.assertRaises(ValueError):
                acquire(root, [row], False)
            self.assertEqual(path.read_bytes(), b"xyz")

    def test_staging(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            item = {
                "url": "https://example.org/a",
                "path": "media/a.jpg",
                "bytes": 3,
                "member": "",
                "sha256": hashlib.sha256(b"abc").hexdigest(),
            }

            def transfer(url, p, size):
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"xyz")

            with (
                patch("bluerose.raw.download.transfer", transfer),
                self.assertRaises(ValueError),
            ):
                acquire(root, [item], False)
            self.assertFalse((root / item["path"]).exists())

    def test_page_terms(self):
        self.assertEqual(terms("RADAR radar, A 1952 5551234 AB12"), {"radar", "1952"})

    def test_repetition_filter(self):
        from tools.media_release import clean_segments

        rows = [[i, i + 1, "Echo"] for i in range(4)] + [[4, 5, "OK"]]
        self.assertEqual(clean_segments("abc", rows, 5), ([[4, 5, "OK"]], [[0, 4]]))
