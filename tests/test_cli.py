import json
from pathlib import Path

from gstcheck.cli import main

EX = Path(__file__).resolve().parent.parent / "examples"


def test_clean_file_exits_zero(capsys):
    assert main([str(EX / "clean_invoices.csv"), "--as-of", "2026-01-01"]) == 0
    assert "Result: PASS" in capsys.readouterr().out


def test_messy_file_fails_with_json_report(tmp_path):
    out = tmp_path / "r.json"
    assert main([str(EX / "messy_invoices.csv"), "--as-of", "2026-01-01",
                 "--format", "json", "--out", str(out)]) == 1
    data = json.loads(out.read_text())
    assert data["summary"]["errors"] == 10
    assert {"WRONG_TAX_TYPE", "TAX_MATH", "RATE", "DUPLICATE_INVOICE_NO"} <= set(data["summary"]["by_code"])


def test_strict_fails_on_warnings(tmp_path):
    f = tmp_path / "w.csv"
    src = (EX / "clean_invoices.csv").read_text().replace("998314", "9983")
    f.write_text(src)
    assert main([str(f), "--as-of", "2026-01-01"]) == 0
    assert main([str(f), "--as-of", "2026-01-01", "--strict"]) == 1


def test_bad_input_and_checksum_helper(tmp_path, capsys):
    assert main([str(tmp_path / "nope.csv")]) == 2
    f = tmp_path / "cols.csv"
    f.write_text("invoice_no,amount\nA1,10\n")
    assert main([str(f)]) == 2
    assert main(["--checksum", "27AAPFU0939F1Z"]) == 0
    assert capsys.readouterr().out.strip() == "27AAPFU0939F1ZV"


def test_csv_format(capsys):
    main([str(EX / "messy_invoices.csv"), "--as-of", "2026-01-01", "--format", "csv"])
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[0] == "invoice_no,line,severity,code,message"
    assert len(lines) == 12
