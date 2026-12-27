"""Build all distributions from the same normalized records."""
import csv
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path

from .catalog import load, SOURCE


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def analysis(records, objects):
    faa = [r for r in records if r["agency"] == "FAA"]
    dates = Counter(r["date_check"] for r in faa)
    years = Counter(r["reported_date"][:4] for r in faa if r["reported_date"])
    counts = Counter(r["agency"] for r in records)
    partial = [r for r in records if r["listed_objects"] < r["declared_objects"]]
    declared = sum(r["declared_objects"] for r in records)
    areas = sum(bool(r["reported_area"]) for r in faa)
    lines = [
        "# Project Blue Rose · U.S. UAP Records",
        "", f"Source: [U.S. National Archives and Records Administration]({SOURCE}).",
        "", "## Coverage", "",
        f"{len(records):,} distinct catalog records across {len(counts)} electronic series. "
        "These are counts of archival records. Multiple reports can describe one event, "
        "and a single document can discuss many events or administrative policy.",
        "", "| Series | Records | Indexed files |", "|---|---:|---:|",
    ]
    files = Counter(o["agency"] for o in objects)
    lines.extend(f"| {k} | {v} | {files[k]} |" for k, v in counts.most_common())
    lines.extend(["", f"The exports describe {declared} objects and supply {sum(r['listed_objects'] for r in records)} direct links. "
                  f"This build indexes {len(objects)} files, including {sum(not o['url'] for o in objects)} matched only in ZIPs. "
                  f"Catalog size conflicts in checked bundles: {sum(bool(o['size_conflict']) for o in objects)}. "
                  f"{sum(o['bytes'] is None for o in objects)} files have no size in JSON."])
    for r in partial:
        lines.append(f"- [{r['agency']} {r['naid']}]({r['catalog_url']}) lists "
                     f"{r['listed_objects']} of {r['declared_objects']} objects.")
    lines.extend(["", "## FAA report dates", "",
        f"Of {len(faa)} records, {dates['match']} have matching title and description dates, "
        f"{dates['conflict']} disagree and {dates['incomplete']} lack a comparable pair. "
        f"{areas} include a reported area. Missing areas remain blank.",
        "", "Counts use the date after “reported … on” in the catalog description, including "
        "conflicts. Filter date_check to match for a sensitivity check. Reporting practices "
        "and archive coverage can change over time. These counts cannot measure sighting rates.",
        "", "| Year | Records | Matching dates only |", "|---|---:|---:|"])
    matches = Counter(r["reported_date"][:4] for r in faa if r["date_check"] == "match")
    lines.extend(f"| {y} | {years[y]} | {matches[y]} |" for y in sorted(years))
    return "\n".join(lines) + "\n"


def build(root, out, audit=False):
    records, objects, sources = load(root / "catalog", audit=audit)
    out.mkdir(parents=True, exist_ok=True)
    db = out / "blue-rose.sqlite"
    temp = db.with_suffix(".tmp")
    temp.unlink(missing_ok=True)
    con = sqlite3.connect(temp)
    con.execute("PRAGMA foreign_keys=ON")
    paths = [db]
    try:
        for table, rows, key in [("records", records, "naid"), ("objects", objects, "file_id"),
                                 ("sources", sources, "series_id")]:
            cols = list(rows[0])
            types = {c: "INTEGER" if c in ("bytes", "rows", "listed_objects", "declared_objects", "bundle_bytes", "size_conflict")
                     else "TEXT" for c in cols}
            types[key] += " PRIMARY KEY"
            if table == "objects":
                types["naid"] += " REFERENCES records(naid)"
            fields = ", ".join(f"{c} {t}" for c, t in types.items())
            con.execute(f"CREATE TABLE {table} ({fields})")
            con.executemany(f"INSERT INTO {table} VALUES ({','.join(':'+c for c in cols)})", rows)
            path = out / f"{table}.csv"
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
                writer.writeheader()
                for row in rows:
                    if any(isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                           for v in row.values()):
                        raise ValueError(f"Review spreadsheet-sensitive value in {table} {row[key]}")
                    writer.writerow(row)
            paths.append(path)
            if table != "sources":
                path = out / f"{table}.jsonl"
                path.write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in rows),
                                encoding="utf-8", newline="\n")
                paths.append(path)
        con.execute("CREATE INDEX by_date ON records(agency,reported_date)")
        con.execute("CREATE INDEX by_record ON objects(naid)")
        con.commit()
    finally:
        con.close()
    temp.replace(db)
    report = out / "analysis.md"
    report.write_text(analysis(records, objects), encoding="utf-8", newline="\n")
    paths.append(report)
    (out/"SHA256SUMS").write_text("".join(f"{digest(p)}  {p.name}\n" for p in sorted(paths)),
                                 encoding="utf-8", newline="\n")
    print(report.read_text(encoding="utf-8"))
