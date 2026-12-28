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

    def test_public_snapshot(self):
        html = (Path(__file__).resolve().parents[1] / "docs/index.html").read_text()
        payload = json.JSONDecoder().raw_decode(html.split("terms,topo,world}=", 1)[1])[
            0
        ]
        self.assertEqual(len(payload["reports"]), 575)
        self.assertEqual(len(payload["docs"]), 705)
        self.assertEqual(sum(d["pages"] for d in payload["docs"]), 9435)
        self.assertTrue(all("text" not in d for d in payload["docs"]))
        mapped = [d for d in payload["docs"] if d["region"]]
        self.assertEqual(len(mapped), 582)
        self.assertEqual(len({d["region"] for d in mapped}), 20)
        self.assertTrue(all(d["evidence"] for d in mapped))
