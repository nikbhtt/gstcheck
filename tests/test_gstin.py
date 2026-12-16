import pytest

from gstcheck.gstin import gstin_checksum, validate_gstin


def test_known_public_example_passes():
    # 27AAPFU0939F1ZV is the sample GSTIN widely used in GST documentation.
    assert gstin_checksum("27AAPFU0939F1Z") == "V"
    assert validate_gstin("27AAPFU0939F1ZV") == []
    assert validate_gstin(" 27aapfu0939f1zv ") == []


def test_single_character_typo_is_caught():
    good = "27AAPFU0939F1ZV"
    for pos in range(14):
        ch = good[pos]
        pool = "0123456789" if ch.isdigit() else "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        repl = pool[(pool.index(ch) + 1) % len(pool)]  # same character class, so the shape stays valid
        bad = good[:pos] + repl + good[pos + 1:]
        problems = validate_gstin(bad)
        assert problems, f"typo at {pos} not caught: {bad}"


@pytest.mark.parametrize("value,expected", [
    ("", "missing"),
    (None, "missing"),
    ("27AAPFU0939F1Z", "length 14"),
    ("27AAPFU0939F1XV", "format"),       # 14th char must be Z
    ("2AAAPFU0939F1ZV", "format"),
    ("28AAPFU0939F1ZV", "check digit"),  # valid shape, wrong state for this check digit
    ("25AAPFU0939F1ZV", "unknown state code 25"),  # 25 merged into 26 in 2020
])
def test_bad_gstins(value, expected):
    assert any(expected in p for p in validate_gstin(value))


def test_checksum_rejects_bad_input():
    with pytest.raises(ValueError):
        gstin_checksum("27AAPFU0939F1")
    with pytest.raises(ValueError):
        gstin_checksum("27AAPFU0939F1#")
