"""Page-level word postings. Keep raw OCR in the private cache."""

import json
import re
from collections import defaultdict
from pathlib import Path

from bluerose.research import read_cache
from tools.media_fetch import RECORDS


def terms(text):
    return set(
        re.findall(r"\b(?:[a-z]{2,32}|(?:18|19|20)[0-9]{2})\b", text.lower(), re.ASCII)
    )


def build():
    docs = []
    postings = defaultdict(list)
    n = 0
    for d in json.loads(RECORDS.read_bytes()):
        if d["kind"] != "PDF" or not d["primary"]:
            continue
        doc = {
            k: d[k] for k in ["title", "url", "agency", "source", "pages", "canonical"]
        }
        docs.append(dict(doc, start=n))
        for p in read_cache(Path("data"), d):
            for term in sorted(terms(p["text"])):
                postings[term].append(n)
            n += 1
    print(len(docs), n, len(postings))
    Path("docs/pages.json").write_text(
        json.dumps({"docs": docs, "words": postings}, separators=(",", ":"))
    )


if __name__ == "__main__":
    build()
