# U.S. UAP Records — NARA Electronic Records

**Version 0.1.0 · Retrieved 2026-12-27 · Project Blue Rose**

The snapshot covers nine [NARA electronic records series](https://www.archives.gov/research/catalog/catalog-bulk-downloads/uap-bulk-download) in [Record Group 615](https://www.archives.gov/research/topics/uaps/rg-615). It excludes the other bulk catalog sections, social media, news and unsourced claims. No PDFs, videos, transcripts, contact directories or full narrative descriptions are redistributed. The catalog titles can contain names or flight identifiers.

## Tables

CSV is UTF-8 with a header. JSON Lines has one object per line. Empty CSV fields and nulls indicate unavailable or inapplicable values. Read identifiers as text. Join records to objects by naid and records to sources by series_id. Group records before counting if joining multiple files.

### records · 718 rows

- **naid** is the National Archives item ID. **catalog_url** links to its description. **series_id** identifies the parent series.
- **agency** describes the contributing series. Codes are FAA (Federal Aviation Administration), DAF (Department of the Air Force), OSD (Office of the Secretary of Defense), ODNI (Office of the Director of National Intelligence), NRC (Nuclear Regulatory Commission), FBI (Federal Bureau of Investigation), NSA (National Security Agency), STATE (Department of State) and CBP (Customs and Border Protection).
- **title** preserves catalog wording after Unicode NFC and whitespace normalization. Duplicate identifiers with identical normalized values collapse. Conflicting values stop the build. Similar titles and related events remain distinct.
- **access_status**, **use_status** copy the catalog restriction labels when present. Missing labels convey no permission.
- **title_date** parses the final numeric US date in an FAA title. **reported_date** parses the English date in the description's “reported … on” clause. ISO dates indicate calendar days, with no inferred time zone. Neither field establishes exact observation time. **reported_area** preserves the area in that clause, including location codes. The joined string “theAtlantic Ocean” is repaired to “Atlantic Ocean”. Missing locations stay unknown.
- **date_check** is match, conflict, incomplete, or not_applicable outside FAA. Of 575 FAA records, 559 agree and 16 conflict. 22 lack an extracted area. No dates were inferred for other agencies.
- **listed_objects** counts links supplied by JSON. **declared_objects** uses the declared total if provided and otherwise the listed count.

### objects · 721 rows

- **file_id** is the local key. It uses **object_id** where present and a prefixed ZIP key otherwise. **naid** and **agency** identify the parent. **filename**, **format**, **url** identify the file, lower-case extension and original link. A supplied URL may fail or expire.
- **bytes** comes from JSON. **bundle_member** and **bundle_bytes** come from the official FAA and FBI ZIP directories only. **size_conflict** is 1 for a mismatch, 0 for a match, null when no comparison is possible. FAA 237UAP00011.pdf is 49,849 bytes in JSON and 51,295 in the archive and direct response.
- The FBI export provides only the first object per record. Two additional redacted PDF names matched unique variant control numbers on records 653523962 and 653628630. Their URL and object ID are null. Use the FBI bundle in sources. No URL was guessed. The release contains 705 PDF, 14 MP4, 1 MP3 and 1 WAV entries.
- Only the FAA and FBI ZIP inventories were reconciled. The project has not inspected the contents or confirmed availability of every indexed file.

### sources · 9 rows

**agency**, **series_id**, **url**, **rows** and **sha256** describe the exact metadata exports. **bundle_url** identifies the corresponding official ZIP and **bundle_sha256** fingerprints each ZIP used for reconciliation. Rebuilding from live sources can change the result. SQLite binary layout can vary by SQLite version.

## Interpretation

Catalog selection, reporting rules and release dates limit comparisons. For example, 336 of the 575 FAA records have a reported date in 2023. Restricting the sample to matching dates yields 324 of 559. These proportions cannot establish population rates, the number of independent incidents, or the origin of any observation.

## Reuse and citation

NARA describes its [catalog metadata as public domain](https://narations.blogs.archives.gov/2016/04/25/the-new-read-write-api-for-our-catalog/). Project Blue Rose claims no exclusive rights over these factual metadata. The MIT software license does not grant rights over the underlying documents or media. Consult each item's use restrictions and [NARA guidance](https://www.archives.gov/faqs) before reusing originals.

Suggested citation: Project Blue Rose (2026). *U.S. UAP Records — NARA Electronic Records*, v0.1.0. Derived from the U.S. National Archives and Records Administration, Record Group 615. https://github.com/PMC6274/project-blue-rose/releases/tag/v0.1.0
