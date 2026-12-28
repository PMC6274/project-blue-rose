"""Fetch the public PURSUE and NARA media. Never use a companion PDF as video."""

import csv
import json
from pathlib import Path

from bluerose.pursue import PDF_BASE, assets
from bluerose.raw import MANIFEST

ROOT = Path("data/media")
FILES = ROOT / "original"
RECORDS = Path("datasets/v0.3.0/records.json")


def discovery():
    images = {
        d["sha256"]: d for d in assets(Path("data/pursue")) if d["kind"] == "image"
    }
    for row in json.loads(RECORDS.read_bytes()):
        if row["kind"] == "PDF" or not row["primary"]:
            continue
        uid = row["canonical"]
        if row["kind"] == "Image":
            d = images[row["sha256"]]
            ext = Path(d["source_url"]).suffix
            yield (
                uid,
                PDF_BASE.rsplit("/", 1)[0] + "/image/" + d["id"] + ext,
                ext,
                d["size_bytes"],
                d["sha256"],
            )
        else:
            yield uid, row["url"], ".mp4", None, None
    with open("dist/objects.csv") as stream:
        for r in csv.DictReader(stream):
            if r["format"] == "pdf":
                continue
            uid = "NARA-" + r["object_id"]
            if r["agency"] in ("DAF", "FBI", "CBP"):
                series = {"CBP": "665701604", "DAF": "656595571", "FBI": "580705010"}[
                    r["agency"]
                ]
                yield uid, series + "/" + r["filename"], "." + r["format"], None, None
            else:
                yield uid, r["url"], ".mp4", int(r["bytes"]), None


def inventory():
    for d in json.loads(MANIFEST.read_bytes()):
        path = Path(d["path"])
        if path.suffix != ".pdf":
            yield path.stem, d["url"], path.suffix, d["bytes"], d["sha256"]
