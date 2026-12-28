"""Usage: python -m extractor samples/ -o invoices.xlsx"""
import argparse
from pathlib import Path

from .export import to_excel
from .parse import extract


def main():
    parser = argparse.ArgumentParser(description="Extract invoice data from PDFs into Excel")
    parser.add_argument("folder", nargs="?", default="samples")
    parser.add_argument("-o", "--output", default="invoices.xlsx")
    args = parser.parse_args()

    invoices = [extract(p) for p in sorted(Path(args.folder).glob("*.pdf"))]
    for inv in invoices:
        status = "OK    " if inv.ok else "REVIEW"
        print(f"{status} {inv.file:<26} {inv.supplier:<27} {inv.number:<12} {inv.issue_date}  {inv.total}")
        for issue in inv.issues:
            print(f"         ⚠ {issue}")
    print(f"\n{len(invoices)} invoices, {sum(not i.ok for i in invoices)} to review -> {to_excel(invoices, args.output)}")


if __name__ == "__main__":
    main()
