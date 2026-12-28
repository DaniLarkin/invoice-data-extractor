"""Extracts structured data from invoice PDFs.

Each supplier layout is a small set of regex rules (a "template"). Adding a new supplier = adding a template.
Values are validated (line items vs. totals) so bad data is flagged instead of silently exported.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pdfplumber


@dataclass
class LineItem:
    description: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal


@dataclass
class Invoice:
    file: str
    supplier: str = ""
    number: str = ""
    issue_date: str = ""
    due_date: str = ""
    subtotal: Decimal | None = None
    tax: Decimal = Decimal("0")
    total: Decimal | None = None
    items: list[LineItem] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues


TEMPLATES = {
    "ACME Office Supplies Ltd.": {
        "detect": r"ACME Office Supplies",
        "number": r"Invoice No:\s*(\S+)",
        "issue_date": (r"\bDate:\s*(\d{2}/\d{2}/\d{4})", "%d/%m/%Y"),
        "due_date": (r"Due date:\s*(\d{2}/\d{2}/\d{4})", "%d/%m/%Y"),
        "subtotal": r"Subtotal:\s*([\d,]+\.\d{2})",
        "tax": r"Tax \(\d+%\):\s*([\d,]+\.\d{2})",
        "total": r"Total:\s*USD\s*([\d,]+\.\d{2})",
    },
    "Globex IT Services": {
        "detect": r"GLOBEX IT SERVICES",
        "number": r"INVOICE #\s*(\S+)",
        "issue_date": (r"Issued\s+(\d{4}-\d{2}-\d{2})", "%Y-%m-%d"),
        "due_date": (r"Payment due\s+(\d{4}-\d{2}-\d{2})", "%Y-%m-%d"),
        "total": r"Amount due:\s*\$([\d,]+\.\d{2})",
    },
}


def money(text: str) -> Decimal:
    return Decimal(text.replace(",", ""))


def find(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text)
    return m.group(1) if m else None


def extract(path: str | Path) -> Invoice:
    path = Path(path)
    invoice = Invoice(file=path.name)
    with pdfplumber.open(path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        tables = [t for page in pdf.pages for t in page.extract_tables()]

    supplier, tpl = next(((name, t) for name, t in TEMPLATES.items() if re.search(t["detect"], text)), (None, None))
    if tpl is None:
        invoice.issues.append("Unknown supplier layout: add a template")
        return invoice
    invoice.supplier = supplier
    invoice.number = find(tpl["number"], text) or ""

    for name in ("issue_date", "due_date"):
        pattern, fmt = tpl[name]
        raw = find(pattern, text)
        if raw:
            setattr(invoice, name, datetime.strptime(raw, fmt).date().isoformat())  # always ISO in the output
    for name in ("subtotal", "tax", "total"):
        if name in tpl and (raw := find(tpl[name], text)):
            setattr(invoice, name, money(raw))

    for table in tables:
        for row in table[1:]:  # skip header row
            if len(row) == 4 and all(row):
                invoice.items.append(LineItem(row[0], money(row[1]), money(row[2]), money(row[3])))

    validate(invoice)
    return invoice


def validate(inv: Invoice) -> None:
    for field_name in ("number", "issue_date", "total"):
        if not getattr(inv, field_name):
            inv.issues.append(f"Missing {field_name}")
    if not inv.items:
        inv.issues.append("No line items found")
    for item in inv.items:
        if item.quantity * item.unit_price != item.amount:
            inv.issues.append(f"Line '{item.description}': {item.quantity} x {item.unit_price} != {item.amount}")
    items_sum = sum((i.amount for i in inv.items), Decimal("0"))
    if inv.subtotal is not None and items_sum != inv.subtotal:
        inv.issues.append(f"Subtotal {inv.subtotal} != sum of lines {items_sum}")
    if inv.total is not None and inv.items and items_sum + inv.tax != inv.total:
        inv.issues.append(f"Total {inv.total} != lines {items_sum} + tax {inv.tax}")
    if inv.issue_date and inv.due_date and inv.due_date < inv.issue_date:
        inv.issues.append("Due date is before issue date")
