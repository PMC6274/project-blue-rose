"""Normalize nine electronic records series from National Archives RG 615."""
import hashlib
import json
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

SOURCE = "https://www.archives.gov/research/catalog/catalog-bulk-downloads/uap-bulk-download"
BASE = "https://catalog.archives.gov/medialz/bulk-downloads/uaps"
SERIES = {
    "NRC": "488808322", "FAA": "493468575", "ODNI": "493468579",
    "OSD": "493468580", "NSA": "580103959", "FBI": "580705010",
    "STATE": "608806625", "DAF": "656595571", "CBP": "665701604",
}


def metadata_url(series):
    return f"{BASE}/JSON/catalog-export-{series}.json"


def bundle_url(series):
    return f"{BASE}/zips/electronic-records/{series}.zip"


def clean(value):
    return " ".join(unicodedata.normalize("NFC", value or "").split())


def faa_fields(title, note):
    """Date in title and reported-on date are distinct observations."""
    title_date = report_date = area = None
    match = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})$", title)
    if match:
        month, day, year = map(int, match.groups())
        title_date = date(year, month, day).isoformat()
    match = re.search(
        r"reported(?: in (?:the )?(.+?) area)? on ([A-Za-z]+ \d{1,2}, \d{4})", note
    )
    if match:
        area = match[1]
        if area == "theAtlantic Ocean":
            area = "Atlantic Ocean"
        report_date = datetime.strptime(match[2], "%B %d, %Y").date().isoformat()
    status = "incomplete"
    if title_date and report_date:
        status = "match" if title_date == report_date else "conflict"
    return title_date, report_date, area, status


def parse(agency, raw):
    series = SERIES[agency]
    naid = str(int(raw["naId"]))
    title = clean(raw["title"])
    if not title:
        raise ValueError(f"Missing title for {naid}")
    fields = (None, None, None, "not_applicable")
    if agency == "FAA":
        fields = faa_fields(title, clean(raw.get("scopeAndContentNote")))
    record = dict(naid=naid, agency=agency, series_id=series, title=title,
                  catalog_url=f"https://catalog.archives.gov/id/{naid}",
                  access_status=raw.get("accessRestriction", {}).get("status"),
                  use_status=raw.get("useRestriction", {}).get("status"),
                  title_date=fields[0], reported_date=fields[1],
                  reported_area=fields[2], date_check=fields[3])
    items = raw.get("digitalObjects") or raw.get("firstDigitalObject", [])
    record["listed_objects"] = len(items)
    record["declared_objects"] = int(raw.get("totalDigitalObjects", [len(items)])[0])
    if not items or record["declared_objects"] < len(items):
        raise ValueError(f"Incomplete object list for {naid}")
    objects = []
    for item in items:
        url = item["objectUrl"]
        prefixes = ("https://catalog.archives.gov/medialz/",
                    "https://s3.dualstack.us-east-1.amazonaws.com/NARAprodstorage/lz/")
        if not any(url.startswith(f"{p}electronic-records/rg-615/{series}/") for p in prefixes):
            raise ValueError(f"Unexpected source for {naid}")
        filename = unquote(urlsplit(url).path.rsplit("/", 1)[-1])
        suffix = Path(filename).suffix.lower()[1:]
        if not re.fullmatch("[a-z0-9]{1,10}", suffix) or "/" in filename or "\\" in filename:
            raise ValueError(f"Unsafe filename for {naid}")
        objects.append(dict(object_id=str(int(item["objectId"])), naid=naid,
                            agency=agency, filename=filename, format=suffix,
                            bytes=item.get("objectFileSize"), url=url))
    return record, objects


def reconcile(folder, agency, rows, objects, source):
    """Cross-check the two series with known catalog gaps against official ZIPs."""
    from zipfile import ZipFile
    series = SERIES[agency]
    path = folder.parent / "bundles" / f"{series}.zip"
    by_name = {obj["filename"]: obj for obj in objects.values() if obj["agency"] == agency}
    variants = {}
    for raw in rows:
        for v in raw.get("variantControlNumbers", []):
            variants.setdefault(v["number"], set()).add(str(raw["naId"]))
    with path.open("rb") as f:
        source["bundle_sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
    with ZipFile(path) as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            name = Path(entry.filename).name
            obj = by_name.pop(name, None)
            if obj is None:
                ids = variants.get(Path(name).stem, set())
                if agency != "FBI" or len(ids) != 1 or not re.fullmatch(r"065UAP\d+_redacted\.pdf", name):
                    raise ValueError(f"Unmatched bundle member {name}")
                key = f"zip-{series}-{name}"
                if key in objects:
                    raise ValueError("Duplicate ZIP entry")
                obj = dict(object_id=None, naid=next(iter(ids)), agency=agency, filename=name,
                           format="pdf", bytes=None, url=None, file_id=key)
                objects[key] = obj
            obj.update(bundle_member=entry.filename, bundle_bytes=entry.file_size,
                       size_conflict=int(obj["bytes"] != entry.file_size) if obj["bytes"] else None)
    if by_name:
        raise ValueError(f"Missing members in {agency} archive")


def load(folder, agencies=None, audit=False):
    records, objects, sources = {}, {}, []
    for agency in sorted(agencies or SERIES):
        series = SERIES[agency]
        data = (folder / f"{series}.json").read_bytes()
        rows = json.loads(data)
        if not rows:
            raise ValueError(f"Empty export for {agency}")
        sources.append(dict(agency=agency, series_id=series, url=metadata_url(series),
                            sha256=hashlib.sha256(data).hexdigest(), rows=len(rows),
                            bundle_url=bundle_url(series), bundle_sha256=None))
        for row in rows:
            record, assets = parse(agency, row)
            for asset in assets:
                asset.update(file_id=asset["object_id"], bundle_member=None,
                             bundle_bytes=None, size_conflict=None)
            for store, field, items in [(records, "naid", [record]), (objects, "object_id", assets)]:
                for item in items:
                    if store.setdefault(item[field], item) != item:
                        raise ValueError(f"Conflicting {field} {item[field]}")
        if audit and agency in ("FAA", "FBI"):
            reconcile(folder, agency, rows, objects, sources[-1])
    if audit:
        from collections import Counter
        counts = Counter(o["naid"] for o in objects.values())
        if any(counts[k] != r["declared_objects"] for k, r in records.items()):
            raise ValueError("Object counts disagree after ZIP reconciliation")
    return ([records[k] for k in sorted(records)], [objects[k] for k in sorted(objects)], sources)
