"""Keep full page text local. Publish only metadata, term flags and quality checks."""

import base64
import csv
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

from .catalog import SERIES, load
from .corpus import BUNDLES, REV, body_words
from .geography import indexed_documents
from .release import digest

ASSETS = Path(__file__).parent / "assets"
TERMS = {
    "Lights": r"lights?",
    "Radar": r"radar",
    "Balloon": r"balloons?",
    "Satellite": r"satellites?",
    "Flashing": r"flashing",
    "Stationary": r"stationary",
    "Triangle": r"triang(?:le|les|ular)",
    "Sphere": r"spher(?:e|es|ical)",
}
PATTERNS = {
    name: re.compile(r"\b" + pattern + r"\b", re.IGNORECASE)
    for name, pattern in TERMS.items()
}
PAIR = re.compile(r"Latitude:\s*(-?\d+(?:\.\d+)?)\s+Latitude:\s*(-?\d+(?:\.\d+)?)")
TOPO = json.loads((ASSETS / "states.json").read_text())
STATES = {g["properties"]["name"] for g in TOPO["objects"]["states"]["geometries"]}


def state_for(area):
    region = (area or "").split(",")[-1].split("(")[0].strip()
    name = {"DC": "District of Columbia", "ME": "Maine"}.get(region, region)
    return name if name in STATES else None


def derive(record, text):
    # These values belong to the WOC form. Their semantics are uncertain.
    match = PAIR.search(text)
    lat = lon = None
    if match and "Washington Operations Center" in text:
        first, second = map(float, match.groups())
        if 15 <= first <= 72 and -180 <= second <= -60:
            lat, lon = round(first, 2), round(second, 2)
    return dict(
        naid=record["naid"],
        reported_date=record["reported_date"],
        date_check=record["date_check"],
        reported_area=record["reported_area"],
        state=state_for(record["reported_area"]),
        inferred_lat=lat,
        inferred_lon=lon,
        form=(
            "Skywatch"
            if "SKYWATCH INCIDENT REPORT" in text
            else "WOC"
            if "Washington Operations Center" in text
            else "Other"
        ),
        **{k.lower(): int(bool(p.search(text))) for k, p in PATTERNS.items()},
    )


