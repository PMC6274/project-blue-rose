import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from bluerose import catalog, download, release


class TempTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "catalog"
        self.folder.mkdir()
        self.series = catalog.SERIES["FAA"]
        self.export = self.folder / f"{self.series}.json"
        self.url = ("https://catalog.archives.gov/medialz/electronic-records/"
                    f"rg-615/{self.series}/example.pdf")
        self.row = dict(title="UAP  1/2/2024", naId=123, scopeAndContentNote=(
            "Reported to HQ. The event was reported in the Dayton, Ohio area on January 3, 2024."),
            digitalObjects=[dict(objectId="8", objectUrl=self.url, objectFileSize=8)])

    def test_dates(self):
        rec, _ = catalog.parse("FAA", self.row)
        self.assertEqual(rec["date_check"], "conflict")
        self.assertEqual(rec["title_date"], "2024-01-02")
        self.assertEqual(rec["reported_date"], "2024-01-03")
        self.assertEqual(rec["reported_area"], "Dayton, Ohio")
        self.assertEqual(catalog.faa_fields("UAP2/3/2023", "reported on February 3, 2023."),
                         ("2023-02-03", "2023-02-03", None, "match"))
        self.assertEqual(catalog.faa_fields("None", ""), (None, None, None, "incomplete"))

    def test_deduplication(self):
        self.export.write_text(json.dumps([self.row, self.row]))
        self.assertEqual(len(catalog.load(self.folder, ["FAA"])[0]), 1)
        self.export.write_text(json.dumps([self.row, dict(self.row, title="other")]))
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            catalog.load(self.folder, ["FAA"])

    def test_block_unknown_host(self):
        self.row["digitalObjects"][0]["objectUrl"] = "https://example.com/test.pdf"
        with self.assertRaises(ValueError):
            catalog.parse("FAA", self.row)

    def test_bundle_and_output(self):
        self.export.write_text(json.dumps([self.row]))
        (self.root / "bundles").mkdir()
        with zipfile.ZipFile(self.root / "bundles" / f"{self.series}.zip", "w") as archive:
            archive.writestr("example.pdf", b"%PDF-test")
        with patch.object(catalog, "SERIES", {"FAA": self.series}), patch("builtins.print"):
            release.build(self.root, self.root / "dist", audit=True)
        con = sqlite3.connect(self.root / "dist" / "blue-rose.sqlite")
        self.addCleanup(con.close)
        self.assertEqual(con.execute("select bytes,bundle_bytes,size_conflict from objects").fetchone(),
                         (8, 9, 1))
        self.assertFalse(con.execute("pragma foreign_key_check").fetchall())

    def test_fbi_partial_manifest(self):
        series = catalog.SERIES["FBI"]
        row = dict(self.row, totalDigitalObjects=[2],
                   variantControlNumbers=[{"number": "065UAP001_redacted"}])
        row["firstDigitalObject"] = row.pop("digitalObjects")
        row["firstDigitalObject"][0]["objectUrl"] = self.url.replace(self.series, series)
        (self.folder / f"{series}.json").write_text(json.dumps([row]))
        (self.root / "bundles").mkdir()
        with zipfile.ZipFile(self.root / "bundles" / f"{series}.zip", "w") as archive:
            archive.writestr("example.pdf", b"%PDF-test")
            archive.writestr("065UAP001_redacted.pdf", b"%PDF-test")
        records, files, _ = catalog.load(self.folder, ["FBI"], audit=True)
        self.assertEqual(records[0]["listed_objects"], 1)
        self.assertEqual(len(files), 2)
        self.assertIsNone(files[-1]["url"])


class TransferTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"doc.pdf"
        self.url = "https://catalog.archives.gov/fixture.pdf"
        client = patch("bluerose.download.session")
        self.get = client.start().return_value.get
        self.addCleanup(client.stop)
        self.response = MagicMock(status_code=200, headers={"ETag": '"v1"'})
        self.response.__enter__.return_value = self.response
        self.response.iter_content.return_value = [b"%PDF-content"]
        self.get.return_value = self.response

    def test_cache_and_corruption(self):
        download.transfer(self.url, self.path)
        self.assertEqual(download.transfer(self.url, self.path), "cached")
        self.path.write_bytes(b"broken")
        self.assertEqual(download.transfer(self.url, self.path), "downloaded")
        self.assertEqual(self.get.call_count, 2)

    def test_resume(self):
        self.path.with_suffix(".pdf.part").write_bytes(b"%PDF-")
        self.path.with_suffix(".pdf.resume").write_text(json.dumps({"url": self.url, "etag": '"v1"'}))
        self.response.status_code = 206
        self.response.headers["Content-Range"] = "bytes 5-11/12"
        self.response.iter_content.return_value = [b"content"]
        download.transfer(self.url, self.path, 12)
        self.assertEqual(self.path.read_bytes(), b"%PDF-content")
        self.assertEqual(self.get.call_args.kwargs["headers"]["Range"], "bytes=5-")

    def test_bad_response_preserves_prior_version(self):
        self.path.write_bytes(b"original")
        self.response.iter_content.return_value = [b"<HTML>Error"]
        with self.assertRaises(ValueError):
            download.transfer(self.url, self.path)
        self.assertEqual(self.path.read_bytes(), b"original")

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            download.transfer(self.url, self.path, 100)
        self.assertFalse(self.path.exists())
