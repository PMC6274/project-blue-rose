"""Reproducible PURSUE import. Refuse changed snapshots until the joins are reviewed."""

import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urlsplit

from .download import transfer, validate
from .raw import MANIFEST
from .release import digest

CATALOG_URL = "https://www.war.gov/Portals/1/Interactive/2026/UFO/uap-data.csv"
CATALOG_SHA256 = "d003b03368b9c44d25fbe7c7c3014611b8156d06314656a77dd72e41dced3a52"


def inputs(root, offline=False):
    target = root / "index.csv"
    if not target.exists() and not offline:
        stage = root / "pending" / "index.csv"
        transfer(CATALOG_URL, stage)
        if digest(stage) != CATALOG_SHA256:
            raise ValueError("Official CSV changed. Use update for newer releases.")
        stage.replace(target)
    if digest(target) != CATALOG_SHA256:
        raise ValueError("PURSUE catalog differs from the releases 01–09 snapshot")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def key(url):
    return unquote(urlsplit(url.strip()).path).casefold()


def assets(root):
    """Join official CSV entries to the same checksums used by download-all."""
    files = {
        key(d["url"]): d
        for d in json.loads(MANIFEST.read_bytes())
        if d["url"].startswith("https://www.war.gov/medialink/")
    }
    records = []
    for row in read_csv(root / "index.csv"):
        kind = {"PDF": "pdf", "IMG": "image"}.get(row["Type"].strip())
        if not kind:
            continue
        link = row["PDF | Image Link"].strip()
        d = files.pop(key(link), None)
        if not d or link != d["url"] or not re.fullmatch("[a-f0-9]{64}", d["sha256"]):
            raise ValueError(f"Unverified PURSUE link: {link}")
        records.append(
            {
                "kind": kind,
                "source_url": link,
                "sha256": d["sha256"],
                "size_bytes": d["bytes"],
            }
        )
    if files:
        raise ValueError("Incomplete official PURSUE catalog")
    return records


def verify_pdf(path, asset):
    validate(path, ".pdf", asset["size_bytes"])
    if digest(path) != asset["sha256"]:
        raise ValueError("SHA-256 mismatch")


def fetch_pdf(root, d):
    path = root / "pdf" / (d["sha256"] + ".pdf")
    if path.exists():
        verify_pdf(path, d)
        return "cached"
    stage = root / "pending" / (d["sha256"] + ".pdf")
    transfer(d["source_url"], stage, d["size_bytes"])
    verify_pdf(stage, d)
    path.parent.mkdir(parents=True, exist_ok=True)
    stage.replace(path)
    return "verified"


def fetch(root, workers=3):
    inputs(root)
    docs = [d for d in assets(root) if d["kind"] == "pdf"]

    def one(d):
        try:
            return fetch_pdf(root, d)
        except (ValueError, OSError) as e:
            print("FAILED", d["source_url"], str(e)[:130], flush=True)
            return "failed"

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = []
        for result in pool.map(one, docs):
            results.append(result)
            if len(results) % 20 == 0 or len(results) == len(docs):
                print(
                    len(results),
                    "of",
                    len(docs),
                    "failed",
                    results.count("failed"),
                    flush=True,
                )
    return int("failed" in results)


def extract(data, workers=4, partial=False):
    """Read only hash-verified files. Cache eight-page batches as for NARA."""
    from concurrent.futures import ProcessPoolExecutor, as_completed

    import pypdfium2 as pdf

    from .corpus import MODEL_HASH, REV, batch, init_worker

    root = data / "pursue"
    model = data / "tessdata" / "eng.traineddata"
    if digest(model) != MODEL_HASH:
        raise ValueError("Check OCR model")
    jobs = []
    counts = {}
    for asset in assets(root):
        if asset["kind"] != "pdf":
            continue
        sha = asset["sha256"]
        path = root / "pdf" / (sha + ".pdf")
        if partial and not path.exists():
            continue
        verify_pdf(path, asset)
        doc = pdf.PdfDocument(path)
        counts[sha] = len(doc)
        doc.close()
        folder = data / "cache" / REV / sha
        folder.mkdir(parents=True, exist_ok=True)
        for start in range(0, counts[sha], 8):
            target = folder / f"{start:06}.json"
            if not target.exists():
                jobs.append((path, start, min(start + 8, counts[sha]), target))
    print(
        len(counts),
        "files",
        sum(counts.values()),
        "pages",
        len(jobs),
        "new batches",
        flush=True,
    )
    with ProcessPoolExecutor(
        workers, initializer=init_worker, initargs=(model.parent,)
    ) as pool:
        futures = [pool.submit(batch, *job) for job in jobs]
        for i, task in enumerate(as_completed(futures), 1):
            task.result()
            if i % 100 == 0:
                print(i, "of", len(jobs), flush=True)
    return counts
