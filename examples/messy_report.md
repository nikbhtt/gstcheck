# GST invoice check: messy_invoices.csv

**Result: FAIL.** 8 lines across 7 invoices; 10 errors and 1 warnings; 6 invoices need fixing before filing.

| Check | Count |
|---|---|
| HSN | 2 |
| TOTAL | 2 |
| WRONG_TAX_TYPE | 2 |
| BUYER_GSTIN | 1 |
| DUPLICATE_INVOICE_NO | 1 |
| INVOICE_NO | 1 |
| RATE | 1 |
| TAX_MATH | 1 |

## Issues

| Invoice | Line | Severity | Check | Detail |
|---|---|---|---|---|
| INV/25-26/101 | invoice | error | DUPLICATE_INVOICE_NO | invoice number used on 2 different dates in FY 2025-26: 2025-11-02, 2025-12-01 |
| INV/25-26/101 | 1 | error | WRONG_TAX_TYPE | intra-state supply (state 27) charged IGST 9000.00; expected CGST+SGST |
| INV/25-26/102 | 2 | error | WRONG_TAX_TYPE | inter-state supply (27 to 29) charged CGST/SGST; expected IGST |
| INV/25-26/103 | 3 | error | BUYER_GSTIN | buyer GSTIN 27PQRST5678K1ZA: check digit mismatch |
| INV/25-26/103 | 3 | error | RATE | 12% is not a GST slab on/after 22 Sep 2025 |
| INV/25-26/104 | invoice | error | TOTAL | invoice_total 4720.00 but lines add up to 4700.00 |
| INV/25-26/104 | 4 | error | HSN | HSN/SAC 12 has 2 digits, expected 4, 6 or 8 |
| INV/25-26/104 | 4 | error | TAX_MATH | IGST 700.00 should be 720.00 (18% of 4000.00) |
| INV/25-26/106 | invoice | error | TOTAL | invoice_total 36000.00 but lines add up to 35400.00 |
| INVOICE-NUMBER-TOO-LONG-2025 | 7 | error | INVOICE_NO | invoice number must be 1-16 characters of letters, digits, '-' or '/' |
| INV/25-26/105 | 5 | warning | HSN | SAC 9983 should have 6 digits |
