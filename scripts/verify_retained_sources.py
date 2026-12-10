#!/usr/bin/env python3
"""Verify retained files under data/raw/ against docs/retained_source_files.sha256.

Does not download anything. Exit status 0 if every listed path that is present
matches; 1 if a present file differs or is unreadable; 2 if the checksum file
is missing. Paths listed in the checksum file but absent from disk are reported
as missing and do not by themselves cause a non-zero exit (so a partial local
copy can be checked incrementally). Pass --require-all to fail when any listed
file is missing.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUMS = ROOT / "docs" / "retained_source_files.sha256"
DEFAULT_RAW = ROOT / "data" / "raw"


def load_sums(path: Path) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            raise SystemExit(f"bad checksum line: {line!r}")
        digest, rel = parts[0], parts[-1]
        if rel.startswith("*"):
            rel = rel[1:]
        rows.append((digest.lower(), rel))
    return rows


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sums", type=Path, default=DEFAULT_SUMS)
    parser.add_argument("--raw", type=Path, default=DEFAULT_RAW)
    parser.add_argument(
        "--require-all",
        action="store_true",
        help="Fail if any listed file is missing from data/raw/.",
    )
    args = parser.parse_args()
    if not args.sums.is_file():
        print(f"checksum file not found: {args.sums}", file=sys.stderr)
        return 2

    rows = load_sums(args.sums)
    missing = mismatched = ok = 0
    for digest, rel in rows:
        path = args.raw / rel
        if not path.is_file():
            print(f"MISSING  {rel}")
            missing += 1
            continue
        got = sha256_file(path)
        if got != digest:
            print(f"MISMATCH {rel}\n  expected {digest}\n  got      {got}")
            mismatched += 1
        else:
            print(f"OK       {rel}")
            ok += 1

    print(f"summary: ok={ok} missing={missing} mismatched={mismatched} listed={len(rows)}")
    if mismatched:
        return 1
    if args.require_all and missing:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
