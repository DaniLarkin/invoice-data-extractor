"""Generates sample invoice PDFs from two fictional suppliers with different layouts.

Usage: python scripts/make_samples.py   (writes to samples/)
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(__file__).resolve().parents[1] / "samples"
styles = getSampleStyleSheet()


def table(rows):
    t = Table(rows, colWidths=[220, 60, 90, 90])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)]))
    return t


def acme(number, date, due, items, tax_rate=0.10, wrong_total=None):
    """Layout A: 'Invoice No:' / 'Date:' / 'Due date:' with dd/mm/yyyy dates."""
    rows = [["Description", "Qty", "Unit price", "Amount"]]
    subtotal = 0
    for desc, qty, price in items:
        rows.append([desc, str(qty), f"{price:,.2f}", f"{qty * price:,.2f}"])
        subtotal += qty * price
    tax = round(subtotal * tax_rate, 2)
    total = wrong_total if wrong_total is not None else subtotal + tax
    story = [Paragraph("ACME Office Supplies Ltd.", styles["Title"]),
             Paragraph(f"Invoice No: {number}", styles["Normal"]),
             Paragraph(f"Date: {date}", styles["Normal"]),
             Paragraph(f"Due date: {due}", styles["Normal"]),
             Paragraph("Bill to: Northwind Labs", styles["Normal"]), Spacer(1, 12), table(rows), Spacer(1, 12),
             Paragraph(f"Subtotal: {subtotal:,.2f}", styles["Normal"]),
             Paragraph(f"Tax (10%): {tax:,.2f}", styles["Normal"]),
             Paragraph(f"Total: USD {total:,.2f}", styles["Heading2"])]
    SimpleDocTemplate(str(OUT / f"acme_{number}.pdf"), pagesize=A4).build(story)


def globex(number, issued, due, items):
    """Layout B: 'INVOICE #' / 'Issued' / 'Payment due' with ISO dates, no tax, 'Amount due'."""
    rows = [["Item", "Hours", "Rate", "Line total"]]
    total = 0
    for desc, qty, price in items:
        rows.append([desc, str(qty), f"{price:,.2f}", f"{qty * price:,.2f}"])
        total += qty * price
    story = [Paragraph("GLOBEX IT SERVICES", styles["Title"]),
             Paragraph(f"INVOICE # {number}", styles["Heading2"]),
             Paragraph(f"Issued {issued} | Payment due {due}", styles["Normal"]), Spacer(1, 12), table(rows),
             Spacer(1, 12), Paragraph(f"Amount due: ${total:,.2f}", styles["Heading2"])]
    SimpleDocTemplate(str(OUT / f"globex_{number}.pdf"), pagesize=A4).build(story)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    acme("A-1001", "05/12/2026", "05/01/2027", [("Printer paper A4 (box)", 10, 32.50), ("Ink cartridge black", 4, 45.00)])
    acme("A-1002", "18/12/2026", "17/01/2027", [("Ergonomic chair", 2, 1250.00)])
    acme("A-1003", "20/12/2026", "19/01/2027", [("Desk lamp", 3, 80.00)], wrong_total=300.00)  # total is wrong on purpose
    globex("GX-2026-077", "2026-12-01", "2026-12-31", [("Cloud migration", 12, 95.00), ("QA automation setup", 8, 85.00)])
    globex("GX-2026-078", "2026-12-15", "2027-01-14", [("Monthly support", 1, 1500.00)])
    print(f"Sample invoices written to {OUT}")
