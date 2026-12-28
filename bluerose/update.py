"""Incremental checks against live catalogs. Keep the frozen snapshot intact."""

import csv
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import catalog, download, pursue, raw
from .release import digest

WAR = "https://www.war.gov/Portals/1/Interactive/2026/UFO/uap-data.csv"
BASE = raw.MANIFEST.with_name("baseline.json")
ERRORS = (OSError, ValueError, KeyError, TypeError, csv.Error)


def read(url):
    with download.session().get(
        url, timeout=(10, 60), allow_redirects=False
    ) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError("Unexpected redirect from " + url)
        return response.content


def fingerprint(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def nara_items(series, rows):
    if not rows:
        raise ValueError("Empty NARA series " + series)
    for rec in rows:
        objects = rec.get("digitalObjects") or rec.get("firstDigitalObject", [])
        if not objects:
            raise ValueError("No objects listed for " + str(rec["naId"]))
        for item in objects:
            url = item["objectUrl"]
            if not url.startswith(
                tuple(
                    p + "electronic-records/rg-615/" + series + "/"
                    for p in (
                        "https://catalog.archives.gov/medialz/",
                        "https://s3.dualstack.us-east-1.amazonaws.com/NARAprodstorage/lz/",
                    )
                )
            ):
                raise ValueError("Unexpected NARA object URL")
            uid = "NARA-" + str(int(item["objectId"]))
            yield {
                "uid": uid,
                "url": url,
                "title": rec["title"],
                "version": fingerprint(
                    uid, unquote(urlsplit(url).path), item.get("objectFileSize")
                ),
                "ext": Path(unquote(urlsplit(url).path)).suffix.lower(),
            }


def nara():
    series = set(
        re.findall(rb"/zips/electronic-records/(\d+)\.zip", read(catalog.SOURCE))
    )
    ids = {i.decode() for i in series}
    if not ids:
        raise ValueError("NARA series list unavailable")
    print("NARA electronic series:", len(ids), flush=True)
    for sid in sorted(ids | set(catalog.SERIES.values())):
        yield from nara_items(sid, json.loads(read(catalog.metadata_url(sid))))


def war_items(rows):
    for row in rows:
        kind = row["Type"].strip().upper()
        title = row["Title"]
        if kind in ("VID", "AUD"):
            vid = row["DVIDS Video ID"].strip()
            if not re.fullmatch(r"[0-9]+", vid):
                raise ValueError(title)
            uid = "DVIDS-" + vid
            yield {
                "uid": uid,
                "url": "https://www.dvidshub.net/video/" + vid,
                "title": title,
                "version": uid,
                "ext": ".mp4",
            }
            continue
        url = row["PDF | Image Link"].strip()
        if kind not in ("IMG", "PDF") or not url.startswith(
            "https://www.war.gov/medialink/"
        ):
            raise ValueError("Unexpected PURSUE entry " + title)
        uid = "WAR-" + fingerprint(pursue.key(url))
        ext = Path(unquote(urlsplit(url).path)).suffix.lower()
        yield {
            "uid": uid,
            "url": url,
            "title": title,
            "ext": ext,
            "version": fingerprint(uid, row.get("Release Date"), row.get("Redaction")),
        }


def war():
    reader = csv.DictReader(io.StringIO(read(WAR).decode("utf-8-sig")))
    if not {"Title", "Type", "DVIDS Video ID", "PDF | Image Link"}.issubset(
        reader.fieldnames or []
    ):
        raise ValueError("Unexpected official CSV format")
    print("PURSUE catalog:", WAR, flush=True)
    yield from war_items(reader)


def resolve(item):
    url = item["url"]
    if item["uid"].startswith("DVIDS-"):
        match = re.search(
            rb"""<source\s+src=["'](https://[^"']+\.mp4)["']""", read(url)
        )
        if not match:
            raise ValueError("No MP4 source on " + url)
        url = match[1].decode()
        if not (urlsplit(url).hostname or "").endswith(
            (".cloudfront.net", ".dvidshub.net")
        ):
            raise ValueError(url)
    return url


def fetch(root, item):
    ext = item["ext"]
    if ext not in {".pdf", ".jpg", ".jpeg", ".png", ".mp4", ".mp3", ".wav"}:
        raise ValueError("Unsupported file type " + ext)
    stage = root / "updates/pending" / (fingerprint(item["uid"], item["version"]) + ext)
    download.transfer(resolve(item), stage)
    sha = digest(stage)
    with stage.open("rb") as f:
        head = f.read(32)
    if ext == ".wav" and head[8:12] != b"WAVE":
        raise ValueError("Invalid WAV")
    if ext == ".mp3" and not (
        head.startswith(b"ID3")
        or (len(head) > 1 and head[0] == 255 and head[1] & 224 == 224)
    ):
        raise ValueError("Invalid MP3")
    if ext == ".mp4" and b"ftyp" not in head:
        raise ValueError("Invalid MP4")
    if ext in (".jpg", ".jpeg", ".png") and not head.startswith(
        (b"\xff\xd8", b"\x89PNG")
    ):
        raise ValueError("Invalid image")
    return stage, sha


def sync(root, items, dry=False):
    baseline = json.loads(BASE.read_bytes())
    known = {r["sha256"]: r for r in json.loads(raw.MANIFEST.read_bytes())}
    folder = root / "updates"
    state = folder / "history.json"
    history = json.loads(state.read_bytes()) if state.exists() else []
    current = dict(baseline)
    for entry in history:
        current[entry["uid"]] = [entry["version"], entry["sha256"]]
        known[entry["sha256"]] = entry
    seen = set()
    added = linked = failed = candidates = 0
    for item in items:
        uid = item["uid"]
        if uid in seen:
            continue
        seen.add(uid)
        old = current.get(uid)
        if old and old[0] == item["version"]:
            obj = known.get(old[1])
            if not obj:
                raise ValueError("Missing content mapping " + uid)
            file = root / obj["path"]
            if dry or (file.is_file() and file.stat().st_size == obj["bytes"]):
                continue
            if uid in baseline and old == baseline[uid]:
                print("Base file missing or size changed. Run download-all:", file)
                failed += 1
                continue
            if file.exists():
                print("File size changed, preserving", file)
                failed += 1
                continue
        candidates += 1
        print("CHANGED" if old else "NEW", uid, item["title"][:115], flush=True)
        if dry:
            continue
        try:
            stage, sha = fetch(root, item)
            if sha in known and (root / known[sha]["path"]).exists():
                dest = root / known[sha]["path"]
                raw.verify(dest, known[sha])
                stage.unlink()
                linked += 1
            else:
                dest = folder / "files" / (sha + item["ext"])
                dest.parent.mkdir(parents=True, exist_ok=True)
                if dest.exists():
                    if digest(dest) != sha:
                        raise ValueError("Corrupt existing object")
                    stage.unlink()
                else:
                    stage.replace(dest)
                added += 1
            record = dict(
                item,
                sha256=sha,
                path=dest.relative_to(root).as_posix(),
                bytes=dest.stat().st_size,
            )
            folder.mkdir(exist_ok=True, parents=True)
            tmp = state.with_suffix(".tmp")
            tmp.write_text(
                json.dumps([*history, record], ensure_ascii=False, indent=1) + "\n"
            )
            tmp.replace(state)
            history.append(record)
            known[sha] = record
        except ERRORS as exc:
            failed += 1
            print("FAILED", uid, str(exc)[:200])
    print(
        f"{len(seen)} identities, {candidates} candidates, {added} stored, {linked} duplicates linked, {failed} failed"
    )
    return int(bool(failed))


def run(root, source, dry):
    if (
        not dry
        and not (root / "files").is_dir()
        and not (root / "media/original").is_dir()
    ):
        print("No base collection here. Mount your drive or run download-all first.")
        return 1
    items = []
    errors = 0
    for name, scan in [("nara", nara), ("war", war)]:
        if source not in ("all", name):
            continue
        try:
            group = list(scan())
            if not group:
                raise ValueError("Empty catalog")
            items.extend(group)
        except ERRORS as exc:
            print("CHECK FAILED", name, str(exc)[:200])
            errors += 1
    if dry:
        return max(sync(root, items, True), int(bool(errors)))
    import sqlite3

    folder = root / "updates"
    folder.mkdir(exist_ok=True)
    db = sqlite3.connect(folder / "lock.sqlite", timeout=0)
    try:
        db.execute("BEGIN IMMEDIATE")
        return max(sync(root, items), int(bool(errors)))
    except sqlite3.OperationalError as exc:
        print("Cannot lock updates:", exc)
        return 1
    finally:
        db.close()
