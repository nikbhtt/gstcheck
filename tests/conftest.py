import pytest

from gstcheck.gstin import gstin_checksum


def make_gstin(first14: str) -> str:
    return first14 + gstin_checksum(first14)


SUP = make_gstin("27ABCDE1234F1Z")   # synthetic Maharashtra supplier
B_MH = make_gstin("27PQRST5678K1Z")  # synthetic Maharashtra buyer
B_KA = make_gstin("29LMNOP4321Q1Z")  # synthetic Karnataka buyer


@pytest.fixture
def row():
    def _row(**kw):
        base = {
            "invoice_no": "INV/25-26/001", "invoice_date": "2025-10-04",
            "supplier_gstin": SUP, "buyer_gstin": B_MH, "place_of_supply": "27",
            "hsn": "84713010", "taxable_value": "50000", "rate": "18",
            "cgst": "4500", "sgst": "4500", "igst": "0", "invoice_total": "59000",
        }
        base.update(kw)
        return base
    return _row