def csv_file(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_cache(data, doc):
    folder = data / "cache" / REV / doc["sha256"]
    rows = []
    for part in sorted(folder.glob("*.json")):
        retry = folder / "retry" / part.name
        source = retry if retry.exists() else part
        for row in json.loads(source.read_text(encoding="utf-8")):
            if row["method"] == "ocr":
                row["review"] = body_words(row["text"]) < 12 or row["confidence"] < 65
            rows.append(row)
    if [r["page"] for r in rows] != list(range(1, doc["pages"] + 1)):
        raise ValueError(f"Incomplete page sequence in {doc['file_id']}")
    return rows


def generate(data, manifest, records):
    textdir = data / "text"
    textdir.mkdir(exist_ok=True)
    temp = data / "research.tmp"
    temp.unlink(missing_ok=True)
    con = sqlite3.connect(temp)
    docs, reports, quality = [], [], []
    try:
        con.executescript("""
            CREATE TABLE documents(file_id TEXT PRIMARY KEY, naid TEXT, agency TEXT,
                                   title TEXT, url TEXT, sha256 TEXT, pages INTEGER);
            CREATE TABLE pages(file_id TEXT REFERENCES documents(file_id), page INTEGER,
                               method TEXT, native_chars INTEGER, confidence INTEGER,
                               review INTEGER, text TEXT, PRIMARY KEY(file_id,page));
            CREATE VIRTUAL TABLE search USING fts5(text,content=pages,content_rowid=rowid);
        """)
        for doc in manifest:
            fid = doc["file_id"]
            rec = records[doc["naid"]]
            pages = read_cache(data, doc)
            con.execute(
                "INSERT INTO documents VALUES(?,?,?,?,?,?,?)",
                (
                    fid,
                    rec["naid"],
                    doc["agency"],
                    rec["title"],
                    rec["catalog_url"],
                    doc["sha256"],
                    doc["pages"],
                ),
            )
            con.executemany(
                "INSERT INTO pages VALUES(:file_id,:page,:method,:native_chars,"
                ":confidence,:review,:text)",
                (dict(r, file_id=fid) for r in pages),
            )
            text = "\n\f\n".join(p["text"] for p in pages)
            (textdir / f"{fid}.txt").write_text(text, encoding="utf-8")
            methods = Counter(p["method"] for p in pages)
            docs.append(
                dict(
                    **doc,
                    title=rec["title"],
                    native=methods["native"],
                    ocr=methods["ocr"],
                    empty=methods["empty"],
                    attempted=sum(p["confidence"] is not None for p in pages),
                    review=sum(p["review"] for p in pages),
                    characters=len(text.strip()),
                    terms="|".join(k for k, p in PATTERNS.items() if p.search(text)),
                )
            )
            quality.extend(
                {
                    "file_id": fid,
                    "page": p["page"],
                    "method": p["method"],
                    "confidence": p["confidence"],
                    "review": int(p["review"]),
                    "refined": int(p.get("refined", False)),
                    "characters": len(p["text"]),
                }
                for p in pages
            )
            if doc["agency"] == "FAA":
                reports.append(derive(rec, text))
        con.execute("INSERT INTO search(search) VALUES('rebuild')")
        con.commit()
        if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity check failed")
    finally:
        con.close()
    temp.replace(data / "research.sqlite")
    return docs, reports, quality


def dashboard(path, docs, reports):
    html = (ASSETS / "explorer.html").read_text(encoding="utf-8")
    payload = json.dumps(
        {
            "docs": docs
            if docs and "canonical" in docs[0]
            else indexed_documents(docs, reports),
            "reports": reports,
            "terms": list(TERMS),
            "topo": TOPO,
            "world": json.loads((ASSETS / "world.json").read_text()),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    logo = base64.b64encode((ASSETS / "blue-rose-web.svg").read_bytes()).decode("ascii")
    html = html.replace("__LOGO__", logo)
    html = html.replace("__US_LICENSE__", (ASSETS / "US-ATLAS-LICENSE").read_text())
    html = html.replace(
        "__WORLD_LICENSE__", (ASSETS / "WORLD-ATLAS-LICENSE").read_text()
    )
    path.write_text(
        html.replace("__PAYLOAD__", payload), encoding="utf-8", newline="\n"
    )


def publish(data, out):
    records, objects, sources = load(data / "catalog", audit=True)
    manifest = json.loads((data / "manifest.json").read_text())
    if sorted(d["file_id"] for d in manifest) != sorted(
        o["file_id"] for o in objects if o["format"] == "pdf"
    ):
        raise ValueError("Manifest does not match PDF catalog")
    for source in sources:
        if source["agency"] in BUNDLES and not source["bundle_sha256"]:
            source["bundle_sha256"] = digest(
                data / "bundles" / (SERIES[source["agency"]] + ".zip")
            )
    docs, reports, quality = generate(data, manifest, {r["naid"]: r for r in records})
    out.mkdir(exist_ok=True, parents=True)
    paths = []
    for name, rows in [
        ("documents", docs),
        ("faa", reports),
        ("pages", quality),
        ("inputs", sources),
    ]:
        paths.append(out / f"{name}.csv")
        csv_file(paths[-1], rows)
    paths.append(out / "explorer.html")
    dashboard(paths[-1], docs, reports)
    (out / "SHA256SUMS").write_text(
        "".join(f"{digest(p)}  {p.name}\n" for p in paths),
        encoding="utf-8",
        newline="\n",
    )
    print(len(docs), "documents", len(quality), "pages", len(reports), "FAA reports")
    print(
        {
            k: sum(d[k] for d in docs)
            for k in ("native", "ocr", "empty", "attempted", "review")
        }
    )
    print(
        "Local full text:",
        data / "research.sqlite",
        "Dashboard:",
        out / "explorer.html",
    )
