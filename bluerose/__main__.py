"""Command line entry point for Project Blue Rose."""

import argparse
from pathlib import Path

from . import catalog, download, release


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bluerose")
    parser.add_argument("--data", type=Path, default=Path("data"))
    sub = parser.add_subparsers(dest="command", required=True)
    find = sub.add_parser("search", help="Query the local full-text index")
    find.add_argument("query", help="SQLite FTS5 term or quoted phrase")
    find.add_argument("--limit", type=int, default=10)
    research = sub.add_parser(
        "research", help="Fetch PDFs, extract text and build offline analytics"
    )
    research.add_argument("--workers", type=int, choices=range(1, 17), default=4)
    research.add_argument(
        "--offline", action="store_true", help="Use existing inputs without network"
    )
    research.add_argument("--out", type=Path, default=Path("dist/research"))
    sync = sub.add_parser("sync", help="Refresh NARA metadata only")
    build = sub.add_parser(
        "build", help="Generate tables, database, checksums and analysis"
    )
    build.add_argument("--out", type=Path, default=Path("dist"))
    build.add_argument(
        "--audit-bundles", action="store_true", help="Cross-check FAA and FBI ZIPs"
    )
    get = sub.add_parser(
        "download", help="Download selected files or agency ZIP archives"
    )
    for p in (sync, get):
        p.add_argument(
            "--agency", choices=sorted(catalog.SERIES), type=str.upper, action="append"
        )
        p.add_argument("--workers", type=int, default=3, choices=range(1, 7))
    get.add_argument(
        "--bundle", action="store_true", help="Download official ZIP per agency"
    )
    get.add_argument("--format", choices=["pdf", "mp4", "mp3", "wav"])
    get.add_argument("--naid", action="append")
    get.add_argument("--limit", type=int)
    get.add_argument("--refresh", action="store_true")
    get.add_argument("--dry-run", action="store_true")
    raw = sub.add_parser(
        "download-all", help="Download and verify all NARA and PURSUE originals"
    )
    raw.add_argument("--workers", type=int, choices=range(1, 7), default=3)
    raw.add_argument("--dry-run", action="store_true")
    raw.add_argument(
        "--verify-only", action="store_true", help="Check files offline without writing"
    )
    live = sub.add_parser(
        "update", help="Check live UAP catalogs and store new originals"
    )
    live.add_argument(
        "--dry-run", "--check", action="store_true", help="Read metadata only"
    )
    live.add_argument("--source", choices=["all", "war", "nara"], default="all")
    args = parser.parse_args(argv)
    if args.command == "update":
        from . import update

        return update.run(args.data, args.source, args.dry_run)
    if args.command == "download-all":
        from .raw import run

        return run(args.data, args.workers, args.dry_run, args.verify_only)
    if args.command == "search":
        from .search import search

        if args.limit < 1 or not (args.data / "research.sqlite").is_file():
            find.error("Run research first and choose a positive limit")
        search(args.data, args.query, args.limit)
        return 0
    if args.command == "research":
        from .corpus import extract, fetch, refine
        from .research import publish

        if not args.offline:
            fetch(args.data)
        extract(args.data, args.workers)
        refine(args.data, args.workers)
        publish(args.data, args.out)
        return 0
    if args.command == "build":
        release.build(args.data, args.out, args.audit_bundles)
        return 0
    agencies = sorted(set(args.agency or catalog.SERIES))
    ids = [catalog.SERIES[a] for a in agencies]
    if args.command == "sync":
        jobs = [
            (catalog.metadata_url(s), args.data / "catalog" / f"{s}.json", None)
            for s in ids
        ]
        return download.run(jobs, args.workers, refresh=True)
    if not any((args.agency, args.format, args.naid)):
        get.error("select --agency, --format or --naid")
    if args.bundle:
        if args.naid or args.format or args.limit:
            get.error("--bundle requires only an agency selection")
        jobs = [
            (catalog.bundle_url(s), args.data / "bundles" / f"{s}.zip", None)
            for s in ids
        ]
    else:
        _, objects, _ = catalog.load(args.data / "catalog", agencies)
        jobs = [
            (
                o["url"],
                args.data / "files" / o["agency"] / f"{o['object_id']}.{o['format']}",
                o["bytes"],
            )
            for o in objects
            if (not args.naid or o["naid"] in args.naid)
            and (not args.format or o["format"] == args.format)
        ]
        if args.limit is not None:
            if args.limit < 1:
                get.error("--limit must be positive")
            jobs = jobs[: args.limit]
    if not jobs:
        get.error("no matching files")
    print(
        f"{len(jobs)} files, {sum(n or 0 for _, _, n in jobs):,} known bytes, "
        f"{sum(n is None for _, _, n in jobs)} sizes unknown"
    )
    if args.dry_run:
        for url, path, _ in jobs:
            print(path, url)
        return 0
    status = download.run(jobs, args.workers, args.refresh)
    if status and not args.bundle:
        print(
            "For unavailable URLs or size conflicts try download --agency CODE --bundle"
        )
    return status


if __name__ == "__main__":
    raise SystemExit(main())
