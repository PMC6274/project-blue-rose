import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from bluerose import corpus, research


class AnalysisTest(unittest.TestCase):
    def setUp(self):
        self.record = {
            "naid": "1",
            "agency": "FAA",
            "title": "Example",
            "catalog_url": "https://catalog.archives.gov/id/1",
            "reported_area": "Washington, DC",
            "date_check": "match",
            "reported_date": "2023-02-03",
        }

    def test_mapping(self):
        self.assertEqual(research.state_for("Washington, DC"), "District of Columbia")
        self.assertEqual(research.state_for("City, Florida(PSP)"), "Florida")
        self.assertEqual(research.state_for("Town, ME"), "Maine")
        for area in [None, "Atlantic Ocean", "Grand Turk, Turks and Caicos Islands"]:
            self.assertIsNone(research.state_for(area))

    def test_report_level_terms_and_pair(self):
        text = "Washington Operations Center\nLatitude: 39.231 Latitude: -87.334"
        r = research.derive(
            self.record, text + "\nLight lights. No radar return. Satellite."
        )
        self.assertEqual((r["inferred_lat"], r["inferred_lon"]), (39.23, -87.33))
        self.assertEqual([r[k] for k in ("lights", "radar", "satellite")], [1, 1, 1])
        self.assertFalse(research.derive(self.record, "flight daylight")["lights"])
        self.assertIsNone(
            research.derive(self.record, text.replace("-87", "181"))["inferred_lat"]
        )

    def test_stamp(self):
        self.assertEqual(
            corpus.body_words("THIS PAGE IS DECLASSIFIED IAW EO 13526\n01234567"), 0
        )
        self.assertTrue(
            corpus.needs_retry(
                {
                    "method": "ocr",
                    "confidence": 78,
                    "text": "Five faint words are present",
                }
            )
        )

    def test_cached_pages_and_local_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "cache" / corpus.REV / "abc"
            folder.mkdir(parents=True)
            doc = {
                "file_id": "9",
                "naid": "1",
                "agency": "FAA",
                "sha256": "abc",
                "pages": 1,
            }
            with self.assertRaises(ValueError):
                research.read_cache(root, doc)
            text = "Sample phrase in a report. Lights."
            (folder / "000000.json").write_text(
                json.dumps(
                    [
                        {
                            "page": 1,
                            "text": text,
                            "method": "native",
                            "native_chars": len(text),
                            "confidence": None,
                            "review": False,
                        }
                    ]
                )
            )
            docs, reports, pages = research.generate(root, [doc], {"1": self.record})
            self.assertEqual(reports[0]["lights"], 1)
            self.assertNotIn("text", pages[0])
            self.assertEqual((root / "text" / "9.txt").read_text(), text)
            db = sqlite3.connect(root / "research.sqlite")
            self.assertEqual(
                db.execute(
                    "SELECT count(*) FROM search WHERE search MATCH 'phrase'"
                ).fetchone()[0],
                1,
            )
            db.close()
            docs[0]["title"] = "</script><img>"
            research.dashboard(root / "index.html", docs, reports)
            html = (root / "index.html").read_text(encoding="utf-8")
            self.assertNotIn(text, html)
            self.assertNotIn("</script><img>", html)
