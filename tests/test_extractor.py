from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import load_workbook

from extractor.export import to_excel
from extractor.parse import Invoice, LineItem, extract, validate

SAMPLES = Path("samples")


def test_acme_layout_fields():
    inv = extract(SAMPLES / "acme_A-1001.pdf")
    assert (inv.supplier, inv.number) == ("ACME Office Supplies Ltd.", "A-1001")
    assert (inv.issue_date, inv.due_date) == ("2026-12-05", "2027-01-05")  # dd/mm/yyyy -> ISO
    assert (inv.subtotal, inv.tax, inv.total) == (Decimal("505.00"), Decimal("50.50"), Decimal("555.50"))
    assert inv.ok


def test_acme_line_items():
    items = extract(SAMPLES / "acme_A-1001.pdf").items
    assert [(i.description, i.quantity, i.amount) for i in items] == [
        ("Printer paper A4 (box)", Decimal("10"), Decimal("325.00")),
        ("Ink cartridge black", Decimal("4"), Decimal("180.00")),
    ]


def test_thousands_separator_is_parsed():
    inv = extract(SAMPLES / "acme_A-1002.pdf")
    assert inv.items[0].unit_price == Decimal("1250.00") and inv.total == Decimal("2750.00")


def test_globex_layout_with_iso_dates_and_no_tax():
    inv = extract(SAMPLES / "globex_GX-2026-077.pdf")
    assert (inv.supplier, inv.number, inv.issue_date, inv.due_date) == (
        "Globex IT Services", "GX-2026-077", "2026-12-01", "2026-12-31")
    assert inv.total == Decimal("1820.00") and inv.tax == 0 and inv.ok


def test_wrong_total_is_flagged_for_review():
    inv = extract(SAMPLES / "acme_A-1003.pdf")
    assert not inv.ok
    assert any("Total 300.00" in issue for issue in inv.issues)


def test_unknown_layout_is_flagged(tmp_path):
    from reportlab.pdfgen import canvas
    pdf = tmp_path / "other.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(100, 750, "Some Other Company - Bill 55")
    c.save()
    inv = extract(pdf)
    assert not inv.ok and "Unknown supplier" in inv.issues[0]


@pytest.mark.parametrize("mutate, expected", [
    (lambda i: setattr(i, "number", ""), "Missing number"),
    (lambda i: setattr(i, "due_date", "2026-11-01"), "Due date is before issue date"),
    (lambda i: i.items.append(LineItem("Bad line", Decimal("2"), Decimal("10"), Decimal("25"))), "Bad line"),
])
def test_validation_rules(mutate, expected):
    inv = Invoice("x.pdf", "S", "N-1", "2026-12-01", "2026-12-31", None, Decimal("0"), Decimal("20"),
                  [LineItem("Item", Decimal("2"), Decimal("10"), Decimal("20"))])
    mutate(inv)
    validate(inv)
    assert any(expected in issue for issue in inv.issues)


def test_excel_export(tmp_path):
    invoices = [extract(p) for p in sorted(SAMPLES.glob("*.pdf"))]
    wb = load_workbook(to_excel(invoices, tmp_path / "out.xlsx"))
    assert wb.sheetnames == ["Invoices", "Line items", "Issues"]
    rows = list(wb["Invoices"].iter_rows(min_row=2, values_only=True))
    assert len(rows) == 5
    assert {r[2]: r[-1] for r in rows}["A-1003"] == "REVIEW"
    assert wb["Line items"].max_row - 1 == sum(len(i.items) for i in invoices)
    assert wb["Issues"].max_row == 2  # header + the one wrong invoice
