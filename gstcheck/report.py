"""Render validation results as Markdown, CSV or JSON."""

from __future__ import annotations

import csv
import io
import json

from .validate import Issue


def to_markdown(summary: dict, issues: list[Issue], source: str = "") -> str:
    lines = [f"# GST invoice check{': ' + source if source else ''}", ""]
    ok = summary["errors"] == 0
    lines.append(f"**Result: {'PASS' if ok else 'FAIL'}.** "
                 f"{summary['lines']} lines across {summary['invoices']} invoices; "
                 f"{summary['errors']} errors and {summary['warnings']} warnings; "
                 f"{summary['invoices_with_errors']} invoices need fixing before filing.")
    if summary["by_code"]:
        lines += ["", "| Check | Count |", "|---|---|"]
        lines += [f"| {code} | {n} |" for code, n in summary["by_code"].items()]
    if issues:
        lines += ["", "## Issues", "", "| Invoice | Line | Severity | Check | Detail |",
                  "|---|---|---|---|---|"]
        for x in sorted(issues, key=lambda x: (x.severity != "error", x.invoice_no, x.line)):
            detail = x.message.replace("|", "/")
            lines.append(f"| {x.invoice_no or '-'} | {x.line or 'invoice'} | {x.severity} "
                         f"| {x.code} | {detail} |")
    return "\n".join(lines) + "\n"


def to_csv(issues: list[Issue]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["invoice_no", "line", "severity", "code", "message"])
    w.writeheader()
    for x in issues:
        w.writerow({k: getattr(x, k) for k in w.fieldnames})
    return buf.getvalue()


def to_json(summary: dict, issues: list[Issue]) -> str:
    return json.dumps({"summary": summary, "issues": [x.to_dict() for x in issues]}, indent=2)
