import contextlib
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlsplit

from bluerose import raw, update


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.item = {
            "uid": "WAR-new",
            "version": "1",
            "url": "https://www.war.gov/medialink/ufo/new.pdf",
            "ext": ".pdf",
            "title": "Test",
        }

    def test_dry_and_failure(self):
        with patch.object(update, "fetch", side_effect=OSError("403")) as fetch:
            self.assertEqual(update.sync(self.root, [self.item], True), 0)
            fetch.assert_not_called()
            self.assertEqual(update.sync(self.root, [self.item]), 1)
            self.assertFalse((self.root / "updates/history.json").exists())

    def test_versions_and_cross_source_aliases(self):
        def transfer(url, path):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"%PDF-" + content)

        content = b"1"
        with patch.object(update.download, "transfer", side_effect=transfer) as fetch:
            other = dict(
                self.item, uid="NARA-999", url="https://catalog.archives.gov/other.pdf"
            )
            self.assertEqual(update.sync(self.root, [self.item, self.item, other]), 0)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(update.sync(self.root, [other, self.item]), 0)
            self.assertEqual(fetch.call_count, 2)
            content = b"2"
            self.assertEqual(update.sync(self.root, [dict(self.item, version="2")]), 0)
            log = json.loads((self.root / "updates/history.json").read_bytes())
            self.assertEqual(len(log), 3)
            self.assertEqual(log[0]["path"], log[1]["path"])
            self.assertNotEqual(log[2]["path"], log[1]["path"])
            self.assertEqual(len(list((self.root / "updates/files").iterdir())), 2)

    def test_official_only(self):
        with patch.object(update, "read", side_effect=OSError("403")) as read:
            self.assertEqual(update.run(self.root, "war", True), 1)
            read.assert_called_once_with(update.WAR)
        rows = json.loads(raw.MANIFEST.read_bytes())
        self.assertEqual(sum("www.war.gov/" in d["url"] for d in rows), 446)
        for d in rows:
            self.assertIn(
                urlsplit(d["url"]).hostname,
                {
                    "catalog.archives.gov",
                    "www.war.gov",
                    "d34w7g4gy10iej.cloudfront.net",
                },
            )

    def test_dvids_and_untrusted_links(self):
        row = {
            "Type": "AUD",
            "DVIDS Video ID": "123",
            "Title": "Test",
            "PDF | Image Link": "https://example.com/other.pdf",
        }
        item = next(update.war_items([row]))
        self.assertEqual(item["uid"], "DVIDS-123")
        with self.assertRaises(ValueError):
            list(update.war_items([dict(row, Type="PDF")]))
        with (
            patch.object(
                update,
                "read",
                return_value=b'<source src="https://example.com/test.mp4">',
            ),
            self.assertRaises(ValueError),
        ):
            update.resolve(item)
