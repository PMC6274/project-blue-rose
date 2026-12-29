"""Reproduce the five reading guides using only the published website indexes."""
import json
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "docs"
QUERIES = [
    ("Roswell", "596347921", "destroyed"),
    ("Roswell", "596347939", "mogul"),
    ("Gemini 7", "P-1fe6258aa15843c8", "bogey"),
    ("Washington", "P-7ca0c7a9d675597f", "radar"),
    ("Go Fast", "499915940", "parallax"),
    ("Aguadilla", "499915942", "lanterns"),
]


def evidence():
    index = json.loads((SITE / "pages.json").read_bytes())
    docs = {d["canonical"]: d for d in index["docs"]}
    for case, uid, term in QUERIES:
        doc = docs[uid]
        start = doc["start"]
        pages = [
            p - start + 1
            for p in index["words"][term]
            if start <= p < start + doc["pages"]
        ]
        yield case, term, pages, doc["url"]


if __name__ == "__main__":
    for case, term, pages, url in evidence():
        print(case, term, pages, url)
    for d in json.loads((SITE / "media.json").read_bytes()):
        start = {"DVIDS-1006119": 75, "DVIDS-1032655": 557}.get(d["id"])
        if start:
            for t, _, line in d["segments"]:
                if start <= t < start + 50:
                    print(d["id"], f"{int(t)//60}:{int(t)%60:02d}", line)
