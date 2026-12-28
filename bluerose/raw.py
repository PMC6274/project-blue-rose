"""Verify or acquire the complete, pinned v0.4 raw collection."""

import json
import shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from . import download
from .release import digest

MANIFEST = Path(__file__).parent / "assets/raw.json"


def verify(path, item):
    if path.stat().st_size != item["bytes"] or digest(path) != item["sha256"]:
        raise ValueError(f"Checksum mismatch at {path}. Move it aside before retrying.")


def acquire(root, items, offline):
    missing = []
    for item in items:
        path = root / item["path"]
        if path.exists():
            verify(path, item)
        else:
            missing.append(item)
    if not missing:
        return 0
    if offline:
        raise ValueError(f"Missing {len(missing)} files including {missing[0]['path']}")
    url = items[0]["url"]
    if items[0]["member"]:
        archive = root / "bundles" / Path(url).name
        if not archive.exists():
            download.transfer(url, archive)
        with ZipFile(archive) as z:
            for item in missing:
                path = root / item["path"]
                path.parent.mkdir(exist_ok=True, parents=True)
                entry = z.getinfo(item["member"])
                if entry.file_size != item["bytes"]:
                    raise ValueError(item["member"])
                tmp = path.with_suffix(path.suffix + ".extracting")
                with z.open(entry) as src, tmp.open("wb") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
                verify(tmp, item)
                tmp.replace(path)
    else:
        for item in missing:
            path = root / item["path"]
            stage = root / "pending" / item["path"]
            download.transfer(url, stage, item["bytes"])
            verify(stage, item)
            path.parent.mkdir(exist_ok=True, parents=True)
            stage.replace(path)
    return len(missing)


def run(root, workers=3, dry_run=False, offline=False):
    rows = json.loads(MANIFEST.read_bytes())
    print(
        f"{len(rows):,} originals · {sum(i['bytes'] for i in rows):,} bytes · {root.resolve()}",
        flush=True,
    )
    if dry_run:
        return 0
    if root.resolve().is_relative_to("/media") and not any(
        p.is_mount()
        for p in (root.resolve(), *root.resolve().parents)
        if len(p.parts) > 2
    ):
        raise ValueError("External volume is not mounted")
    groups = defaultdict(list)
    for item in rows:
        groups[item["url"]].append(item)
    failures = done = added = 0
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(acquire, root, g, offline): g for g in groups.values()}
        for future in as_completed(futures):
            group = futures[future]
            try:
                added += future.result()
            except (OSError, ValueError, KeyError, BadZipFile) as exc:
                print("FAILED", group[0]["path"], str(exc)[:240], flush=True)
                failures += 1
                continue
            done += len(group)
            if done % 25 == 0 or len(group) > 1:
                print(f"{done}/{len(rows)} verified", flush=True)
    print(f"{done} verified, {added} added, {failures} failed groups")
    return int(bool(failures))
