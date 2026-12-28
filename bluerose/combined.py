"""Build a provenance-preserving combined atlas from verified PDF batches."""

import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from urllib.parse import quote, unquote

from .geography import indexed_documents
from .pursue import assets, key, read_csv
from .research import ASSETS, PATTERNS, STATES, csv_file, read_cache

AGENCIES = {
    "Department of War": "DOW",
    "Federal Aviation Administration": "FAA",
    "Department of Energy": "DOE",
    "Department of State": "STATE",
    "Local Law Enforcement": "LLE",
    "Executive Office of the President": "EOP",
    "National Archives and Records Administration": "NARA",
    "U.S. Government": "USG",
    "Intelligence Community Agency": "ICA",
    "Office of the Director of National Intelligence": "ODNI",
}
COUNTRIES = {
    g["properties"]["name"]
    for g in json.loads((ASSETS / "world.json").read_bytes())["objects"]["countries"][
        "geometries"
    ]
}
CABLES = {
    "001": ("651228902", "85 PORT MORESBY 199"),
    "002": ("651228911", "94 DUSHANBE 259"),
    "003": ("651326428", "01 MOSCOW 13169"),
    "004": ("651326430", "04 ASHGABAT 1028"),
    "005": ("651326432", "23 MEXICO 2544"),
}
# These pairs have different bytes but are editions of the same report.
EDITIONS = {"499915939": "493470289", "499915933": "493470301"}


# Confirmed shared report text. Keep any contradictory catalog fields on each row.
REPRINTS = {
    "499915432": ("499915431", "Identical Skywatch text · conflicting reported areas"),
    "499915473": ("499915469", "Identical Skywatch text and timestamp"),
    "499915646": ("499915645", "Identical Skywatch text · conflicting reported areas"),
    "596347923": ("596347891", "Same two magazine pages · separate article titles"),
    "596347949": ("596347891", "Same two magazine pages · separate article titles"),
    "P-d3039ed486d8400b": (
        "P-b5a4f68efde90279",
        "Sary Shagan · same 3-page CIA report, different scans",
    ),
}
# Different forms with matching dates and distinctive narrative details.
EVENT_LINKS = {
    "P-f4e32ad8b05c4258": "499915791",
    "P-1c47e3578396b739": "499915899",
    "P-60e640a9d1bf40d8": "499915930",
}


def region(area):
    if area == "Georgia":
        return "Georgia"  # Tbilisi cable
    part = area.split(", ")[-1]
    if (
        part in STATES
        or part in {"U.S.", "MI", "Washington, D.C.", "Virginia and West Virginia"}
        or area.endswith("United States")
        or area == "Washington, D.C."
    ):
        return "United States"
    if part in COUNTRIES or part == "Guam":
        return part
    return ""


def catalog(root):
    rows = read_csv(root / "index.csv")
    lookup = {
        (d["kind"], key(d["source_url"])): d
        for d in assets(root)
        if d["kind"] in ("pdf", "image")
    }
    releases = sorted(
        {datetime.strptime(r["Release Date"], "%m/%d/%y").date() for r in rows}
    )
    for r in rows:
        kind = {"IMG": "Image", "VID": "Video", "AUD": "Audio", "PDF": "PDF"}[
            r["Type"].strip()
        ]
        date = datetime.strptime(r["Release Date"], "%m/%d/%y").date()
        title = " ".join(r["Title"].split())
        area = r["Incident Location"].strip()
        if kind in ("Video", "Audio"):
            vid = r["DVIDS Video ID"].strip()
            if not vid.isdigit():
                raise ValueError(title)
            url = "https://www.dvidshub.net/video/" + vid
            uid = "DVIDS-" + vid
            sha = size = ""
            reason = "DVIDS identifier"
        else:
            link = r["PDF | Image Link"].strip()
            if not link.startswith("https://www.war.gov/medialink/"):
                raise ValueError(link)
            url = quote(unquote(link), safe=":/-_.~")
            asset = lookup[kind.lower(), key(link)]
            sha, size = asset["sha256"], asset["size_bytes"]
            uid = "P-" + sha[:16]
            reason = "Verified PDF" if kind == "PDF" else "Image manifest"
        canonical = uid
        if uid == "DVIDS-1007720":
            uid += "-b" if "PR057b" in title else "-a"
            reason = "Shared DVIDS target, two catalog titles"
        match = re.match(r"State Department UAP Cable (\d+)", title)
        if match:
            canonical, mrn = CABLES[match[1]]
            reason = "Same diplomatic cable · " + mrn
        yield {
            "naid": uid,
            "file_id": uid,
            "agency": AGENCIES.get(r["Agency"], r["Agency"]),
            "title": title,
            "sha256": sha,
            "actual_bytes": size,
            "source": "PURSUE",
            "kind": kind,
            "url": url,
            "release": f"R{releases.index(date) + 1:02}",
            "released": str(date),
            "incident_date": r["Incident Date"].strip(),
            "region": region(area),
            "evidence": "PURSUE · " + (area or "Missing"),
            "pairing": " | ".join(filter(None, [r["Video Pairing"], r["PDF Pairing"]])),
            "canonical": canonical,
            "reason": reason,
        }


