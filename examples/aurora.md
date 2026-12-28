# The alien grave of Aurora, Texas

**Can the Project Blue Rose archive independently corroborate the burial of an extraterrestrial pilot in Aurora in 1897?** We found no supporting passage in the searches below. One of the most promising words turned out to be a misread column heading.

## Start with the source

The [Texas Historical Commission’s entry for Aurora Cemetery](https://atlas.thc.texas.gov/Details/5497000240) reproduces a 1976 marker that describes the crash and burial as a local legend. The marker shows that the story was being commemorated 79 years after the alleged event. It offers no contemporary burial record or identification of the supposed pilot.

## Follow the words back to the page

We searched the v0.2.0 index of 9,435 pages from 705 National Archives PDFs. Each result is one matching PDF page, even if a term appears several times.

| Search | Pages | What the surrounding text describes |
|---|---:|---|
| “alien grave”, “alien burial” or “alien cemetery” | 0 | No exact token sequence matched. |
| Aurora | 1 | A list of rail destinations including Chicago, Gary and Waukegan. [Air Force, p. 351](https://catalog.archives.gov/id/659965382) |
| Eight burial-related words | 9 | The breakdown below accounts for every page. |
| “alien bodies” | 6 | Discussion of Roswell claims in [an Air Force report, pp. 1, 5, 6, 21](https://catalog.archives.gov/id/596347939) and [a historical review, pp. 21–22](https://catalog.archives.gov/id/499915937). These passages concern a different place and period. |

### Where the nine burial matches went

| Pages | Meaning | Check the NARA record |
|---:|---|---|
| 4 | Graves is a surname | [Hearing coverage, pp. 5–6](https://catalog.archives.gov/id/651326432) and [personnel lists, pp. 175, 435](https://catalog.archives.gov/id/659965392) |
| 2 | Grave describes the severity of damage | [Security discussion, pp. 8–9](https://catalog.archives.gov/id/596347887) |
| 1 | Buried is used figuratively | [Discussion of memory, p. 2](https://catalog.archives.gov/id/596347953) |
| 1 | Burial refers to underground cable | [Construction work, p. 855](https://catalog.archives.gov/id/659965394) |
| 1 | OCR produced “Graves” from a table heading | [Personnel worksheet, p. 181](https://catalog.archives.gov/id/659965380) |

**Try the last match yourself.** Open page 181 of the PDF and compare the two halves of the worksheet. Both have a column labeled GRADE. The text recognition software rendered one heading as “Graves”. The repeated structure of the form lets us check the reading.

## Reproduce the search

After [building the local index](../RESEARCH.md#reproduce-locally), run this from the project root.

```bash
python examples/aurora.py
```

The [script](aurora.py) runs four SQLite full-text searches and prints the catalog URL, one-based PDF page, extraction method and context for each hit. The broad search uses grave, graves, burial, buried, cemetery, tomb, interred and graveyard. It searches extracted text only. Scans, alternate wording and page breaks can hide matches.

The archive covers selected federal electronic records. It does not constitute a complete search of Texas newspapers or local burial registers. A dated cemetery ledger or independently sourced contemporary account would be a useful next source. Even evidence of a burial would leave the pilot’s identity open.
