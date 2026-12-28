"""Bind v0.4.0 catalog identities to local content hashes."""

import json
from pathlib import Path

from bluerose import pursue, raw, update


def build():
    hashes = {
        Path(i["path"]).stem: i["sha256"] for i in json.loads(raw.MANIFEST.read_bytes())
    }
    rows = []
    for file in sorted(Path("data/catalog").glob("*.json")):
        rows.extend(update.nara_items(file.stem, json.loads(file.read_bytes())))
    rows.extend(
        update.war_items(
            pursue.read_csv(Path("data/pursue/index.csv")),
        )
    )
    by_link = {
        pursue.key(d["source_url"]): d["sha256"]
        for d in pursue.assets(Path("data/pursue"))
        if d.get("source_url")
    }
    baseline = {}
    for row in rows:
        uid = row["uid"]
        sha = (
            by_link.get(pursue.key(row["url"]))
            or hashes.get(uid)
            or hashes[uid.removeprefix("NARA-")]
        )
        if sha not in hashes.values():
            raise ValueError(uid)
        baseline[uid] = [row["version"], sha]
    if len(baseline) != 1320:
        raise ValueError(len(baseline))
    update.BASE.write_text(json.dumps(baseline, sort_keys=True, indent=1) + "\n")


if __name__ == "__main__":
    build()
