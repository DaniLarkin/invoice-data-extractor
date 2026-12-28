# 🧾 Invoice Data Extractor: PDF invoices to Excel, automatically

Reads supplier invoices in PDF, extracts the key fields and line items, **validates the math**, and exports an
Excel workbook ready for accounting. Invoices with problems are flagged for review instead of silently exported.

![CI](../../actions/workflows/ci.yml/badge.svg)

![Demo](docs/demo.gif)

*Demo of the project running. Full-quality video: [docs/demo.mp4](docs/demo.mp4)*

Replaces hours of manual data entry: invoice number, dates, totals, tax and every line item, from any number of PDFs.

## Demo

```bash
pip install -r requirements.txt
python -m extractor samples -o invoices.xlsx
```

```
OK     acme_A-1001.pdf            ACME Office Supplies Ltd.   A-1001       2026-12-05  555.50
OK     acme_A-1002.pdf            ACME Office Supplies Ltd.   A-1002       2026-12-18  2750.00
REVIEW acme_A-1003.pdf            ACME Office Supplies Ltd.   A-1003       2026-12-20  300.00
         ⚠ Total 300.00 != lines 240.00 + tax 24.00
OK     globex_GX-2026-077.pdf     Globex IT Services          GX-2026-077  2026-12-01  1820.00
OK     globex_GX-2026-078.pdf     Globex IT Services          GX-2026-078  2026-12-15  1500.00

5 invoices, 1 to review -> invoices.xlsx
```

`samples/` has 5 fictional invoices from two suppliers with **different layouts and date formats**
(regenerate them with `python scripts/make_samples.py`). One of them has a wrong total on purpose.

## The Excel output

| Sheet | Content |
|---|---|
| **Invoices** | one row per invoice, with status `OK` / `REVIEW` (review rows highlighted) |
| **Line items** | every product/service line from every invoice |
| **Issues** | what is wrong with each flagged invoice |

Headers are styled, columns sized, money formatted, filters and frozen headers enabled.

## Validation rules

- Required fields: invoice number, issue date, total
- Each line: quantity × unit price = amount
- Sum of lines = subtotal; lines + tax = total
- Due date not before issue date
- Unknown supplier layout → flagged (never guessed)
- Dates always exported as ISO (`2026-12-05`), whatever format the supplier uses; money uses `Decimal`

## Adding a new supplier

Each layout is a small template of regex rules in `extractor/parse.py`:

```python
"Initech": {
    "detect": r"INITECH",
    "number": r"Bill number:\s*(\S+)",
    "issue_date": (r"Date:\s*(\d{2}\.\d{2}\.\d{4})", "%d.%m.%Y"),
    "total": r"Grand total:\s*€\s*([\d,]+\.\d{2})",
},
```

For scanned (image) invoices, add an OCR step (e.g. Tesseract) before parsing. The validation and export stay the same.

## Tests

```bash
pytest -q
```

10 tests cover both layouts, date normalization, thousands separators, line items, every validation rule,
unknown layouts and the Excel output. They run on GitHub Actions on every push.

## Stack

Python · pdfplumber · openpyxl · reportlab (sample generation) · pytest · GitHub Actions

---
Built by **Danielli Larkin**: QA & AI Engineer focused on automation and data quality.
