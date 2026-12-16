# gstcheck: catch GST invoice errors before you file

Small businesses and their accountants in India lose hours every month to the same invoice mistakes: a mistyped GSTIN, CGST and SGST charged on an inter-state sale, a tax amount that doesn't match the rate, an old 12% rate used after the September 2025 slab change, or the same invoice number used twice in a year. These errors show up later as GSTR-1 rejections, mismatches in the buyer's GSTR-2B, and lost input tax credit.

`gstcheck` reads your invoice lines from CSV or Excel and lists every problem before the data goes into a return or an e-invoice upload. It has no runtime dependencies, so it runs in CI, on a laptop, or inside a bigger pipeline.

## What it checks

| Check | What it catches |
|---|---|
| `SUPPLIER_GSTIN`, `BUYER_GSTIN` | Wrong length or shape, unknown state code, and a **check-digit mismatch** (the 15th character is a base-36 checksum, so a single typo is caught) |
| `PLACE_OF_SUPPLY` | State code that doesn't exist |
| `WRONG_TAX_TYPE` | CGST+SGST on an inter-state supply, or IGST on an intra-state one (supplier state vs place of supply) |
| `TAX_MATH` | Tax amount that isn't `rate × taxable value` (split in half for CGST/SGST), with a rupee rounding tolerance |
| `RATE` | Rate that wasn't a GST slab on the invoice date. Slabs change on 22 Sep 2025: 12% is an error after that date, 40% is an error before it, and 28% after it is a warning (tobacco with cess only) |
| `HSN` | Missing or malformed HSN/SAC; SAC that isn't 6 digits; fewer digits than your turnover band needs (`--min-hsn-digits 6`) |
| `INVOICE_NO` | Empty, longer than 16 characters, or using characters other than letters, digits, `-` and `/` |
| `DUPLICATE_INVOICE_NO` | Same number on different dates in one financial year (error), or differing only by letter case (warning). The series may restart in a new FY |
| `TOTAL`, `MIXED_BUYERS` | Stated invoice total not equal to the sum of its lines; lines of one invoice naming different buyers |
| `FUTURE_DATE`, `DATE`, `NEGATIVE`, `NOT_NUMERIC` | Basic data hygiene. A negative value should be a credit note instead |

## Quick start

```bash
pip install -e ".[dev]"          # add ".[excel]" to read .xlsx files
gstcheck examples/messy_invoices.csv --as-of 2026-01-01
gstcheck invoices.xlsx --format csv --out issues.csv     # for a fix-list in Excel
gstcheck invoices.csv --format json --strict             # fail CI on warnings too
gstcheck --checksum 27AAPFU0939F1Z                       # prints 27AAPFU0939F1ZV
```

Exit codes: `0` no errors, `1` errors found (or warnings with `--strict`), `2` the input couldn't be read.

The sample [`examples/messy_invoices.csv`](examples/messy_invoices.csv) has 8 lines with planted mistakes. The tool finds 10 errors and 1 warning; see [`examples/messy_report.md`](examples/messy_report.md). The clean sample passes.

### Input format

One row per invoice line:

`invoice_no, invoice_date (YYYY-MM-DD), supplier_gstin, buyer_gstin (blank for B2C), place_of_supply (2-digit state code), hsn, taxable_value, rate, cgst, sgst, igst` and, optionally, `invoice_total` (repeated on each line of the invoice). Extra columns such as `description` are ignored.

### As a library

```python
from gstcheck import validate_rows, validate_gstin
issues = validate_rows(rows, tolerance=1.0, min_hsn_digits=6)
validate_gstin("27AAPFU0939F1ZV")   # [] means valid
```

## Design choices

- **Errors vs warnings.** Errors are things a return or the buyer's 2B will reject. Warnings, such as a 4-digit SAC or a case-only duplicate, need a human look but may be fine. `--strict` turns warnings into failures for teams that want a clean file.
- **Rates depend on the date.** Invoices from before 22 Sep 2025 are checked against the old slabs, so historical data and amendments don't raise false alarms.
- **Tolerance in rupees, not percent.** Invoice totals are usually rounded to the nearest rupee, so the default allowed difference is ₹1 (`--tolerance`).
- **No network calls.** A GSTIN can be valid in shape and checksum but cancelled. Checking whether it is active needs the GST portal API through a GSP, which is out of scope. This tool catches the errors you can find offline, before upload.
- **Zero dependencies.** It uses the standard library only (pandas is optional, for Excel), so it can drop into any accounting export pipeline.

## Tests

```bash
pytest -q   # 22 test functions, 28 cases
```

The tests cover the checksum against the public sample GSTIN, every single-character typo in it, the slab change at 22 Sep 2025, intra- vs inter-state tax type, rounding tolerance, duplicate numbers across financial years, invoice totals over several lines, and the CLI exit codes and formats. CI runs them on Python 3.10 and 3.12, then runs the CLI on both sample files.

All data in this repo is synthetic. The GSTINs in the samples are made up and only built to have valid check digits.

## License

MIT
