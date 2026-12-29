import json
import re
import unittest

from examples.cases import SITE, evidence


class CaseTests(unittest.TestCase):
    def test_case_evidence(self):
        self.assertEqual(
            [(term, len(pages)) for _, term, pages, _ in evidence()],
            [
                ("destroyed", 2),
                ("mogul", 7),
                ("bogey", 1),
                ("radar", 18),
                ("parallax", 3),
                ("lanterns", 2),
            ],
        )

    def test_navigation_and_audio(self):
        html = (SITE / "cases.html").read_text()
        self.assertEqual(
            re.findall(r'<article id="(.*?)">', html),
            ["roswell", "gemini", "radar", "gofast", "aguadilla"],
        )
        for name in ("index.html", "media.html"):
            self.assertIn('href="cases.html"', (SITE / name).read_text())
        rows = {d["preview"]: d for d in json.loads((SITE / "media.json").read_bytes())}
        for article in html.split("<article ")[1:]:
            clips = re.findall(r'data-t="([0-9.]+)"', article)
            if clips:
                path = re.search(r'<audio .*?src="([^"]+)"', article)[1]
                self.assertTrue((SITE / path).is_file())
                starts = {s[0] for s in rows[path]["segments"]}
                self.assertTrue(all(float(c) in starts for c in clips))
