import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bluerose import pursue, raw


class OfficialSourcesTests(unittest.TestCase):
    def test_catalog_and_downloads(self):
        expected = [
            d
            for d in json.loads(raw.MANIFEST.read_bytes())
            if d["url"].startswith("https://www.war.gov/medialink/")
        ]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (root / "index.csv").open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["Type", "PDF | Image Link"])
                for item in expected:
                    writer.writerow(
                        ["PDF" if item["path"].endswith(".pdf") else "IMG", item["url"]]
                    )
            records = pursue.assets(root)
            self.assertEqual(len(records), 446)
            self.assertEqual(sum(d["kind"] == "pdf" for d in records), 416)
            doc = next(d for d in records if d["kind"] == "pdf")
            with patch.object(
                pursue, "transfer", side_effect=OSError("403")
            ) as transfer:
                with self.assertRaises(OSError):
                    pursue.fetch_pdf(root, doc)
                transfer.assert_called_once()
                self.assertEqual(transfer.call_args.args[0], doc["source_url"])

    def test_catalog_refusal(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(pursue, "transfer", side_effect=OSError("403")) as transfer,
        ):
            with self.assertRaises(OSError):
                pursue.inputs(Path(tmp))
            transfer.assert_called_once()
            self.assertEqual(transfer.call_args.args[0], pursue.CATALOG_URL)

    def test_methods(self):
        html = (raw.MANIFEST.parents[2] / "docs/index.html").read_text()
        methods = html.split('<dialog id="methods">')[1].split("</dialog>")[0]
        self.assertIn(pursue.CATALOG_URL, methods)
        self.assertIn("war-verification.csv", methods)
        self.assertNotIn("mirror", methods.lower())
