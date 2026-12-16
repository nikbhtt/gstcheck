from datetime import date

from gstcheck.validate import summarize, validate_rows

from conftest import B_KA, SUP

TODAY = date(2026, 1, 1)


def codes(rows, **kw):
    kw.setdefault("today", TODAY)
    return sorted(x.code for x in validate_rows(rows, **kw))


def test_clean_intra_and_inter_state_invoices_pass(row):
    rows = [
        row(),
        row(invoice_no="INV/25-26/002", buyer_gstin=B_KA, place_of_supply="29",
            cgst="0", sgst="0", igst="9000"),
        row(invoice_no="INV/25-26/003", buyer_gstin="", invoice_total="59000.4"),
    ]
    assert codes(rows) == []


def test_wrong_tax_type_both_directions(row):
    intra_with_igst = row(cgst="0", sgst="0", igst="9000")
    inter_with_cgst = row(invoice_no="X2", buyer_gstin=B_KA, place_of_supply="29")
    assert codes([intra_with_igst, inter_with_cgst]) == ["WRONG_TAX_TYPE", "WRONG_TAX_TYPE"]


def test_tax_math_and_total_mismatch(row):
    issues = validate_rows([row(cgst="4000", invoice_total="59000")], today=TODAY)
    got = {x.code: x for x in issues}
    assert set(got) == {"TAX_MATH", "TOTAL"}
    assert "should each be 4500.00" in got["TAX_MATH"].message
    assert got["TOTAL"].line == 0


def test_rounding_within_tolerance_is_accepted(row):
    assert codes([row(taxable_value="999.99", cgst="90", sgst="90", invoice_total="1180")]) == []
    assert codes([row(cgst="4498", sgst="4502", invoice_total="59000")], tolerance=1) == ["TAX_MATH"]


def test_duplicate_invoice_number_in_same_financial_year(row):
    a = row()
    b = row(invoice_date="2025-12-01")
    c = row(invoice_date="2026-05-01")  # next FY may reuse the series
    got = codes([a, b, c], today=date(2026, 6, 1))
    assert got == ["DUPLICATE_INVOICE_NO"]


def test_case_only_duplicate_is_a_warning(row):
    issues = validate_rows([row(), row(invoice_no="inv/25-26/001")], today=TODAY)
    assert [(x.code, x.severity) for x in issues] == [("DUPLICATE_INVOICE_NO", "warning")]


def test_lines_of_one_invoice_add_up(row):
    l1 = row(invoice_total="62540")
    l2 = row(hsn="39269099", taxable_value="3000", cgst="270", sgst="270", invoice_total="62540")
    assert codes([l1, l2]) == []
    l2bad = dict(l2, buyer_gstin=B_KA)
    assert "MIXED_BUYERS" in codes([l1, l2bad])


def test_future_date_bad_gstin_and_place_of_supply(row):
    r = row(invoice_date="2026-02-01", buyer_gstin=SUP[:-1] + "0" if SUP[-1] != "0" else SUP[:-1] + "1",
            place_of_supply="45")
    got = codes([r])
    assert {"FUTURE_DATE", "BUYER_GSTIN", "PLACE_OF_SUPPLY"} <= set(got)


def test_non_numeric_negative_and_missing_columns(row):
    assert "NOT_NUMERIC" in codes([row(cgst="four")])
    assert "NEGATIVE" in codes([row(taxable_value="-10", cgst="-0.9", sgst="-0.9", invoice_total="")])
    bad = row()
    del bad["igst"]
    issues = validate_rows([bad], today=TODAY)
    assert issues[0].code == "MISSING_COLUMNS" and "igst" in issues[0].message


def test_summary_counts(row):
    rows = [row(), row(invoice_no="B2", hsn="9983", invoice_total="59000"),
            row(invoice_no="C3", rate="12", cgst="3000", sgst="3000", invoice_total="56000")]
    issues = validate_rows(rows, today=TODAY)
    s = summarize(rows, issues)
    assert (s["lines"], s["invoices"], s["errors"], s["warnings"]) == (3, 3, 1, 1)
    assert s["invoices_with_errors"] == 1
