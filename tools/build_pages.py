"""Build the public atlas from the two published research tables, without PDFs."""

import csv
from pathlib import Path

from bluerose.research import TERMS, dashboard

ROOT = Path(__file__).resolve().parents[1]


def read_table(path, labels, numeric, coordinates=()):
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        # Only the public release fields belong in Pages, even with a richer local CSV.
        allowed = set(labels) | set(numeric) | set(coordinates)
        if not allowed.issubset(reader.fieldnames or []):
            raise ValueError(f"Missing columns in {path.name}")
        rows = [{k: v for k, v in row.items() if k in allowed} for row in reader]
    for row in rows:
        for key in numeric:
            row[key] = (
                None if key == "catalog_bytes" and not row[key] else int(row[key])
            )
        for key in coordinates:
            row[key] = float(row[key]) if row[key] else None
    return rows


def build(source, destination):
    docs = read_table(
        source / "documents.csv",
        ["file_id", "naid", "agency", "sha256", "title", "terms"],
        [
            "pages",
            "actual_bytes",
            "catalog_bytes",
            "native",
            "ocr",
            "empty",
            "attempted",
            "review",
            "characters",
        ],
    )
    reports = read_table(
        source / "faa.csv",
        ["naid", "reported_date", "date_check", "reported_area", "state", "form"],
        [k.lower() for k in TERMS],
        ("inferred_lat", "inferred_lon"),
    )
    if (
        not docs
        or not reports
        or {r["naid"] for r in reports}
        != {d["naid"] for d in docs if d["agency"] == "FAA"}
    ):
        raise ValueError("Inconsistent document and FAA tables")
    destination.mkdir(parents=True, exist_ok=True)
    (destination / ".nojekyll").touch()
    dashboard(destination / "index.html", docs, reports)


if __name__ == "__main__":
    build(ROOT / "dist/research", ROOT / "docs")
