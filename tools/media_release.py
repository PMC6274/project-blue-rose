"""Assemble public derivative metadata and time-coded searchable segments."""

import csv
import json
import re
import shutil
from collections import Counter
from itertools import groupby
from pathlib import Path

from bluerose.raw import MANIFEST
from bluerose.release import digest
from tools.media_fetch import RECORDS
from tools.media_preview import WEB, kind
from tools.media_process import CACHE, probe

OUT = Path("dist/v4")


def metadata():
    for d in json.loads(RECORDS.read_bytes()):
        if d["primary"] and d["kind"] != "PDF":
            yield (
                d["canonical"],
                {k: d[k] for k in ["agency", "source", "url", "title"]},
            )
    with open("dist/objects.csv") as s:
        for d in csv.DictReader(s):
            if d["format"] != "pdf":
                yield (
                    "NARA-" + d["object_id"],
                    {
                        "agency": d["agency"],
                        "source": "NARA",
                        "url": "https://catalog.archives.gov/id/" + d["naid"],
                        "title": d["filename"].replace("_", " "),
                    },
                )


def clean_segments(uid, segments, duration):
    kept = []
    flagged = []
    # Alternative decodes of the short Mercury clip disagree almost entirely.
    if uid == "DVIDS-1007878":
        return [], [[0, duration]]
    for text, group in groupby(segments, key=lambda s: s[2]):
        run = list(group)
        if len(run) >= 4 or re.search(r"(.{8,50})\1{3}", text):
            flagged.append([run[0][0], run[-1][1]])
        else:
            kept.extend(run)
    return kept, flagged


def records(check=True):
    meta = dict(metadata())
    for item in json.loads(MANIFEST.read_bytes()):
        original = Path(item["path"])
        if original.suffix == ".pdf":
            continue
        uid = original.stem
        category = kind(uid, original.suffix)
        path = WEB / (
            uid + {"Video": ".mp4", "Image": ".jpg", "Audio": ".m4a"}[category]
        )
        if not path.exists() and not check:
            continue
        data = {
            "status": "Image",
            "duration": 0,
            "segments": [],
            "sha256": item["sha256"],
        }
        if category != "Image":
            result = CACHE / (uid + ".json")
            if not result.exists() and not check:
                continue
            data = json.loads(result.read_bytes())
            data.pop("radio", None)
            if data["sha256"] != item["sha256"]:
                raise ValueError(uid)
            if check and abs(probe(path)[0] - data["duration"]) > 1:
                raise ValueError(f"Incomplete {path}")
            for s in data["segments"]:
                s[0] = min(s[0], data["duration"])
                s[1] = min(s[1], data["duration"])
            data["segments"] = [s for s in data["segments"] if 0 <= s[0] < s[1]]
            data["segments"], data["review"] = clean_segments(
                uid, data["segments"], data["duration"]
            )
            if data["review"] and not data["segments"]:
                data["status"] = "Unreliable transcript withheld"
        yield dict(
            id=uid,
            **meta[uid],
            kind=category,
            preview="media/" + path.name,
            bytes=item["bytes"],
            preview_sha256=digest(path),
            **data,
        )


def write_inventory(dest):
    by_path = {}
    for d in json.loads(RECORDS.read_bytes()):
        if d["kind"] != "PDF":
            continue
        name = (
            "files/" + d["agency"] + "/" + d["file_id"].removesuffix(".pdf")
            if d["source"] == "NARA"
            else "pursue/pdf/" + d["sha256"]
        )
        by_path[name + ".pdf"] = d
    media = dict(metadata())
    with dest.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["path", "source", "agency", "title", "record_url", "bytes", "sha256"]
        )
        for item in json.loads(MANIFEST.read_bytes()):
            path = item["path"]
            d = by_path[path] if path.endswith(".pdf") else media[Path(path).stem]
            writer.writerow(
                [
                    path,
                    d["source"],
                    d["agency"],
                    d["title"],
                    d["url"],
                    item["bytes"],
                    item["sha256"],
                ]
            )


def build():
    rows = list(records())
    if len(rows) != 201:
        raise ValueError(len(rows))
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "media.json").write_text(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    )
    shutil.copy(OUT / "media.json", "docs/media.json")
    shutil.copy(MANIFEST, OUT)
    write_inventory(OUT / "inventory.csv")
    with (OUT / "transcripts.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "start_seconds", "end_seconds", "text"])
        for d in rows:
            writer.writerows([d["id"], *seg] for seg in d["segments"])
    with (OUT / "SHA256SUMS").open("w") as f:
        for name in ["media.json", "transcripts.csv", "raw.json", "inventory.csv"]:
            print(digest(OUT / name), name, sep="  ", file=f)
    print(Counter(d["status"] for d in rows), sum(len(d["segments"]) for d in rows))


if __name__ == "__main__":
    build()
