"""Print every candidate page for the Aurora example. Run from the project root."""

import argparse
import sqlite3
from pathlib import Path

QUERIES = {
    "Specific phrases": '"alien grave" OR "alien burial" OR "alien cemetery"',
    "Place": "aurora",
    "Burial language": "grave OR graves OR burial OR buried OR cemetery OR tomb OR interred OR graveyard",
    "Comparison": '"alien bodies"',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "database", nargs="?", type=Path, default=Path("data/research.sqlite")
    )
    args = parser.parse_args()
    db = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for label, query in QUERIES.items():
            rows = db.execute(
                """SELECT d.url, p.page, p.method, snippet(search,0,'[',']','…',22)
                   FROM search JOIN pages p ON p.rowid=search.rowid
                   JOIN documents d ON d.file_id=p.file_id
                   WHERE search MATCH ? ORDER BY d.file_id,p.page""",
                (query,),
            ).fetchall()
            print(
                f"\n{label} · {len(rows)} {('page' if len(rows) == 1 else 'pages')} · {query}"
            )
            for url, page, method, excerpt in rows:
                print(url, f"p. {page}", method, " ".join(excerpt.split()))
    finally:
        db.close()


if __name__ == "__main__":
    main()
