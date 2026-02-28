#!/usr/bin/env python3
"""
Create a normalized safety index from crime-rate-by-country-2023.csv.

Input:
- data/countries/crime-rate-by-country-2023.csv

Reference country list (for canonical names/codes):
- data/countries/indexes/1-economic-opportunity.csv
- data/countries/indexes/2-cost-of-living.csv

Output:
- data/countries/indexes/4-safety-index.csv
  Columns: Country Code, Country Name, Score

Score transformation:
- safety_index = 100 - crimeIndex
"""

import csv
import re
import unicodedata
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CRIME_PATH = PROJECT_ROOT / "data" / "countries" / "crime-rate-by-country-2023.csv"
REFERENCE_PATHS = [
    PROJECT_ROOT / "data" / "countries" / "indexes" / "1-economic-opportunity.csv",
    PROJECT_ROOT / "data" / "countries" / "indexes" / "2-cost-of-living.csv",
]
OUTPUT_PATH = PROJECT_ROOT / "data" / "countries" / "indexes" / "4-safety-index.csv"


ALIASES = {
    "bahamas": "the bahamas",
    "gambia": "the gambia",
    "hong kong": "hong kong sar china",
    "macau": "macao sar china",
    "south korea": "korea rep",
    "north korea": "korea dem people s rep",
    "ivory coast": "cote d ivoire",
    "czech republic": "czechia",
    "dr congo": "democratic republic of congo",
    "congo kinshasa": "democratic republic of congo",
    "congo brazzaville": "republic of congo",
    "cape verde": "cabo verde",
    "swaziland": "eswatini",
    "russia": "russian federation",
    "syria": "syrian arab republic",
    "moldova": "moldova republic of",
    "laos": "lao pdr",
    "kyrgyzstan": "kyrgyz republic",
    "palestine": "west bank and gaza",
    "slovakia": "slovak republic",
    "turkey": "turkiye",
    "vietnam": "viet nam",
    "brunei": "brunei darussalam",
    "taiwan": "taiwan china",
    "usa": "united states",
    "uk": "united kingdom",
}


def normalize_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", name)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = text.replace("&", " and ")
    text = re.sub(r"\(.*?\)", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_base_countries(paths: list[Path]) -> dict[str, str]:
    """Load union of countries from reference index CSVs: code -> canonical name."""
    countries: dict[str, str] = {}
    for path in paths:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = (row.get("Country Code") or "").strip()
                name = (row.get("Country Name") or "").strip()
                if not code or not name:
                    continue
                countries.setdefault(code, name)
    return countries


def build_reference_lookup(countries: dict[str, str]) -> dict[str, tuple[str, str]]:
    """normalized name -> (canonical_name, country_code)"""
    lookup: dict[str, tuple[str, str]] = {}
    for code, name in countries.items():
        candidates = {normalize_name(name)}
        if name.lower().startswith("the "):
            candidates.add(normalize_name(name[4:]))
        if ", " in name:
            left, right = [p.strip() for p in name.split(",", 1)]
            if right.lower() == "the":
                candidates.add(normalize_name(f"the {left}"))
                candidates.add(normalize_name(left))
        for key in candidates:
            lookup[key] = (name, code)
    return lookup


def canonicalize_country(raw_name: str, lookup: dict[str, tuple[str, str]]) -> tuple[str, str] | None:
    key = normalize_name(raw_name)
    if key in lookup:
        return lookup[key]
    alias = ALIASES.get(key)
    if alias and alias in lookup:
        return lookup[alias]
    return None


def format_score(value: float) -> str:
    """Format with up to 2 decimals, trimming trailing zeros."""
    text = f"{value:.2f}"
    text = text.rstrip("0").rstrip(".")
    return text


def main() -> None:
    base_countries = load_base_countries(REFERENCE_PATHS)
    lookup = build_reference_lookup(base_countries)

    safety_by_code: dict[str, str] = {}
    unmatched: list[str] = []

    with open(CRIME_PATH, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_country = (row.get("country") or "").strip()
            crime_text = (row.get("crimeIndex") or "").strip()
            if not raw_country or not crime_text:
                continue

            canonical = canonicalize_country(raw_country, lookup)
            if not canonical:
                unmatched.append(raw_country)
                continue

            try:
                crime_index = float(crime_text)
            except ValueError:
                continue

            # Reverse crime index so higher means safer.
            safety_index = max(0.0, min(100.0, 100.0 - crime_index))
            _country_name, country_code = canonical
            safety_by_code.setdefault(country_code, format_score(safety_index))

    final_rows = sorted(
        [
            (code, name, safety_by_code.get(code, "N/A"))
            for code, name in base_countries.items()
        ],
        key=lambda r: r[1],
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Country Code", "Country Name", "Score"])
        writer.writerows(final_rows)

    print(f"Wrote {len(final_rows)} rows to {OUTPUT_PATH}")
    if unmatched:
        print(f"Unmatched countries ({len(sorted(set(unmatched)))}): {', '.join(sorted(set(unmatched)))}")


if __name__ == "__main__":
    main()
