# Combined atlas · v0.3.0

[Open the atlas](https://pmc6274.github.io/project-blue-rose/) · [Download the release](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.3.0)

## Coverage

The starting set is the [v0.2.0 NARA research collection](RESEARCH.md) of 705 PDFs, including 575 FAA reports. The combined atlas does not include the 16 non-PDF NARA assets in the older catalog. [War.gov PURSUE](https://www.war.gov/ufo/) releases 01–09 add 602 rows through December 11, 2026. The nine batches contain 416 PDFs, 137 video listings, 30 images and 19 audio listings. Media links and metadata are included. We did not download or transcribe audio or video.

The research importer reads the [official war.gov catalog](https://www.war.gov/Portals/1/Interactive/2026/UFO/uap-data.csv) and follows its document and image links. The official CSV matched the pinned releases 01–09 snapshot byte for byte. We compared the archive’s 416 PDFs and 30 images against fresh downloads from war.gov. All 446 SHA-256 values matched. See the [file-by-file verification table](https://github.com/PMC6274/project-blue-rose/releases/download/v0.4.1/war-verification.csv) and [download manifest](bluerose/assets/raw.json). The [release notes](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.4.1) document the acquisition history.

We processed the PDFs locally with PDFium and Tesseract. Of 14,744 new pages, 12,237 used embedded text, 1,851 used OCR and 656 yielded no usable text. No third-party transcript, scoring or generated summary is included. As a secondary cross-check we compared PDF paths and candidate texts with [UAP Insight's dataset](https://huggingface.co/datasets/uapinsight/pursue-dataset/tree/e8533c209c8a80bb1381ff62e2e77d53f8927632) (CC BY 4.0). All 416 PDF paths matched. Scans, redactions and poor embedded text can cause missed matches.

## Counting rules

| View | Source rows | Default groups |
|---|---:|---:|
| PDFs | 1,121 | 1,108 |
| Videos | 137 | 136 |
| Audio | 19 | 19 |
| Images | 30 | 30 |
| Total | 1,307 | 1,293 |

All 1,121 PDF byte hashes differ. Grouping also accounts for reviewed editions. Five State Department cables have matching message references and matching text in both collections. Examples include [NARA's Moscow cable](https://catalog.archives.gov/id/651326428) and [PURSUE Cable 003](https://www.war.gov/medialink/ufo/release_1/059uap00011.pdf). We retained conflicting catalog dates as supplied. Mexico cable 005 is dated 2003 in the PURSUE listing but the document header says 2023.

Other groups cover two pairs of NARA annual reports, three identical-text Skywatch pairs, three NARA magazine entries for the same two pages, two scans of the Sary Shagan CIA report and two video titles pointing to [DVIDS 1007720](https://www.dvidshub.net/video/1007720/dow-uap-pr057a-spherical-uap-clouds). A shared target does not prove that both titles were intended for that video. Video rows use the DVIDS ID, never the paired PDF. FAA rows with conflicting local areas remain visible in the original FAA tab. Grouping is conservative and may miss editions or combine records with identical visible text.

The world map and PDF library apply filters first, then keep one matching row per canonical ID, preferring the designated representative. NARA takes precedence for shared cables. Select **All source rows** for the complete index or **Linked versions** for grouped records. The FAA tab retains original NARA counts.

The map assigns a single area using [NARA evidence](bluerose/geography.py) or PURSUE's incident location. Unresolved, oceanic, orbital, historical and multi-country labels stay in the table. The 929 mapped groups cover 38 regions. The remaining 364 have no single mapped region. Three pairs of FAA forms share dates and distinctive location or narrative details. **Possible same event** links them without merging. This collection cannot establish a unique incident count.

## Files and fields

- [records.csv](datasets/v0.3.0/records.csv) and [records.json](datasets/v0.3.0/records.json) contain every source row. [unique.csv](datasets/v0.3.0/unique.csv) contains the primary representatives.
- For compatibility, the field named `naid` holds a NARA identifier on NARA rows and a local P-prefixed or DVIDS-prefixed identifier on PURSUE rows. Use `url` for original source links. `source`, `kind`, `agency`, `release`, `released`, `incident_date` and `pairing` retain provenance. Incident dates are free text. Dates omitted from the NARA PDF table are available in the separate FAA table.
- `canonical`, `primary`, `copies`, `reason`, `related`, `other_urls` and `event_candidate` describe grouping and links. Image sizes and hashes come from the manifest. Media text counts are zero because no PDF analysis applies.
- [similarity.csv](datasets/v0.3.0/similarity.csv) lists candidate PDF pairs. We compare sets of CRC32 fingerprints of consecutive four-word sequences from local text (lowercase ASCII alphanumerics, minimum two characters). At least 32 distinct sequences per document and Jaccard similarity of 0.65 are required. A score alone never triggers a merge. The review list may include boilerplate. Reviewed matches outside this threshold are recorded in the full table.
- [Checksums](datasets/v0.3.0/SHA256SUMS) cover the four data files. The MIT license applies to project code. Check the source agencies' rights and restrictions for underlying materials.

## Reproduce

Install the research extras and run the NARA pipeline as in the README. From the repository root run the following commands. Keep at least 7 GB extra for PURSUE originals and caches.

```bash
python -m tools.import_pursue --workers 4
python -m tools.build_pages
python -m unittest -q
```

Use `--offline` on the import command to reuse verified local inputs. If the official catalog or a PDF changes, the snapshot import stops on a checksum mismatch. Use [incremental updates](UPDATES.md) to collect later releases. To rebuild the website without downloading PDFs, use the committed combined JSON plus v0.2.0 tables as described in [the Pages guide](RESEARCH.md#rebuild-github-pages). PDF text stays in local page caches. The SQLite CLI search still targets NARA only.
