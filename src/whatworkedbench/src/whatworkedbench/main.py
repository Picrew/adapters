"""Generate WhatWorkedBench tasks from the pinned upstream release."""

import argparse
from pathlib import Path

from .adapter import WhatWorkedBenchAdapter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--archive", type=Path, help="Pinned upstream tar.gz for offline generation"
    )
    parser.add_argument(
        "--task-ids", nargs="+", help="Upstream instances or registry slugs"
    )
    parser.add_argument("--limit", type=int)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--split", choices=["full", "parity"], default="full")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    WhatWorkedBenchAdapter(**vars(args)).run()


if __name__ == "__main__":
    main()
