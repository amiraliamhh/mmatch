#!/usr/bin/env python3
"""
Extract latest GDP-related indicators for countries (excluding regions) from World Bank data.

Reads, for each dataset:
- data/countries/<folder>/meta.csv or country_meta_data.csv: metadata; rows with non-empty "Region" are countries.
- data/countries/<folder>/data.csv: historic indicator values by year.

Currently supported datasets/folders:
- gdp_per_capita  (uses country_meta_data.csv)
- gdp             (uses meta.csv)

Writes a single combined CSV:
- data/countries/gdp_per_capita/latest_gdp_per_capita.csv
  Columns: Country Name, Metric, Value, Year
"""

import csv
from pathlib import Path

# Paths relative to project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
COUNTRIES_DIR = PROJECT_ROOT / "data" / "countries"

# Datasets to process: (folder, metadata filename, data filename, metric label)
DATASETS: list[tuple[str, str, str, str]] = [
    ("gdp_per_capita", "country_meta_data.csv", "data.csv", "GDP per Capita"),
    ("gdp", "meta.csv", "data.csv", "GDP"),
]

# Single combined output file
OUTPUT_PATH = COUNTRIES_DIR / "gdp_per_capita" / "latest_gdp_per_capita.csv"


def load_country_codes(meta_path: Path) -> set[str]:
    """Load country codes from metadata; only codes with non-empty Region (i.e. countries)."""
    country_codes = set()
    with open(meta_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            region = (row.get("Region") or "").strip()
            code = (row.get("Country Code") or "").strip()
            if code and region:
                country_codes.add(code)
    return country_codes


def extract_latest_for_dataset(
    data_path: Path, country_codes: set[str], metric_label: str
) -> list[tuple[str, str, str, str]]:
    """
    Read indicator data and for each country row return
    (Country Name, Metric, Value, Year), using the latest available
    year with a non-empty value.
    """
    results: list[tuple[str, str, str, str]] = []
    with open(data_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        # Skip preamble lines until we find the header with year columns
        header = None
        for row in reader:
            if not row:
                continue
            if (row[0] or "").strip() == "Country Name" and "Country Code" in row:
                header = row
                break

        if not header:
            raise ValueError("Could not find 'Country Name' / 'Country Code' header in data.csv")

        # Year columns are from index 4 onward
        year_columns = [c for c in header[4:] if c.strip().isdigit()]
        if not year_columns:
            raise ValueError("No year columns found in data.csv")

        for row in reader:
            if len(row) < 5:
                continue
            country_name = (row[0] or "").strip()
            country_code = (row[1] or "").strip()
            if country_code not in country_codes:
                continue

            # Values for years start at index 4; match by position
            start_idx = 4
            values_by_year: list[tuple[str, float]] = []
            for i, year in enumerate(year_columns):
                idx = start_idx + i
                if idx < len(row):
                    val = (row[idx] or "").strip()
                    if val and val.replace(".", "").replace("-", "").isdigit():
                        try:
                            values_by_year.append((year, float(val)))
                        except ValueError:
                            pass

            if not values_by_year:
                continue
            # Latest year is last in list (years are 1960..2025)
            latest_year, latest_value = values_by_year[-1]
            results.append((country_name, metric_label, str(latest_value), latest_year))

    return results


def main() -> None:
    # Map metric labels to (value_key, year_key) used in the per-country dicts
    metric_keys: dict[str, tuple[str, str]] = {
        "GDP per Capita": ("gdp_per_capita", "gdp_per_capita_year"),
        "GDP": ("gdp", "gdp_year"),
    }

    # country_name -> data dict
    countries: dict[str, dict[str, str]] = {}

    for folder, meta_filename, data_filename, metric_label in DATASETS:
        meta_path = COUNTRIES_DIR / folder / meta_filename
        data_path = COUNTRIES_DIR / folder / data_filename

        country_codes = load_country_codes(meta_path)
        rows = extract_latest_for_dataset(data_path, country_codes, metric_label)

        value_key, year_key = metric_keys.get(metric_label, (None, None))
        if value_key is None:
            # Unknown metric label; skip
            continue

        for country_name, _metric, value, year in rows:
            data = countries.setdefault(
                country_name,
                {
                    "Country Name": country_name,
                    "gdp_per_capita": "",
                    "gdp_per_capita_year": "",
                    "gdp": "",
                    "gdp_year": "",
                },
            )
            data[value_key] = value
            data[year_key] = year

    # Build sorted list of rows, one per country
    sorted_names = sorted(countries.keys())
    output_rows: list[list[str]] = []
    for name in sorted_names:
        data = countries[name]
        output_rows.append(
            [
                data["Country Name"],
                data["gdp_per_capita"],
                data["gdp_per_capita_year"],
                data["gdp"],
                data["gdp_year"],
            ]
        )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["Country Name", "GDP per Capita", "GDP per Capita Year", "GDP", "GDP Year"]
        )
        writer.writerows(output_rows)

    print(f"Wrote {len(output_rows)} countries to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
