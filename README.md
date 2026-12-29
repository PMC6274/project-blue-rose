# Project Blue Rose

<img align="right" src="bluerose/assets/blue-rose.svg" width="148" alt="A blue rose stamped across a Grey's face">

*They call it gazing at the sky,*<br>
*I’ve always called it meeting someone’s eye.*<br>
*Long before the first rose grew,*<br>
*I kept a vase for one in blue.*

**[Open the interactive atlas](https://pmc6274.github.io/project-blue-rose/)** · [FAA reports](https://pmc6274.github.io/project-blue-rose/#faa) · [PDF library](https://pmc6274.github.io/project-blue-rose/#library)

**[Case studies](https://pmc6274.github.io/project-blue-rose/cases.html)** · [Roswell, New Mexico](https://pmc6274.github.io/project-blue-rose/cases.html#roswell) · [Gemini 7](https://pmc6274.github.io/project-blue-rose/cases.html#gemini) · [Washington radar](https://pmc6274.github.io/project-blue-rose/cases.html#radar) · [Go Fast](https://pmc6274.github.io/project-blue-rose/cases.html#gofast) · [Aguadilla](https://pmc6274.github.io/project-blue-rose/cases.html#aguadilla)

[Offline dashboard](https://github.com/PMC6274/project-blue-rose/releases/download/v0.3.0/explorer.html) · [Research guide](RESEARCH.md) · [Catalog v0.1.0](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.1.0) · [Dataset guide](DATASET.md) · [SQL examples](analysis.sql)

Explore U.S. government UAP records using cleaned tables, a local SQLite database and a selective Python downloader. No API keys or hosted services required.

## Incremental downloads · v0.4.1

[Install the CLI and check for updates](UPDATES.md) · [Download the wheel](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.4.1)

After the initial download, check the official NARA and PURSUE catalogs, then retrieve new files. Identical bytes share a single stored copy. Earlier versions are preserved.

```bash
bluerose --data ./data update --check
bluerose --data ./data update
```

## Media and full-text search · v0.4.0

[Browse media](https://pmc6274.github.io/project-blue-rose/media.html) · [Search for radar](https://pmc6274.github.io/project-blue-rose/media.html?q=radar) · [Download transcripts](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.4.0) · [Installation and methods](MEDIA.md)

Preview 150 videos, 30 images and 21 audio files. Select a transcript timestamp to listen or search 24,112 PDF pages by keyword. Transcripts and OCR are automated and may contain errors.

To download all 1,322 original files with the installed CLI, allow 36 GB and run the following command. Rerun it to verify existing files and fetch missing ones.

```bash
bluerose --data ./data download-all
```

## Combined atlas · v0.3.0

[Download the cleaned dataset](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.3.0) · [How we matched records](PURSUE.md)

The atlas combines 705 NARA PDFs with 602 [PURSUE](https://www.war.gov/ufo/) records across nine releases. It groups 1,307 source rows into **1,293 records**, including 1,108 PDF groups. The map locates 929 records in 38 countries and areas. These counts describe archive coverage, not distinct sightings.

Choose **PURSUE** to explore a release, click a format bar to isolate media, or select **Linked versions** to compare sources. The PDF library includes both collections. The FAA tab retains the 575 original NARA reports.

## Original NARA catalog · v0.1.0

**718 catalog records · 721 indexed files · 9 electronic series**

The first release covers the electronic records section of the [National Archives UAP bulk catalog](https://www.archives.gov/research/catalog/catalog-bulk-downloads/uap-bulk-download). These counts measure archive coverage. Several reports can refer to one event. Records also include guidance, correspondence and annual reports.

## Explore the PDF collection · v0.2.0

[Explore in your browser](https://pmc6274.github.io/project-blue-rose/) or [download the research release](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.2.0). Save **explorer.html** and open it in a browser. The charts, maps, filters and CSV export work offline. Links to individual NARA records need a connection.

- **NARA-only map** links 582 of 705 PDFs to 20 countries and areas. Filter by region, agency or term, check the evidence and export the matching rows. The map shows document coverage. A place in a file may be mentioned in passing. [How regions are assigned](RESEARCH.md#world-map)
- **FAA reports** covers 575 aviation records. Select a year, state or term, or compare the distribution with and without February 3, 2023.
- **PDF library** covers 705 documents and 9,435 pages. Filter by agency, text extraction method and review status.
- **Local full-text search** indexes native and OCR text with page citations. Full documents and transcripts stay on your machine.

The commands below build the NARA subset. Follow the [PURSUE build guide](PURSUE.md) to extend it.

To rebuild in a Python 3.11+ virtual environment with SQLite FTS5, run the following commands. Allow at least 7 GB of disk space for the archives, PDFs and working files.

```bash
python -m pip install -e '.[research]'
bluerose research --workers 4
bluerose search '"radar return"' --limit 5
```

See the [methods and data dictionary](RESEARCH.md) for accuracy limits, file paths and examples.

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

## Logo

Run `python tools/generate_logo.py` to regenerate the [black-background logo](bluerose/assets/blue-rose.svg) and [transparent web logo](bluerose/assets/blue-rose-web.svg). The [generator](tools/generate_logo.py) draws the portrait, rose, lettering and ink texture using only the Python standard library.

## Credits

Independent research project. Source metadata courtesy of the U.S. National Archives and Records Administration (NARA). No government affiliation or endorsement. [MIT](LICENSE) covers the project software. See [data reuse and citation](DATASET.md#reuse-and-citation) for records and metadata.
