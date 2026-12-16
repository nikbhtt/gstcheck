"""Command line: gstcheck invoices.csv [--format md|csv|json] [--out FILE] [--strict]

Exit codes: 0 no errors, 1 errors found (or warnings with --strict), 2 bad input.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

from .gstin import gstin_checksum
from .report import to_csv, to_json, to_markdown
from .validate import summarize, validate_rows


def read_rows(path: Path) -> list[dict]:
    if path.suffix.lower() in (".xlsx", ".xls"):
        import pandas as pd
        df = pd.read_excel(path, dtype=str).fillna("")
        return df.to_dict("records")
    with path.open(newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="gstcheck", description="Validate GST invoice data before filing.")
    ap.add_argument("file", nargs="?", help="invoice lines as CSV or Excel")
    ap.add_argument("--format", choices=["md", "csv", "json"], default="md")
    ap.add_argument("--out", help="write the report here instead of stdout")
    ap.add_argument("--strict", action="store_true", help="fail on warnings too")
    ap.add_argument("--tolerance", type=float, default=1.0, help="rupees allowed for rounding")
    ap.add_argument("--min-hsn-digits", type=int, default=4, choices=[4, 6, 8],
                    help="6 for businesses above Rs 5 crore turnover")
    ap.add_argument("--as-of", help="treat this YYYY-MM-DD as today (for future-date checks)")
    ap.add_argument("--checksum", metavar="FIRST14", help="print the check digit for 14 GSTIN characters")
    a = ap.parse_args(argv)

    if a.checksum:
        try:
            print(a.checksum.upper() + gstin_checksum(a.checksum))
            return 0
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
    if not a.file:
        ap.print_usage(sys.stderr)
        return 2
    path = Path(a.file)
    if not path.exists():
        print(f"error: {path} not found", file=sys.stderr)
        return 2
    try:
        rows = read_rows(path)
        today = date.fromisoformat(a.as_of) if a.as_of else None
    except (ValueError, UnicodeDecodeError, csv.Error) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    issues = validate_rows(rows, today=today, tolerance=a.tolerance, min_hsn_digits=a.min_hsn_digits)
    if any(x.code == "MISSING_COLUMNS" for x in issues):
        print(f"error: {issues[0].message}", file=sys.stderr)
        return 2
    summary = summarize(rows, issues)
    text = {"md": lambda: to_markdown(summary, issues, path.name),
            "csv": lambda: to_csv(issues),
            "json": lambda: to_json(summary, issues)}[a.format]()
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        print(f"{summary['errors']} errors, {summary['warnings']} warnings -> {a.out}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    if summary["errors"] or (a.strict and summary["warnings"]):
        return 1
    return 0
