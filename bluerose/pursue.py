"""Reproducible PURSUE import. Refuse changed snapshots until the joins are reviewed."""

import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urlsplit

import requests

from .download import transfer, validate
from .release import digest

TRACKER = "https://pursueufotracker.com"
PDF_BASE = "https://pub-c14c36c6732148afa338874dcc751be7.r2.dev/pdf"
INPUTS = {
    "index.csv": (
        TRACKER + "/data/uap-data.csv",
        "d003b03368b9c44d25fbe7c7c3014611b8156d06314656a77dd72e41dced3a52",
    ),
    "verify.json": (
        TRACKER + "/generated/verification-manifest.json",
        "300cdc96fe83ebaabc9f59cc1c3a24f951bb51199e402febbdc8d16861baaa84",
    ),
    "files.json": (
        TRACKER + "/api/files.json",
        "29c35bf4720e3e9c92658fd773e5a84978604bd1d3990715d5c2fc97a9079fce",
    ),
}


def inputs(root, offline=False):
    root.mkdir(exist_ok=True, parents=True)
    for name, (url, sha) in INPUTS.items():
        target = root / name
        if not target.exists() and not offline:
            tmp = target.with_suffix(".tmp")
            with requests.get(url, stream=True, timeout=(10, 60)) as response:
                response.raise_for_status()
                with tmp.open("wb") as out:
                    for chunk in response.iter_content(262144):
                        out.write(chunk)
            if digest(tmp) != sha:
                raise ValueError(
                    f"{name} snapshot changed. Use the pinned v0.3.0 inputs."
                )
            tmp.replace(target)
        if digest(target) != sha:
            raise ValueError(f"{name} failed the snapshot check")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def key(url):
    return unquote(urlsplit(url.strip()).path).casefold()


def assets(root):
    kinds = {
        d["id"]: d["type"]
        for d in json.loads((root / "files.json").read_bytes())["files"]
    }
    ledger = json.loads((root / "verify.json").read_bytes())
    for d in ledger:
        if not re.fullmatch("[a-z0-9-]+", d["id"]) or not re.fullmatch(
            "[a-f0-9]{64}", d["sha256"]
        ):
            raise ValueError("Invalid manifest ID or digest")
        d["kind"] = kinds[d["id"]]
    return ledger


def verify_pdf(path, asset):
    validate(path, ".pdf", asset["size_bytes"])
    if digest(path) != asset["sha256"]:
        raise ValueError("SHA-256 mismatch")


def fetch_pdf(root, d):
    path = root / "pdf" / (d["sha256"] + ".pdf")
    if path.exists():
        verify_pdf(path, d)
        return "cached"
    stage = root / "pending" / (d["id"] + ".pdf")
    transfer(f"{PDF_BASE}/{d['id']}.pdf", stage, d["size_bytes"])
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
            print("FAILED", d["id"], str(e)[:130], flush=True)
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
