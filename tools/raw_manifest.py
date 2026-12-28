"""Freeze original bytes, retrieval URLs and exact ZIP members for download-all."""

import csv
import json
from pathlib import Path
from zipfile import ZipFile

from bluerose import catalog
from bluerose.corpus import BUNDLES, pdf_name
from bluerose.pursue import assets, key, read_csv
from bluerose.release import digest
from tools.media_fetch import FILES, ROOT, discovery

DATA = Path("data")


def build():
    rows = []

    def add(path, url, member="", sha=None):
        rows.append(
            {
                "path": path.relative_to(DATA).as_posix(),
                "url": url,
                "member": member,
                "bytes": path.stat().st_size,
                "sha256": sha or digest(path),
            }
        )

    with open("dist/objects.csv") as stream:
        for r in csv.DictReader(stream):
            if r["format"] != "pdf":
                continue
            path = DATA / "files" / r["agency"] / pdf_name(r["file_id"])
            if r["agency"] in BUNDLES:
                series = catalog.SERIES[r["agency"]]
                member = series + "/" + r["filename"]
                add(path, catalog.bundle_url(series), member)
            else:
                add(path, r["url"])
    official = {
        key(r["PDF | Image Link"]): r["PDF | Image Link"].strip()
        for r in read_csv(DATA / "pursue/index.csv")
        if r["Type"].strip() in ("IMG", "PDF")
    }
    links = {
        d["sha256"]: official[key(d["source_url"])]
        for d in assets(DATA / "pursue")
        if d["kind"] in ("pdf", "image")
    }
    if not all(
        url.startswith("https://www.war.gov/medialink/") for url in links.values()
    ):
        raise ValueError("Non-official link")
    for d in assets(DATA / "pursue"):
        if d["kind"] == "pdf":
            add(
                DATA / "pursue/pdf" / (d["sha256"] + ".pdf"),
                links[d["sha256"]],
                sha=d["sha256"],
            )
    for uid, url, ext, *_ in discovery():
        item = json.loads((ROOT / (uid + ".json")).read_bytes())
        if uid.startswith("NARA-"):
            add(
                FILES / (uid + ext),
                catalog.bundle_url(url.split("/")[0]),
                url,
                item["sha256"],
            )
        else:
            add(
                FILES / (uid + ext),
                links.get(item["sha256"], item["url"]),
                sha=item["sha256"],
            )
    bundles = {}
    for row in rows:
        if row["member"]:
            bundles.setdefault(row["url"], []).append(row)
    for url, items in bundles.items():
        with ZipFile(DATA / "bundles" / Path(url).name) as z:
            for item in items:
                (item["member"],) = [
                    name
                    for name in z.namelist()
                    if Path(name).name == Path(item["member"]).name
                ]
                if z.getinfo(item["member"]).file_size != item["bytes"]:
                    raise ValueError(item)
    if len({r["path"] for r in rows}) != 1322:
        raise ValueError(len(rows))
    Path("bluerose/assets/raw.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    build()
