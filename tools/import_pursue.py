"""Run after NARA research. Raw PDFs and page text stay outside Git."""

import argparse
from pathlib import Path

from bluerose import combined, pursue


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--workers", type=int, choices=range(1, 17), default=4)
    args = parser.parse_args()
    data = Path("data")
    root = data / "pursue"
    if not args.offline and pursue.fetch(root, min(4, args.workers)):
        raise RuntimeError("Incomplete PDF download")
    pursue.inputs(root, True)
    counts = pursue.extract(data, args.workers)
    combined.build(data, Path("dist/research"), Path("datasets/v0.3.0"), counts)


if __name__ == "__main__":
    main()