def annotate(rows):
    hashes = {}
    groups = defaultdict(list)
    peers = {**EVENT_LINKS, **{v: k for k, v in EVENT_LINKS.items()}}
    for d in rows:
        d["event_candidate"] = peers.get(d["naid"], "")
        if d["naid"] in REPRINTS:
            d["canonical"], d["reason"] = REPRINTS[d["naid"]]
        if d["sha256"]:
            k = (d["kind"], d["sha256"])
            d["canonical"] = hashes.setdefault(k, d["canonical"])
        groups[d["canonical"]].append(d)
    for uid, group in groups.items():
        group.sort(key=lambda d: d["naid"] != uid)
        if group[0]["naid"] != uid and not uid.startswith("DVIDS-"):
            raise ValueError(f"Missing canonical row {uid}")
        for i, d in enumerate(group):
            d["copies"] = len(group)
            d["primary"] = int(i == 0)
            d["related"] = " | ".join(r["naid"] for r in group if r is not d)
            d["other_urls"] = " | ".join(
                r["url"] for r in group if r is not d and r["url"] != d["url"]
            )
            if len(group) > 1:
                d["reason"] = group[-1]["reason"]


def compile_rows(data, docs, reports, counts):
    rows = indexed_documents(docs, reports)
    texts = {}
    for d in rows:
        nid = d["naid"]
        d.update(
            source="NARA",
            kind="PDF",
            url="https://catalog.archives.gov/id/" + nid,
            release="",
            released="",
            incident_date="",
            pairing="",
            canonical=EDITIONS.get(nid, nid),
            reason="Annual report edition" if nid in EDITIONS else "NARA PDF",
        )
        texts[nid] = (data / "text" / (d["file_id"] + ".txt")).read_text()
    for d in catalog(data / "pursue"):
        rows.append(d)
        d.update(
            pages=0,
            native=0,
            ocr=0,
            review=0,
            empty=0,
            attempted=0,
            characters=0,
            catalog_bytes="",
            terms="",
        )
        if d["kind"] != "PDF":
            continue
        d["pages"] = counts[d["sha256"]]
        pages = read_cache(data, d)
        text = "\n".join(p["text"] for p in pages)
        texts[d["naid"]] = text
        methods = Counter(p["method"] for p in pages)
        d.update(
            native=methods["native"],
            ocr=methods["ocr"],
            empty=methods["empty"],
            review=sum(p["review"] for p in pages),
            attempted=sum(p["confidence"] is not None for p in pages),
            characters=len(text.strip()),
            terms="|".join(k for k, p in PATTERNS.items() if p.search(text)),
        )
    if len(rows) != 1307 or len({r["naid"] for r in rows}) != len(rows):
        raise ValueError("Unexpected release coverage or duplicate IDs")
    annotate(rows)
    rows.sort(key=lambda d: -d["primary"])
    return rows, texts


def candidates(texts):
    """Shortlist similar texts by four-word shingles. Never auto-merge OCR."""
    import zlib

    sets = {}
    for nid, text in texts.items():
        words = re.findall("[a-z0-9]{2,}", text.lower())
        sets[nid] = {
            zlib.crc32(" ".join(words[i : i + 4]).encode())
            for i in range(len(words) - 3)
        }
    # Compare only comparable sizes. Iterate over the shorter set.
    ordered = sorted(sets, key=lambda k: len(sets[k]))
    for i, a in enumerate(ordered):
        n = len(sets[a])
        if n < 32:
            continue
        for b in ordered[i + 1 :]:
            m = len(sets[b])
            if m > n / 0.65:
                break
            common = len(sets[a] & sets[b])
            score = common / (n + m - common)
            if score >= 0.65:
                yield {
                    "left": a,
                    "right": b,
                    "similarity": round(score, 4),
                    "shared": common,
                }


def publish_site(destination, rows, reports):
    from .research import dashboard

    destination.mkdir(parents=True, exist_ok=True)
    (destination / ".nojekyll").touch()
    dashboard(destination / "index.html", rows, reports)


def build(data, source, out, counts):
    from tools.build_pages import tables

    from .release import digest

    docs, reports = tables(source)
    rows, texts = compile_rows(data, docs, reports, counts)
    out.mkdir(parents=True, exist_ok=True)
    similar = list(candidates(texts))
    groups = {r["naid"]: r["canonical"] for r in rows}
    for pair in similar:
        pair["decision"] = (
            "merged" if groups[pair["left"]] == groups[pair["right"]] else "review"
        )
    csv_file(out / "similarity.csv", similar)
    csv_file(out / "records.csv", rows)
    csv_file(out / "unique.csv", [d for d in rows if d["primary"]])
    (out / "records.json").write_text(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    paths = [
        out / name
        for name in ("records.csv", "unique.csv", "records.json", "similarity.csv")
    ]
    (out / "SHA256SUMS").write_text("".join(f"{digest(p)}  {p.name}\n" for p in paths))
    print(
        len(rows),
        "source records,",
        sum(d["primary"] for d in rows),
        "canonical records",
    )
