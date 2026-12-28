"""Writes the extracted invoices to an Excel workbook ready for accounting."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .parse import Invoice

HEADER = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="305496")
ISSUE_FILL = PatternFill("solid", fgColor="F8CBAD")


def _sheet(wb, title, headers, rows, highlight=None):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for cell in ws[1]:
        cell.font, cell.fill = HEADER, HEADER_FILL
    for row in rows:
        ws.append(row)
        if highlight and highlight(row):
            for cell in ws[ws.max_row]:
                cell.fill = ISSUE_FILL
    for i, header in enumerate(headers, 1):
        width = max(len(str(header)), *(len(str(r[i - 1])) for r in rows)) if rows else len(header)
        ws.column_dimensions[get_column_letter(i)].width = min(width + 2, 60)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def to_excel(invoices: list[Invoice], path: str | Path) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    _sheet(wb, "Invoices",
           ["File", "Supplier", "Invoice #", "Issue date", "Due date", "Subtotal", "Tax", "Total", "Status"],
           [[i.file, i.supplier, i.number, i.issue_date, i.due_date,
             float(i.subtotal) if i.subtotal is not None else None, float(i.tax),
             float(i.total) if i.total is not None else None, "OK" if i.ok else "REVIEW"] for i in invoices],
           highlight=lambda r: r[-1] == "REVIEW")
    _sheet(wb, "Line items", ["Invoice #", "Description", "Quantity", "Unit price", "Amount"],
           [[i.number, it.description, float(it.quantity), float(it.unit_price), float(it.amount)]
            for i in invoices for it in i.items])
    _sheet(wb, "Issues", ["File", "Invoice #", "Issue"],
           [[i.file, i.number, issue] for i in invoices for issue in i.issues])
    for ws in wb.worksheets:
        for col in ("F", "G", "H") if ws.title == "Invoices" else ("D", "E") if ws.title == "Line items" else ():
            for cell in ws[col][1:]:
                cell.number_format = "#,##0.00"
    path = Path(path)
    wb.save(path)
    return path
