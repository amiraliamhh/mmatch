#!/usr/bin/env python3
"""
Build a normalized tax index from data/countries/tax.csv.

Input:
- data/countries/tax.csv (World Bank-style wide table by year)

Reference country set:
- data/countries/indexes/1-economic-opportunity.csv
- data/countries/indexes/2-cost-of-living.csv

Output:
- data/countries/indexes/10-tax-index.csv
  Columns: Country Code, Country Name, Score

Rules:
- Use only latest available tax value per country.
- Ignore non-country aggregate rows (e.g. AFE), by filtering to reference country codes.
- Since this indicator is already "% of GDP", use the latest raw value as Score
  (already in a 0..100-style range).
"""

import csv
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TAX_PATH = PROJECT_ROOT / "data" / "countries" / "tax.csv"
REFERENCE_PATHS = [
    PROJECT_ROOT / "data" / "countries" / "indexes" / "1-economic-opportunity.csv",
    PROJECT_ROOT / "data" / "countries" / "indexes" / "2-cost-of-living.csv",
]
OUTPUT_PATH = PROJECT_ROOT / "data" / "countries" / "indexes" / "10-tax-index.csv"


def load_base_countries(paths: list[Path]) -> dict[str, str]:
    """Load union of canonical countries from reference index CSVs: code -> name."""
    countries: dict[str, str] = {}
    for path in paths:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = (row.get("Country Code") or "").strip()
                name = (row.get("Country Name") or "").strip()
                if code and name:
                    countries.setdefault(code, name)
    return countries


def format_score(value: float) -> str:
    text = f"{value:.2f}"
    return text.rstrip("0").rstrip(".")


def parse_float(text: str) -> float | None:
    t = text.strip()
    if not t:
        return None
    try:
        return float(t)
    except ValueError:
        return None


def main() -> None:
    base_countries = load_base_countries(REFERENCE_PATHS)
    allowed_codes = set(base_countries.keys())

    latest_tax_by_code: dict[str, float] = {}

    with open(TAX_PATH, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        if len(header) < 5:
            raise ValueError("Unexpected tax.csv format")

        # Tax data starts at column 4 (year columns).
        year_cols = header[4:]

        for row in reader:
            if len(row) < 5:
                continue
            code = (row[1] or "").strip().strip('"')
            if code not in allowed_codes:
                continue

            # Latest available value: scan year columns from newest to oldest.
            latest_value = None
            for idx in range(len(year_cols) - 1, -1, -1):
                col = 4 + idx
                if col >= len(row):
                    continue
                v = parse_float(row[col])
                if v is not None:
                    latest_value = v
                    break

            if latest_value is not None:
                latest_tax_by_code[code] = latest_value

    # Use latest raw tax percentage as score.
    score_by_code = {
        code: format_score(value) for code, value in latest_tax_by_code.items()
    }

    final_rows = sorted(
        [(code, name, score_by_code.get(code, "N/A")) for code, name in base_countries.items()],
        key=lambda r: r[1],
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Country Code", "Country Name", "Score"])
        writer.writerows(final_rows)

    print(f"Wrote {len(final_rows)} rows to {OUTPUT_PATH}")
    print(f"Countries with tax values: {len(latest_tax_by_code)}")


if __name__ == "__main__":
    main()
