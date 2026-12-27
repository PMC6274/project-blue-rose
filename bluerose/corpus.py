"""Materialize PDFs, then process small page batches in isolated processes."""

import json
import os
import shutil
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from zipfile import ZipFile

from .catalog import SERIES, bundle_url, load, metadata_url
from .download import run, transfer, validate
from .release import digest

BUNDLES = {"FAA", "FBI", "DAF", "NSA"}
REV = "eng-fast-1"


def pdf_name(fid):
    return fid if fid.lower().endswith(".pdf") else fid + ".pdf"


def materialize(data, objects):
    """Match only exact PDF names. Never use a ZIP path as an output path."""
    for agency in sorted({o["agency"] for o in objects}):
        rows = [o for o in objects if o["agency"] == agency]
        folder = data / "files" / agency
        folder.mkdir(parents=True, exist_ok=True)
        if agency not in BUNDLES:
            for o in rows:
                validate(folder / pdf_name(o["file_id"]), ".pdf", int(o["bytes"]))
            continue
        with ZipFile(data / "bundles" / (SERIES[agency] + ".zip")) as archive:
            members = {}
            for member in archive.infolist():
                name = Path(member.filename).name
                if name in members:
                    raise ValueError(f"Ambiguous archive entry {name}")
                members[name] = member
            for o in rows:
                dest = folder / pdf_name(o["file_id"])
                entry = members[o["filename"]]
                if entry.file_size > 512 * 1024**2:
                    raise ValueError(f"Unexpectedly large PDF {entry.filename}")
                tmp = dest.with_suffix(".tmp")
                with archive.open(entry) as src, tmp.open("wb") as out:
                    shutil.copyfileobj(src, out, 1024 * 1024)
                validate(tmp, ".pdf", entry.file_size)
                if dest.exists() and digest(dest) != digest(tmp):
                    raise ValueError(f"Existing PDF differs from archive: {dest}")
                tmp.replace(dest)
        print("checked", agency, len(rows), flush=True)


def init_worker(tessdata):
    os.environ["OMP_THREAD_LIMIT"] = "1"
    import tesserocr

    global engine
    engine = tesserocr.PyTessBaseAPI(path=str(tessdata), lang="eng")


def normalized(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def strength(text):
    return sum(c.isalnum() for c in text)


def read_page(page, num):
    tp = page.get_textpage()
    try:
        native = normalized(tp.get_text_bounded())
    finally:
        tp.close()
    text, method, confidence = native, "native", None
    if strength(native) < 100 or native.count("\ufffd") > 5:
        scale = min(2.6, 1850 / max(page.get_size()))
        bitmap = page.render(scale=scale, grayscale=True)
        try:
            engine.SetImage(bitmap.to_pil())
            candidate = normalized(engine.GetUTF8Text())
            confidence = engine.MeanTextConf()
            engine.Clear()
        finally:
            bitmap.close()
        if strength(candidate) > strength(native) or (
            native.count("\ufffd") > 5 and candidate
        ):
            text, method = candidate, "ocr"
        elif not strength(native):
            text, method = "", "empty"
    return {
        "page": num,
        "method": method,
        "native_chars": len(native),
        "confidence": confidence,
        "review": strength(text) < 30 or (method == "ocr" and confidence < 60),
        "text": text,
    }


def batch(path, start, end, out):
    import pypdfium2 as pdf

    doc = pdf.PdfDocument(path)
    rows = []
    try:
        for i in range(start, end):
            page = doc[i]
            try:
                rows.append(read_page(page, i + 1))
            finally:
                page.close()
    finally:
        doc.close()
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out)
    return len(rows)


def index(data, objects):
    import pypdfium2 as pdf

    jobs, manifest = [], []
    for o in objects:
        path = data / "files" / o["agency"] / pdf_name(o["file_id"])
        sha = digest(path)
        doc = pdf.PdfDocument(path)
        pages = len(doc)
        doc.close()
        if not pages:
            raise ValueError(path)
        cache = data / "cache" / REV / sha
        cache.mkdir(parents=True, exist_ok=True)
        for start in range(0, pages, 8):
            jobs.append(
                (path, start, min(start + 8, pages), cache / f"{start:06}.json")
            )
        manifest.append(
            {
                "file_id": o["file_id"],
                "naid": o["naid"],
                "agency": o["agency"],
                "sha256": sha,
                "pages": pages,
                "actual_bytes": path.stat().st_size,
                "catalog_bytes": o["bytes"],
            }
        )
    (data / "manifest.json").write_text(json.dumps(manifest))
    return list({job[3]: job for job in jobs}.values())


