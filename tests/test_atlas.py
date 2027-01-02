import json
import unittest
from pathlib import Path
from xml.etree import ElementTree

from bluerose.geography import indexed_documents, location
from bluerose.research import ASSETS
from tools.generate_logo import render


class AtlasTests(unittest.TestCase):
    def test_regions(self):
        for area, state, expected in [
            ("Washington, DC", "District of Columbia", "United States"),
            ("Nassau, Bahamas", None, "Bahamas"),
            ("San Juan, Puerto Rico", None, "Puerto Rico"),
            ("Grand Turk, Turks and Caicos Islands", None, "Turks and Caicos Islands"),
            ("Cockburn Town, Bahamas", None, ""),
            ("Atlantic Ocean", None, ""),
            (None, None, ""),
        ]:
            with self.subTest(area=area):
                region, _ = location(
                    {"agency": "FAA"}, {"state": state, "reported_area": area}
                )
                self.assertEqual(region, expected)

    def test_cable_uses_subject(self):
        docs = [{"naid": "651228911", "agency": "STATE"}]
        row = indexed_documents(docs, [])[0]
        self.assertEqual(row["region"], "Kazakhstan")
        self.assertIn("p. 2", row["evidence"])
        self.assertNotIn("region", docs[0])

    def test_web_logo(self):
        logo = (ASSETS / "blue-rose-web.svg").read_text()
        self.assertEqual(render(transparent=True), logo)
        self.assertIsNone(ElementTree.fromstring(logo).find("{*}rect"))
        self.assertEqual(render(), (ASSETS / "blue-rose.svg").read_text())
        self.assertEqual(render(), logo)

    def test_public_snapshot(self):
        html = (Path(__file__).resolve().parents[1] / "docs/index.html").read_text()
        payload = json.JSONDecoder().raw_decode(html.split("terms,topo,world}=", 1)[1])[
            0
        ]
        self.assertEqual(len(payload["reports"]), 575)
        self.assertEqual(len(payload["docs"]), 1307)
        self.assertEqual(sum(d["pages"] for d in payload["docs"]), 24179)
        self.assertTrue(all("text" not in d for d in payload["docs"]))
        mapped = [d for d in payload["docs"] if d["region"]]
        self.assertEqual(len(mapped), 936)
        self.assertEqual(len({d["region"] for d in mapped}), 38)
        self.assertTrue(all(d["evidence"] for d in mapped))

        rows = payload["docs"]
        unique = [r for r in rows if r["primary"]]
        self.assertEqual(len({r["canonical"] for r in unique}), 1293)
        self.assertEqual(len(unique), 1293)
        self.assertEqual(sum(bool(r["region"]) for r in unique), 929)
        self.assertEqual(sum(r["kind"] == "PDF" for r in unique), 1108)
        self.assertEqual(len({r["sha256"] for r in rows if r["kind"] == "PDF"}), 1121)
        self.assertEqual(sum(r["source"] == "PURSUE" for r in rows), 602)
        self.assertEqual(sum(bool(r["event_candidate"]) for r in rows), 6)
        self.assertEqual(
            sum(r["source"] == "PURSUE" and r["canonical"].isdigit() for r in rows), 5
        )
        self.assertTrue(
            all(r["pages"] == r["native"] + r["ocr"] + r["empty"] for r in rows)
        )
        self.assertEqual(len({r["url"] for r in rows if r["kind"] == "Video"}), 136)
        self.assertTrue(all(r["url"].startswith("https://") for r in rows))

    def test_pursue_locations(self):
        from bluerose.combined import region

        self.assertEqual(region("Georgia"), "Georgia")
        self.assertEqual(region("Washington, D.C."), "United States")
        self.assertEqual(region("Bahia, Brazil"), "Brazil")
        for area in [
            "CENTCOM",
            "Moon",
            "Atlantic Ocean",
            "Northeastern U.S.; Afghanistan",
            "",
        ]:
            self.assertEqual(region(area), "")
