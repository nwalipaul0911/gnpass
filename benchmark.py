#!/usr/bin/env python3
"""Local benchmark for an authorized password-strength assessment.

Check whether a known synthetic or explicitly authorized test password
appears in a generated wordlist, and where. This helper only compares
local text; it does not attempt authentication or contact any service.

Usage:
    python3 benchmark.py WORDLIST_FILE PASSWORD [PASSWORD ...]
"""

from __future__ import annotations

import sys
import time


def find_rank(wordlist_path: str, target: str) -> tuple[int | None, int]:
    """Find a target password and count candidates in a wordlist.

    Args:
        wordlist_path: Path to the newline-delimited candidate file.
        target: Exact password text to locate.

    Returns:
        A pair containing the target's 1-based line number (or ``None`` when
        missing) and the total number of wordlist lines.
    """
    rank = None
    total = 0
    with open(wordlist_path, encoding="utf-8", errors="replace") as fh:
        for i, line in enumerate(fh, start=1):
            total = i
            if line.rstrip("\n") == target:
                rank = i
    return rank, total


def main(argv: list[str]) -> int:
    """Run the benchmark against one or more known test passwords.

    Args:
        argv: Complete process argument vector, including the script name.

    Returns:
        ``0`` when at least one target is found, ``1`` for invalid usage,
        or ``2`` when none of the targets are found.
    """
    if len(argv) < 3:
        print(f"Usage: {argv[0]} WORDLIST_FILE PASSWORD [PASSWORD ...]", file=sys.stderr)
        return 1

    wordlist_path, targets = argv[1], argv[2:]

    t0 = time.perf_counter()
    results = []
    for target in targets:
        rank, total = find_rank(wordlist_path, target)
        results.append((target, rank, total))
    elapsed = time.perf_counter() - t0

    hits = sum(1 for _, rank, _ in results if rank is not None)
    print(f"Wordlist: {wordlist_path}")
    print(f"Scanned in {elapsed:.3f}s")
    print(f"Hit rate: {hits}/{len(results)} password(s) found\n")

    for target, rank, total in results:
        if rank is None:
            print(f"  MISS  {target!r}  (not in {total} candidates)")
        else:
            pct = rank / total * 100 if total else 0
            print(f"  HIT   {target!r}  at line {rank} of {total} ({pct:.2f}% of the way through)")

    return 0 if hits else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