def extract(data, workers, prepare=True):
    objects = [o for o in load(data / "catalog", audit=True)[1] if o["format"] == "pdf"]
    for o in objects:
        if (
            o["agency"] not in SERIES
            or Path(o["file_id"]).name != o["file_id"]
            or "\\" in o["file_id"]
        ):
            raise ValueError("Invalid object path")
    if digest(data / "tessdata" / "eng.traineddata") != MODEL_HASH:
        raise ValueError("Unexpected English OCR model")
    if prepare:
        materialize(data, objects)
    jobs = index(data, objects)
    missing = [j for j in jobs if not j[3].exists()]
    total = sum(j[2] - j[1] for j in missing)
    if not missing:
        print("All pages cached")
        return
    print(len(objects), "PDFs,", total, "uncached pages", flush=True)
    begin = time.monotonic()
    with ProcessPoolExecutor(
        workers, initializer=init_worker, initargs=(data / "tessdata",)
    ) as pool:
        tasks = {pool.submit(batch, *job): job for job in missing}
        done = 0
        for n, future in enumerate(as_completed(tasks)):
            done += future.result()
            if n % 40 == 0 or done == total:
                print(
                    done,
                    "/",
                    total,
                    round(time.monotonic() - begin),
                    "seconds",
                    flush=True,
                )


MODEL_HASH = "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2"
MODEL_URL = (
    "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata"
)


def fetch(data):
    """Avoid several hundred individual FAA transfers. Download no CBP media."""
    model = data / "tessdata" / "eng.traineddata"
    if not model.exists() or digest(model) != MODEL_HASH:
        transfer(MODEL_URL, model, refresh=True)
    if digest(model) != MODEL_HASH:
        raise ValueError("English OCR model checksum has changed")
    jobs = [
        (metadata_url(s), data / "catalog" / f"{s}.json", None) for s in SERIES.values()
    ]
    if run(jobs):
        raise RuntimeError("Metadata download incomplete")
    archives = [
        (bundle_url(SERIES[a]), data / "bundles" / f"{SERIES[a]}.zip", None)
        for a in sorted(BUNDLES)
    ]
    if run(archives):
        raise RuntimeError("Archive download incomplete")
    _, objects, _ = load(data / "catalog", audit=True)
    singles = [
        (o["url"], data / "files" / o["agency"] / pdf_name(o["file_id"]), o["bytes"])
        for o in objects
        if o["format"] == "pdf" and o["agency"] not in BUNDLES
    ]
    if run(singles):
        raise RuntimeError("Individual PDF download incomplete")


def body_words(text):
    import re

    body = " ".join(
        line
        for line in text.splitlines()
        if not re.search(r"13526|DECLASS|THIS PAG|^\d{7,}$", line, re.IGNORECASE)
    )
    return len(re.findall(r"[A-Za-z]{3,}", body))


def needs_retry(row):
    if row["method"] != "ocr":
        return False
    words = body_words(row["text"])
    return (4 <= words < 16) or (words >= 16 and row["confidence"] < 68)


def refine_batch(path, source, output):
    import pypdfium2 as pdf

    rows = json.loads(source.read_text(encoding="utf-8"))
    doc = pdf.PdfDocument(path)
    better = 0
    try:
        for row in rows:
            if not needs_retry(row):
                continue
            page = doc[row["page"] - 1]
            bitmap = page.render(
                scale=min(3.6, 2700 / max(page.get_size())), grayscale=True
            )
            try:
                # Exclude border punches and stamps on the second read only.
                image = bitmap.to_pil()
                w, h = image.size
                crop = image.crop(
                    (int(w * 0.05), int(h * 0.035), int(w * 0.95), int(h * 0.965))
                )
                engine.SetImage(crop)
                text = normalized(engine.GetUTF8Text())
                confidence = engine.MeanTextConf()
                engine.Clear()
                new, old = body_words(text), body_words(row["text"])
                if (
                    confidence >= row["confidence"] + 5 and new >= max(5, old * 0.95)
                ) or (confidence >= 65 and new >= max(12, old * 1.4)):
                    row.update(text=text, confidence=confidence, refined=True)
                    better += 1
            finally:
                bitmap.close()
                page.close()
    finally:
        doc.close()
    tmp = output.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    tmp.replace(output)
    return better


def refine(data, workers):
    manifests = json.loads((data / "manifest.json").read_text())
    tasks = []
    for doc in manifests:
        if doc["agency"] != "DAF":
            continue
        folder = data / "cache" / REV / doc["sha256"]
        target = folder / "retry"
        target.mkdir(exist_ok=True)
        for source in sorted(folder.glob("*.json")):
            if (target / source.name).exists():
                continue
            if any(
                needs_retry(r) for r in json.loads(source.read_text(encoding="utf-8"))
            ):
                tasks.append(
                    (
                        data / "files" / "DAF" / pdf_name(doc["file_id"]),
                        source,
                        target / source.name,
                    )
                )
    print("Second pass:", len(tasks), "batches", flush=True)
    with ProcessPoolExecutor(
        workers, initializer=init_worker, initargs=(data / "tessdata",)
    ) as pool:
        results = [pool.submit(refine_batch, *t) for t in tasks]
        print("Improved", sum(f.result() for f in results), "pages", flush=True)
