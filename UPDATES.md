# Incremental downloads · v0.4.1

Install the lightweight wheel with Python 3.11 or newer. Use the same data directory every time. If you already have the v0.4.0 collection, skip the initial download.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install https://github.com/PMC6274/project-blue-rose/releases/download/v0.4.1/project_blue_rose-0.4.1-py3-none-any.whl
.venv/bin/bluerose --data ./data download-all
```

Check live catalogs without downloading originals or modifying the archive.

```bash
.venv/bin/bluerose --data ./data update --check
```

Download new files and retain revisions. Use the first command for both collections, or limit a run to one source.

```bash
.venv/bin/bluerose --data ./data update
.venv/bin/bluerose --data ./data update --source war
.venv/bin/bluerose --data ./data update --source nara
```

The command runs once. For unattended checks, schedule it with cron or a task scheduler using absolute paths to both the CLI and the data directory. Mount removable storage first. This project does not install a background service.

## Sources

- The [NARA bulk page](https://www.archives.gov/research/catalog/catalog-bulk-downloads/uap-bulk-download) supplies electronic series IDs. We read the public JSON exports, including newly listed series, and use the object URLs they provide. A series missing from the current listing is still checked if it belongs to the baseline.
- The [PURSUE CSV](https://www.war.gov/Portals/1/Interactive/2026/UFO/uap-data.csv) supplies document and image links plus DVIDS IDs. Video and audio come from the MP4 resource on the corresponding DVIDS page, including its designated CDN.
- Both `download-all` and `update` in v0.4.1 use official distribution channels. A refusal such as HTTP 403 is reported. Rerun later to retry. The downloader does not switch providers. The research importer also uses the official CSV and document links. All 416 PDFs and 30 images matched the files served by war.gov in our [verification audit](https://github.com/PMC6274/project-blue-rose/releases/download/v0.4.1/war-verification.csv).

## How incremental downloads work

The original 1,322 files remain in the same locations. There are 1,320 distinct identities in the initial live catalogs. Two additional FBI PDFs were found only in the historical ZIP. Two PURSUE titles share one DVIDS ID.

1. Compare NARA object IDs, URL paths and catalog sizes, PURSUE document paths, release dates and redaction fields, and DVIDS IDs. Unchanged entries are skipped. A metadata change may trigger a download even if the bytes are unchanged.
2. Stage a candidate under `updates/pending`. Compute SHA-256 and check the baseline and all previous incremental files. When two links serve identical bytes, verify the existing file and retain a reference to it. Without an upstream checksum, the first transfer of a duplicate from a new URL is necessary.
3. Save new content under `updates/files/<sha256>.<ext>` and append provenance to `updates/history.json`. Previous versions remain available. Failed candidates are retried on the next run. A failed source or download produces a nonzero exit code. The other source can still succeed.

The command tracks listed files, not unlisted ZIP members or silent replacements with unchanged identifiers and metadata. It does not merge different encodings or scans based on similarity. It does not automatically run OCR, transcribe files or republish the public site. Use `download-all --verify-only` for a full checksum audit of the frozen baseline.
