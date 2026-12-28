# NARA research atlas · v0.2.0

[Combined v0.3.0 coverage and methods](PURSUE.md)

[Download the offline explorer](https://github.com/PMC6274/project-blue-rose/releases/download/v0.2.0/explorer.html) · [NARA source index](https://www.archives.gov/research/catalog/catalog-bulk-downloads/uap-bulk-download) · [Original metadata guide](DATASET.md)

## What changes when one day is removed?

The FAA sample includes 575 reports across 302 reported dates. Of the 49 reports dated February 3, 2023, 45 contain “balloon” or “balloons”. Those 45 account for about 74% of all 61 reports containing that term.

| FAA measure | All dates | Excluding February 3, 2023 |
|---|---:|---:|
| Reports | 575 | 526 |
| Reports mentioning balloons | 61 | 16 |
| Missouri | 45 | 14 |
| California | 39 | 39 |
| Florida | 37 | 37 |
| Texas | 35 | 35 |

Missouri's lead in this snapshot depends on that day. Reporting practices and multiple reports of the same event can influence totals. The data do not establish how many distinct events occurred, what caused them or where sightings are most likely. Use **All days → Exclude Feb 3, 2023** to test the effect across other filters.

329 FAA documents contain “light” or “lights”, 93 mention radar and 44 mention satellites. Each PDF counts once per group, even when a term is negated or appears several times. For example, “no radar return” counts as a radar mention. Groups overlap. The explorer applies case-insensitive whole-word matches to the full extracted text, including headings. Patterns are in [research.py](bluerose/research.py).

## World map

[Open the live atlas](https://pmc6274.github.io/project-blue-rose/). Its original 705 NARA PDF records and 575 FAA reports come from the v0.2.0 tables. The FAA reports are a subset of the PDFs. The original downloadable HTML predates the world view.

The [region index](bluerose/geography.py) assigns at most one country or area to a PDF. For FAA files it uses the reported area. Puerto Rico is separate from the 50 states and DC. Empty fields, offshore descriptions and the conflicting “Cockburn Town, Bahamas” label remain unassigned. For other files we manually select a geographic subject from the title or a specific page. The world table and CSV include the supporting evidence. For example, the [Dushanbe cable](https://catalog.archives.gov/id/651228911) describes flight over Kazakhstan on page 2. The map uses Kazakhstan.

This initial review locates 582 PDFs in 20 regions. The other 123 include unreviewed files. Counts measure archive coverage. No location or event is verified by its appearance on this map. Contemporary [World Atlas 2.0.2](https://github.com/topojson/world-atlas) boundaries use Natural Earth at 1:110m. Circles serve as selection targets for small areas and are unrelated to object coordinates. Region colors retain the other filters when one region is selected.

The [PURSUE releases](https://www.war.gov/ufo/) joined the atlas in v0.3.0. For example, [NARA 596347957, page 2](https://catalog.archives.gov/id/596347957) and [a PURSUE report, section 2.3](https://www.war.gov/medialink/ufo/release_1/255_413270_ufo%27s_and_defense_what_should_we_prepare_for.pdf#page=19) both cover Tehran in September 1976. They are separate documents. The combined atlas retains both.

### Rebuild GitHub Pages

From a checkout with the project installed, place [documents.csv](https://github.com/PMC6274/project-blue-rose/releases/download/v0.2.0/documents.csv) and [faa.csv](https://github.com/PMC6274/project-blue-rose/releases/download/v0.2.0/faa.csv) in `dist/research/`, or use the files produced by `bluerose research`. Run `python -m tools.build_pages` and open `docs/index.html`. GitHub Pages serves only `docs/` on `main`. The HTML embeds the public fields, map boundaries, license notices and transparent logo. It needs no API key, tile server or external JavaScript.

## Maps and dates

**States** uses the NARA description's reported area. It maps 540 FAA records to states or DC. Of the remaining 35, 22 lack an area and 13 fall outside the covered geography. Unmapped records stay in the table. The date is the catalog's reported-on date. Sixteen dates disagree with their titles. Use the matching-dates filter to exclude them.

**Points** is exploratory. All 201 Washington Operations Center forms label both numeric fields “Latitude”. The parser treats the second as a possible longitude, checks broad bounds and rounds both fields to two decimals. The map plots 199 pairs with Alaska inset. Two fall outside the projection. Points can overlap and may mark a reporting reference or aircraft position. Do not treat them as verified object coordinates. The 374 Skywatch reports do not supply the same pair. The two views therefore describe different subsets.

Boundaries come from [US Atlas 3.0.1](https://github.com/topojson/us-atlas), derived from the U.S. Census Bureau 2017 cartographic boundaries. The [boundary license](bluerose/assets/US-ATLAS-LICENSE) is embedded in the explorer.

## Files and coverage

The December 27, 2026 snapshot includes all 705 PDFs indexed in [v0.1.0](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.1.0). Other media are excluded. There are eight PDF agencies because the CBP series contributes videos. The 30 Air Force PDFs alone contain 8,093 pages. Page-weighted comparisons are dominated by that collection.

| Release file | Unit and fields |
|---|---|
| explorer.html | Standalone HTML with report and document data. No remote libraries or page text. |
| documents.csv | One PDF per file_id. Includes naid, agency, title, SHA-256, actual and catalog byte sizes, page and method counts, review flags summed per file, character count including separators and matching term groups. |
| pages.csv | One row per file_id and one-based PDF page. Includes selected method, OCR confidence when attempted, character count, review and refined flags. |
| faa.csv | One FAA report per naid. Includes reported date and area, agreement with title date, mapped state, inferred pair, form and binary term flags. |
| inputs.csv | Catalog URLs, row counts and SHA-256 values for metadata and the four ZIP inputs. |
| SHA256SUMS | Hashes of the five release assets listed above. |

Join to v0.1.0 by file_id or naid. Archive files were matched by exact name, with the two additional FBI PDF matches documented in the metadata guide. ZIP reads check CRCs. Sixteen actual sizes differ from nonempty JSON sizes. Both are retained. Local hashes identify retrieved bytes without certifying authenticity.

## Extraction quality

PDFium reads native text first. Pages with fewer than 100 alphanumeric characters or more than five replacement characters also go through English Tesseract. The first pass renders grayscale pages up to 1,850 pixels on the long side. OCR is preferred when it contributes more alphanumeric characters or replaces malformed native text. Difficult Air Force scans receive a second read up to 2,700 pixels, trimming border noise. A heuristic compares body-word counts and OCR confidence. The higher-resolution output was selected on 30 pages. Local first-pass caches are retained.

| Page measure | Count |
|---|---:|
| Native text selected | 2,034 |
| OCR selected | 7,395 |
| No usable text | 6 |
| Total | 9,435 |
| OCR attempted, including pages retaining native text | 8,027 |
| Flagged for review, across methods | 4,043 |

Review flags identify empty pages, native text under 30 alphanumeric characters, or OCR with fewer than 12 alphabetic tokens of at least three letters after excluding common stamp lines, or mean confidence below 65. Confidence describes the OCR attempt, even when native text wins. It is not calibrated accuracy. Of the flagged pages, 3,967 are Air Force pages. Many contain little beyond declassification markings. A visual check of the six empty results found a blank page, image-heavy pages and a noisy report cover. Search misses remain possible. Verify quotations, numbers, page context and apparent absences against originals. No redaction recovery is attempted.

## Reproduce locally

Use Python 3.11 or newer in a fresh virtual environment. Tested with Python 3.12, pypdfium2 5.16.1, Pillow 13.0.0, tesserocr 2.13.0 and Tesseract 5.5.4. The [English model](https://github.com/tesseract-ocr/tessdata_fast) is checked against a pinned SHA-256. Systems lacking a tesserocr wheel may need Tesseract and Leptonica development packages.

```bash
python -m pip install -e '.[research]'
bluerose research --workers 4
bluerose search '"radar return"' --limit 5
bluerose search 'balloon AND radar'
python -m unittest -v
```

Run from a clean directory for a new snapshot. The command caches downloads, matches FAA, FBI, DAF and NSA ZIP members, retrieves the other PDFs individually and indexes pages. Bundles include some non-PDF media that stay compressed. Rerun after interruption to reuse completed eight-page batches. Use `bluerose research --offline` with all inputs already present. Change the top-level `--data` directory to keep snapshots separate. Live archives may change. Compare input hashes before comparing results.

- `data/files/AGENCY/` stores PDFs named by file_id with a .pdf suffix.
- `data/text/` stores UTF-8 transcriptions separated by form feeds.
- `data/research.sqlite` stores documents, pages and the FTS5 search index. Join search.rowid to pages.rowid and pages.file_id to documents.file_id.
- `dist/research/` contains only the public derivatives. Keep raw text, PDFs and local caches private. NARA restrictions on originals still apply. See [reuse and attribution](DATASET.md#reuse-and-citation).

Source metadata and records courtesy of the U.S. National Archives and Records Administration. This is an independent analysis.
