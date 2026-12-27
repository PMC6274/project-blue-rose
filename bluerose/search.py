"""Read-only local FTS5 search with page citations."""

import sqlite3


def search(data, query, limit):
    with sqlite3.connect(
        (data / "research.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    ) as db:
        rows = db.execute(
            """
            SELECT d.agency,d.file_id,p.page,d.url,snippet(search,0,'[',']','...',22)
            FROM search JOIN pages AS p ON p.rowid=search.rowid
              JOIN documents AS d ON p.file_id=d.file_id
            WHERE search MATCH ? ORDER BY rank LIMIT ?
        """,
            (query, limit),
        )
        for agency, fid, page, url, excerpt in rows:
            print(f"{agency} · {fid} · page {page} · {url}")
            print(" ".join(excerpt.split()), "\n")
