from datetime import date

from gstcheck.rates import check_hsn, check_invoice_no, check_rate, financial_year


def test_rate_slabs_follow_the_sep_2025_reform():
    before, after = date(2025, 9, 21), date(2025, 9, 22)
    assert check_rate(12, before) is None
    assert check_rate(12, after)[0] == "error"
    assert check_rate(40, before)[0] == "error"
    assert check_rate(40, after) is None
    assert check_rate(28, after)[0] == "warning"   # tobacco with cess only
    assert check_rate(18, after) is None and check_rate(0.25, after) is None
    assert check_rate(17, after)[0] == "error"


def test_hsn_and_sac_shapes():
    assert check_hsn("84713010") is None
    assert check_hsn("998314") is None
    assert check_hsn("8471.0") is None            # Excel float artefact
    assert check_hsn("12")[0] == "error"
    assert check_hsn("84A1")[0] == "error"
    assert check_hsn("")[0] == "error"
    assert check_hsn("9983")[0] == "warning"      # SAC heading, not a full code
    assert check_hsn("8471", min_digits=6)[0] == "warning"


def test_invoice_number_and_financial_year():
    assert check_invoice_no("INV/25-26/001") is None
    assert check_invoice_no("A" * 17) is not None
    assert check_invoice_no("INV 001") is not None
    assert financial_year(date(2026, 3, 31)) == "2025-26"
    assert financial_year(date(2026, 4, 1)) == "2026-27"
