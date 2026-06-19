#!/usr/bin/env python3
"""
Filter downloaded CMS CSV chunk for oncology-relevant companies.
Saves only rows matching target pharma companies.
"""

import csv
import sys
from pathlib import Path

TARGETS = [
    "genentech", "roche", "hoffmann-la roche", "hoffmann",
    "merck", "bristol", "bms", "pfizer", "novartis",
    "astrazeneca", "janssen", "lilly", "eli lilly",
    "abbvie", "amgen", "gilead", "glaxo", "gsk", "sanofi",
    "takeda", "daiichi", "astellas", "seagen", "beigene",
    "regeneron", "incyte", "exelixis", "moderna", "bayer",
    "biogen", "ionis", "alkermes", "clovis", "blueprint",
    "deciphera", "karyopharm", "macrogenics", "mirati",
    "tesaro", "taiho", "guardant",
]

# Broader filter: check multiple manufacturer fields
def matches(row):
    """Check if row matches any target company in manufacturer fields."""
    if len(row) < 39:
        return False
    # Columns 36 and 38 are the manufacturer fields
    text = f"{row[36] or ''} {row[38] or ''}".lower()
    return any(t in text for t in TARGETS)


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else (
        str(Path(__file__).parent / "chunk_0_200mb.csv"))
    output_file = sys.argv[2] if len(sys.argv) > 2 else (
        str(Path(__file__).parent / "oncology_filtered.csv"))

    print(f"Filtering: {input_file} -> {output_file}")
    written = 0
    total = 0

    with open(input_file, newline="", encoding="utf-8", errors="replace") as fin:
        reader = csv.reader(fin)
        header = next(reader)

        with open(output_file, "w", newline="", encoding="utf-8") as fout:
            writer = csv.writer(fout)
            writer.writerow(header)

            for row in reader:
                total += 1
                if total % 50000 == 0:
                    print(f"  ... {total:,} scanned, {written:,} written")
                if matches(row):
                    writer.writerow(row)
                    written += 1

    print(f"\nDone: {total:,} rows scanned, {written:,} matching rows written ({written/total*100:.2f}%)")
    print(f"Output: {output_file}")


if __name__ == "__main__":
    main()
