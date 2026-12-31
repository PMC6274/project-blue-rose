# Media and search · v0.4.0

[Search the collection](https://pmc6274.github.io/project-blue-rose/media.html) · [Release files](https://github.com/PMC6274/project-blue-rose/releases/tag/v0.4.0)

## Download every original

Use the [v0.4.1 CLI](UPDATES.md) to download the collection from official distribution channels and check for new releases.

Use Python 3.11 or later. The wheel contains the CLI and a frozen list of 1,322 files. No Git clone or speech model is needed for downloading.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install https://github.com/PMC6274/project-blue-rose/releases/download/v0.4.1/project_blue_rose-0.4.1-py3-none-any.whl
.venv/bin/bluerose --data ./data download-all --dry-run
.venv/bin/bluerose --data ./data download-all --workers 3
.venv/bin/bluerose --data ./data download-all --verify-only
```

Replace `./data` with any destination. Allow at least 36 GB for 30,021,540,494 bytes of originals plus retained ZIP archives and staging files. Run the same command again after interruption. Completed files are checked against the packaged SHA-256 list. Partial transfers resume when the source supports ranges and returns an ETag. An existing original with different contents is reported and preserved. Move a conflicting file aside before retrying. Offline checks return a nonzero status for missing or changed files.

| Local path | Contents |
| --- | --- |
| `files/<agency>/` | 705 NARA PDFs |
| `pursue/pdf/` | 416 PURSUE PDFs named by SHA-256 |
| `media/original/` | 201 source files including 169 MP4, 22 JPEG, 8 PNG, 1 MP3 and 1 WAV |
| `bundles/` | NARA bulk ZIPs used to retrieve individual records |

The scope is the nine NARA electronic series and PURSUE releases 01–09 in the [v0.3 snapshot](PURSUE.md), with the 16 non-PDF NARA objects restored from the catalog. Two PURSUE rows refer to the same DVIDS video 1007720. A single file serves both. Separate scans and the MP3 and WAV editions of NARA record 686210432 are retained. Counts measure files, not events.

NARA ZIP members are checked using the archive length, CRC and the frozen file hash. Several published catalog sizes are rounded or capped. The DAF WAV is 2,248,705,100 bytes. PURSUE PDFs and images come from [war.gov](https://www.war.gov/ufo/). All 446 archived files matched the [official downloads by SHA-256](https://github.com/PMC6274/project-blue-rose/releases/download/v0.4.1/war-verification.csv). MP4s use the playback resources linked by DVIDS, which may be re-encoded by the publisher. The checksums identify the bytes retrieved for this snapshot. They do not certify camera originals or authenticate the reports. The MIT license covers code. Consult the source record for rights and restrictions on media.

## Search and reuse

Across 171 time-based files (18.04 hours, including alternate editions), 20 audio files and 3 videos have 3,018 searchable segments in total. Eight videos have no audio track. No speech was detected in 139 videos. One audio transcript was withheld as unreliable.

Select a result to view a compressed preview or open its source. Try [radar](https://pmc6274.github.io/project-blue-rose/media.html?q=radar). Select a timestamp to play from the beginning of a matching segment. Switch to the full transcript for context. A blank query shows media by default. Choose PDF to browse all indexed documents.

- `inventory.csv` maps local paths to source titles, agencies, record links, sizes and checksums.
- The [v0.4.1 raw.json manifest](https://github.com/PMC6274/project-blue-rose/releases/download/v0.4.1/raw.json) gives relative paths, download URLs, exact ZIP members, byte counts and SHA-256 for every original.
- `media.json` gives the source, title, ID, preview path, checksums, duration in seconds, transcript status and segments as arrays of start, end and English text. Resolve preview paths relative to the Pages site. Join PURSUE IDs to the v0.3 canonical column and NARA IDs to v0.1 object IDs after removing the NARA prefix.
- `transcripts.csv` has one row per machine-generated segment. Times are approximate, especially on long recordings where segments can span about 30 seconds. The model can omit speech or invent words on noisy radio channels. Verify every quotation against the original. An empty result does not establish silence. The review field lists omitted time ranges in seconds. We suppress four or more consecutive identical segments and within-segment repetitions of 8–50 characters repeated four or more times. We also withhold the short Mercury-Redstone 4 transcript because alternate decodes produced inconsistent text. Audio remains available throughout.
- The browser matches whole words within one title, one segment or one PDF page. The PDF index stores word-to-page references for 24,112 pages across 1,108 primary documents. It includes ASCII words of 2–32 letters and years from 1800 through 2099. It omits raw page text, word order and other numbers. Scans can have OCR errors. Images are searchable by metadata. The original atlas retains its v0.3 record counts.

## Rebuild from the repository

Install FFmpeg with ffprobe, libx264 and AAC. Use the project root and the default data directory. Run the raw download above. Place the [v0.1 objects table](https://github.com/PMC6274/project-blue-rose/releases/download/v0.1.0/objects.csv) at `dist/objects.csv`. The media pipeline runs locally using faster-whisper base.en on CPU, with speech detection except on seven noisy radio clips. The first run obtains model weights if absent. Long recordings use batched inference. Results may vary between machines.

```bash
python -m pip install -e '.[media]'
python -m tools.media_process
python -m tools.media_preview
python -m tools.media_release
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [localhost](http://127.0.0.1:8000/media.html). The committed PDF index can be regenerated with `python -m tools.media_index` after [building both PDF caches](PURSUE.md#reproduce). Website previews are JPEG, AAC audio in M4A, and H.264 video at 12 fps within 480 × 360 pixels. Use original files for frame analysis.
