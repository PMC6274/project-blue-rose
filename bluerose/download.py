"""Bounded, resumable downloads with local receipts and atomic publication."""
import json
import re
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from .release import digest

_local = threading.local()


def session():
    if not hasattr(_local, "client"):
        _local.client = requests.Session()
        _local.client.headers.update({"Accept-Encoding": "identity",
                                      "User-Agent": "ProjectBlueRose/0.1 (NARA research)"})
    return _local.client


def validate(path, suffix, expected=None):
    size = path.stat().st_size
    if not size or (expected is not None and size != expected):
        raise ValueError(f"size mismatch ({size} vs {expected})")
    with path.open("rb") as f:
        start = f.read(1024)
    if start.lstrip().startswith(b"<"):
        raise ValueError("received HTML/XML instead of file")
    if suffix == ".json":
        data = json.loads(path.read_bytes())
        if not isinstance(data, list) or not data or not all("naId" in r for r in data):
            raise ValueError("invalid catalog export")
    if suffix == ".pdf" and b"%PDF-" not in start:
        raise ValueError("invalid PDF")
    if suffix == ".zip" and not zipfile.is_zipfile(path):
        raise ValueError("invalid ZIP")


def cached(path, url, expected):
    receipt = path.with_name(path.name + ".receipt")
    if not path.exists() or not receipt.exists():
        return None
    info = json.loads(receipt.read_text())
    if (info["url"] == url and info["bytes"] == path.stat().st_size
            and expected in (None, info["bytes"]) and info["sha256"] == digest(path)):
        return info
    return None


def transfer(url, path, expected=None, refresh=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    tag = path.with_name(path.name + ".resume")
    receipt = path.with_name(path.name + ".receipt")
    old = cached(path, url, expected)
    if old and not refresh:
        return "cached"
    for attempt in range(4):
        headers = {}
        offset = 0
        if part.exists() and tag.exists():
            state = json.loads(tag.read_text())
            if state["url"] == url and state["etag"]:
                offset = part.stat().st_size
                if offset:
                    headers.update({"Range": f"bytes={offset}-", "If-Range": state["etag"]})
        if not offset and old and old["etag"]:
            headers["If-None-Match"] = old["etag"]
        try:
            with session().get(url, headers=headers, timeout=(10, 60), stream=True,
                               allow_redirects=False) as response:
                code = response.status_code
                if code == 304 and "If-None-Match" in headers:
                    return "unchanged"
                if code == 416 and offset:
                    tag.unlink(missing_ok=True)
                    continue
                if code in (429, 500, 502, 503, 504) and attempt < 3:
                    delay = response.headers.get("Retry-After", "")
                    if delay.isdigit() and int(delay) > 60:
                        response.raise_for_status()
                    time.sleep(int(delay) if delay.isdigit() else 2 ** attempt)
                    continue
                response.raise_for_status()
                etag = response.headers.get("ETag", "")
                length = response.headers.get("Content-Length")
                total = int(length) if length is not None else None
                if code == 206:
                    match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",
                                         response.headers.get("Content-Range", ""))
                    if (not offset or not match or int(match[1]) != offset
                            or int(match[2])+1 != int(match[3]) or etag != headers["If-Range"]):
                        tag.unlink(missing_ok=True)
                        raise ValueError("unexpected partial response")
                    total = int(match[3])
                elif code == 200:
                    offset = 0
                else:
                    raise ValueError(f"unexpected HTTP {code}")
                if expected is not None and total not in (None, expected):
                    raise ValueError(f"server length {total} differs from catalog {expected}")
                if response.headers.get("Content-Encoding", "identity") != "identity":
                    raise ValueError("unexpected content encoding")
                with part.open("ab" if offset else "wb") as f:
                    tag.write_text(json.dumps(dict(url=url, etag=etag if etag.startswith('"') else "")))
                    for chunk in response.iter_content(256 * 1024):
                        f.write(chunk)
                if total is not None and part.stat().st_size != total:
                    raise requests.ConnectionError("incomplete transfer")
                validate(part, path.suffix, expected)
                info = dict(url=url, bytes=part.stat().st_size, sha256=digest(part), etag=etag)
                part.replace(path)
                temp = receipt.with_suffix(".receipt.tmp")
                temp.write_text(json.dumps(info))
                temp.replace(receipt)
                tag.unlink(missing_ok=True)
                return "downloaded"
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    raise ValueError("range retries exhausted")


def run(jobs, workers=3, refresh=False):
    errors = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(transfer, url, path, size, refresh): path
                   for url, path, size in jobs}
        for job in as_completed(futures):
            try:
                print(job.result(), futures[job], flush=True)
            except (OSError, ValueError, requests.RequestException) as exc:
                print("failed", futures[job], exc, flush=True)
                errors += 1
    return int(errors > 0)
