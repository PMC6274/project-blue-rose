# Project Blue Rose

[Download v0.1.0](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.1.0) · [Dataset guide](DATASET.md) · [中文说明](README.zh-CN.md) · [SQL examples](analysis.sql)

Explore U.S. government UAP records using cleaned tables, a local SQLite database and a selective Python downloader. No API keys or hosted services required.

**718 catalog records · 721 indexed files · 9 electronic series**

The first release covers the electronic records section of the [National Archives UAP bulk catalog](https://www.archives.gov/research/catalog/catalog-bulk-downloads/uap-bulk-download). These counts measure archive coverage. Several reports can refer to one event. Records also include guidance, correspondence and annual reports.

## Start with the data

| Download | Use |
|---|---|
| [records.csv](https://github.com/PMC6274/project-blue-rose/releases/download/v0.1.0/records.csv) | Browse agency, title, catalog link, FAA dates and reported area |
| [objects.csv](https://github.com/PMC6274/project-blue-rose/releases/download/v0.1.0/objects.csv) | Find individual files and ZIP members |
| [blue-rose.sqlite](https://github.com/PMC6274/project-blue-rose/releases/download/v0.1.0/blue-rose.sqlite) | Query records, objects and source fingerprints together |
| [analysis.md](https://github.com/PMC6274/project-blue-rose/releases/download/v0.1.0/analysis.md) | Read coverage, quality checks and yearly counts |

JSON Lines, source hashes and checksums are included on the release page. Open the database in a SQLite client or run this in Python from its download directory.

```python
import sqlite3
db = sqlite3.connect("file:blue-rose.sqlite?mode=ro", uri=True)
for row in db.execute("""
    SELECT reported_date, count(*) AS records
    FROM records WHERE agency='FAA' AND date_check='match'
    GROUP BY reported_date ORDER BY records DESC, reported_date LIMIT 10
"""):
    print(*row)
```

Among 575 FAA records, 16 have different dates in the title and catalog description. Use both date fields when reviewing individual reports. The [dataset guide](DATASET.md) explains the distinction.

## Rebuild from NARA

Install Python 3.11 or newer. Run these commands from a clone in a virtual environment.

```bash
python -m pip install -e .
bluerose sync
bluerose download --agency FAA --agency FBI --bundle
bluerose build --audit-bundles
python -m unittest -v
```

The audited build reads two official ZIP directories without extracting them. The downloads are about 120 MiB combined. Output goes to `dist/`. For a metadata-only build, skip the ZIP step and run `bluerose build`. That build omits the two ZIP-only FBI entries and all ZIP checks.

## Download selectively

```bash
bluerose download --agency ODNI --format pdf --dry-run
bluerose download --agency ODNI --format pdf
bluerose download --agency FAA --limit 2
bluerose download --naid 499915909
bluerose download --agency FBI --bundle
```

Sync metadata before individual downloads. Use official ZIPs for complete FAA and FBI series. An FBI individual URL returned HTTP 403 in testing, and one FAA file disagrees with its catalog size. The individual downloader rejects mismatched sizes. Other series may include multi-gigabyte media. ZIP sizes are unknown in dry runs. Check the NARA page before downloading.

Files live under `data/` by default. Use `bluerose --data PATH ...` to change it. Rerun a command to reuse SHA-256 checked local copies or resume partial transfers when the server supplies a strong ETag and byte ranges. Otherwise incomplete files restart. Use `--refresh` to revalidate downloads. Sync revalidates automatically. Up to three transfers run concurrently by default, configurable with `--workers 1` through `6`. Run one command at a time per data directory.

The downloader records local hashes for change detection. They are not government signatures. Source exports can change. Compare source hashes against the published snapshot before interpreting differences. On Linux verify all downloaded release assets together with `sha256sum -c SHA256SUMS`.

## Credits

Independent research project. Source metadata courtesy of the U.S. National Archives and Records Administration (NARA). No government affiliation or endorsement. [MIT](LICENSE) covers the project software. See [data reuse and citation](DATASET.md#reuse-and-citation) for records and metadata.
