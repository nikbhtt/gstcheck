"""GST rate slabs, HSN/SAC code shape and invoice number rules."""

from __future__ import annotations

import re
from datetime import date

# The GST Council's rate rationalisation took effect on 22 Sep 2025: most
# goods moved to 5% and 18%, the 12% slab went away and a 40% slab was added.
# 28% (plus cess) stayed for tobacco items until the compensation cess ends,
# so after the reform 28% is a warning to review, not a hard error.
REFORM_DATE = date(2025, 9, 22)
SLABS_BEFORE = {0.0, 0.1, 0.25, 1.5, 3.0, 5.0, 12.0, 18.0, 28.0}
SLABS_AFTER = {0.0, 0.1, 0.25, 1.5, 3.0, 5.0, 18.0, 40.0}
REVIEW_AFTER = {28.0}

_INVOICE_NO = re.compile(r"^[A-Za-z0-9/-]{1,16}$")


def valid_slabs(on: date) -> set[float]:
    return SLABS_AFTER if on >= REFORM_DATE else SLABS_BEFORE


def check_rate(rate: float, on: date) -> tuple[str, str] | None:
    """Return (severity, message) or None when the rate is a valid slab on that date."""
    r = round(rate, 2)
    if r in valid_slabs(on):
        return None
    if on >= REFORM_DATE and r in REVIEW_AFTER:
        return "warning", f"{rate:g}% after 22 Sep 2025 applies only to tobacco items with cess; check the item"
    era = "on/after" if on >= REFORM_DATE else "before"
    return "error", f"{rate:g}% is not a GST slab {era} 22 Sep 2025"


def check_hsn(code: str | None, min_digits: int = 4) -> tuple[str, str] | None:
    """Return (severity, message) or None.

    HSN (goods) is 4, 6 or 8 digits; SAC (services) is 6 digits starting 99.
    A malformed code is an error; a valid but too-short code is a warning.
    """
    if code is None or not str(code).strip():
        return "error", "missing HSN/SAC"
    c = str(code).strip()
    if c.endswith(".0"):
        c = c[:-2]
    if not c.isdigit():
        return "error", f"HSN/SAC {c!r} is not numeric"
    if len(c) not in (4, 6, 8):
        return "error", f"HSN/SAC {c} has {len(c)} digits, expected 4, 6 or 8"
    if c.startswith("99") and len(c) != 6:
        return "warning", f"SAC {c} should have 6 digits"
    if len(c) < min_digits:
        return "warning", f"HSN {c} has {len(c)} digits, at least {min_digits} required for this business"
    return None


def check_invoice_no(no: str | None) -> str | None:
    if no is None or not str(no).strip():
        return "missing invoice number"
    if not _INVOICE_NO.match(str(no).strip()):
        return "invoice number must be 1-16 characters of letters, digits, '-' or '/'"
    return None


def financial_year(d: date) -> str:
    start = d.year if d.month >= 4 else d.year - 1
    return f"{start}-{str(start + 1)[2:]}"
