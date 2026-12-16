"""Rule checks over invoice line items.

Input is one row per invoice line with these columns (extra columns are kept
but ignored):

  invoice_no, invoice_date (YYYY-MM-DD), supplier_gstin, buyer_gstin
  (blank for B2C), place_of_supply (2-digit state code), hsn, taxable_value,
  rate, cgst, sgst, igst, and optionally invoice_total (same value on every
  line of an invoice).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date

from .gstin import STATE_CODES, state_of, validate_gstin
from .rates import check_hsn, check_invoice_no, check_rate, financial_year

REQUIRED = ["invoice_no", "invoice_date", "supplier_gstin", "place_of_supply",
            "hsn", "taxable_value", "rate", "cgst", "sgst", "igst"]


@dataclass(frozen=True)
class Issue:
    invoice_no: str
    line: int          # 1-based row number in the input, 0 for invoice-level
    code: str
    severity: str      # "error" blocks filing, "warning" needs a look
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


def _num(v) -> float | None:
    if v is None:
        return None
    s = str(v).strip().replace(",", "")
    if s == "" or s.lower() == "nan":
        return 0.0 if s == "" else None
    try:
        return float(s)
    except ValueError:
        return None


def _date(v) -> date | None:
    try:
        return date.fromisoformat(str(v).strip()[:10])
    except ValueError:
        return None


def _blank(v) -> bool:
    return v is None or str(v).strip() == "" or str(v).strip().lower() == "nan"


def validate_rows(rows: list[dict], *, today: date | None = None,
                  tolerance: float = 1.0, min_hsn_digits: int = 4) -> list[Issue]:
    """Validate invoice lines and return every issue found.

    tolerance is the rupee difference allowed for rounding on tax amounts and
    totals (invoice totals are commonly rounded to the nearest rupee).
    """
    today = today or date.today()
    issues: list[Issue] = []
    by_invoice: dict[tuple, list[tuple[int, dict]]] = defaultdict(list)

    def add(inv, line, code, sev, msg):
        issues.append(Issue(str(inv), line, code, sev, msg))

    if rows:
        missing = [c for c in REQUIRED if c not in rows[0]]
        if missing:
            add("", 0, "MISSING_COLUMNS", "error", "missing columns: " + ", ".join(missing))
            return issues

    for i, row in enumerate(rows, start=1):
        inv = str(row.get("invoice_no") or "").strip()
        if (msg := check_invoice_no(inv)):
            add(inv, i, "INVOICE_NO", "error", msg)

        d = _date(row.get("invoice_date"))
        if d is None:
            add(inv, i, "DATE", "error", f"bad invoice date {row.get('invoice_date')!r}")
        elif d > today:
            add(inv, i, "FUTURE_DATE", "error", f"invoice dated {d} is in the future")

        sup = str(row.get("supplier_gstin") or "").strip().upper()
        for p in validate_gstin(sup):
            add(inv, i, "SUPPLIER_GSTIN", "error", f"supplier GSTIN {sup or '-'}: {p}")

        buyer = row.get("buyer_gstin")
        if not _blank(buyer):
            b = str(buyer).strip().upper()
            for p in validate_gstin(b):
                add(inv, i, "BUYER_GSTIN", "error", f"buyer GSTIN {b}: {p}")
            if b == sup:
                add(inv, i, "SELF_INVOICE", "warning", "buyer and supplier GSTIN are the same")

        pos = str(row.get("place_of_supply") or "").strip().zfill(2)
        if pos not in STATE_CODES:
            add(inv, i, "PLACE_OF_SUPPLY", "error", f"unknown place of supply {pos}")

        if (hsn := check_hsn(row.get("hsn"), min_hsn_digits)):
            add(inv, i, "HSN", *hsn)

        taxable, rate = _num(row.get("taxable_value")), _num(row.get("rate"))
        cgst, sgst, igst = (_num(row.get(k)) for k in ("cgst", "sgst", "igst"))
        if None in (taxable, rate, cgst, sgst, igst):
            add(inv, i, "NOT_NUMERIC", "error", "taxable value, rate or tax amount is not a number")
        else:
            if taxable < 0:
                add(inv, i, "NEGATIVE", "error", "negative taxable value (use a credit note)")
            if d is not None and (rc := check_rate(rate, d)):
                add(inv, i, "RATE", *rc)
            expected = taxable * rate / 100
            intra = sup[:2] == pos
            if intra:
                if igst > tolerance:
                    add(inv, i, "WRONG_TAX_TYPE", "error",
                        f"intra-state supply (state {pos}) charged IGST {igst:.2f}; expected CGST+SGST")
                elif abs(cgst - expected / 2) > tolerance or abs(sgst - expected / 2) > tolerance:
                    add(inv, i, "TAX_MATH", "error",
                        f"CGST {cgst:.2f} + SGST {sgst:.2f} should each be {expected / 2:.2f} "
                        f"({rate:g}% of {taxable:.2f})")
            else:
                if cgst > tolerance or sgst > tolerance:
                    add(inv, i, "WRONG_TAX_TYPE", "error",
                        f"inter-state supply ({sup[:2]} to {pos}) charged CGST/SGST; expected IGST")
                elif abs(igst - expected) > tolerance:
                    add(inv, i, "TAX_MATH", "error",
                        f"IGST {igst:.2f} should be {expected:.2f} ({rate:g}% of {taxable:.2f})")

        if inv and d is not None:
            by_invoice[(sup, financial_year(d), inv)].append((i, row))

    issues.extend(_invoice_level(by_invoice, tolerance))
    return issues


def _invoice_level(groups, tolerance) -> list[Issue]:
    out: list[Issue] = []
    seen_case: dict[tuple, str] = {}
    for (sup, fy, inv), lines in groups.items():
        dates = {str(r.get("invoice_date"))[:10] for _, r in lines}
        if len(dates) > 1:
            out.append(Issue(inv, 0, "DUPLICATE_INVOICE_NO", "error",
                             f"invoice number used on {len(dates)} different dates in FY {fy}: "
                             + ", ".join(sorted(dates))))
            continue  # two separate invoices share a number; totals can't be compared
        buyers = {str(r.get("buyer_gstin") or "").strip().upper() for _, r in lines}
        if len(buyers) > 1:
            out.append(Issue(inv, 0, "MIXED_BUYERS", "error",
                             "lines of one invoice name different buyers"))
        key = (sup, fy, inv.upper())
        if key in seen_case and seen_case[key] != inv:
            out.append(Issue(inv, 0, "DUPLICATE_INVOICE_NO", "warning",
                             f"differs from {seen_case[key]} only by letter case"))
        seen_case.setdefault(key, inv)

        totals = {_num(r.get("invoice_total")) for _, r in lines
                  if not _blank(r.get("invoice_total"))}
        if totals:
            if len(totals) > 1:
                out.append(Issue(inv, 0, "TOTAL", "error", "invoice_total differs between lines"))
                continue
            stated = totals.pop()
            computed = 0.0
            for _, r in lines:
                vals = [_num(r.get(k)) for k in ("taxable_value", "cgst", "sgst", "igst")]
                if None in vals or stated is None:
                    computed = None
                    break
                computed += sum(vals)
            if computed is not None and abs(stated - computed) > tolerance:
                out.append(Issue(inv, 0, "TOTAL", "error",
                                 f"invoice_total {stated:.2f} but lines add up to {computed:.2f}"))
    return out


def summarize(rows: list[dict], issues: list[Issue]) -> dict:
    invoices = {str(r.get("invoice_no") or "").strip() for r in rows}
    bad = {x.invoice_no for x in issues if x.severity == "error"}
    by_code: dict[str, int] = defaultdict(int)
    for x in issues:
        by_code[x.code] += 1
    return {
        "lines": len(rows),
        "invoices": len(invoices),
        "invoices_with_errors": len(bad),
        "errors": sum(x.severity == "error" for x in issues),
        "warnings": sum(x.severity == "warning" for x in issues),
        "by_code": dict(sorted(by_code.items(), key=lambda kv: (-kv[1], kv[0]))),
    }
