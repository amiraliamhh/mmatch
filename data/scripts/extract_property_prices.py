#!/usr/bin/env python3
"""
Extract Property Prices scores from HTML table into a clean CSV.

Output columns:
- Country Name
- Country Code
- Score

Country names are canonicalized to match names from:
- data/countries/indexes/1-economic-opportunity.csv
- data/countries/indexes/2-cost-of-living.csv
"""

import csv
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HTML_PATH = PROJECT_ROOT / "data" / "countries" / "table.html"
REFERENCE_PATHS = [
    PROJECT_ROOT / "data" / "countries" / "indexes" / "1-economic-opportunity.csv",
    PROJECT_ROOT / "data" / "countries" / "indexes" / "2-cost-of-living.csv",
]
OUTPUT_PATH = PROJECT_ROOT / "data" / "countries" / "indexes" / "3-property-prices.csv"


class TableBodyParser(HTMLParser):
    """Simple HTML parser that collects td text values row by row."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._in_tr = False
        self._in_td = False
        self._current_row: list[str] = []
        self._current_td_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._in_tr = True
            self._current_row = []
        elif tag == "td" and self._in_tr:
            self._in_td = True
            self._current_td_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self._in_td:
            self._in_td = False
            cell = " ".join("".join(self._current_td_parts).split()).strip()
            self._current_row.append(cell)
        elif tag == "tr" and self._in_tr:
            self._in_tr = False
            if self._current_row:
                self.rows.append(self._current_row)

    def handle_data(self, data: str) -> None:
        if self._in_td:
            self._current_td_parts.append(data)


def normalize_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", name)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = text.replace("&", " and ")
    text = re.sub(r"\(.*?\)", " ", text)  # remove parenthetical bits
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_reference_lookup(countries: dict[str, str]) -> dict[str, tuple[str, str]]:
    """
    Build a lookup map:
    normalized country name -> (canonical_name_from_reference, country_code)
    """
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


def load_base_countries(paths: list[Path]) -> dict[str, str]:
    """
    Load the union of countries from the given CSV files.
    Returns: country_code -> canonical_country_name
    """
    countries: dict[str, str] = {}
    for path in paths:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = (row.get("Country Code") or "").strip()
                name = (row.get("Country Name") or "").strip()
                if not code or not name:
                    continue
                # Keep the first seen canonical name for each code.
                countries.setdefault(code, name)
    return countries


ALIASES = {
    "hong kong": "hong kong sar china",
    "bahamas the": "the bahamas",
    "gambia the": "the gambia",
    "hong kong china": "hong kong sar china",
    "macau china": "macao sar china",
    "south korea": "korea rep",
    "north korea": "korea dem people s rep",
    "ivory coast": "cote d ivoire",
    "czech republic": "czechia",
    "dr congo": "democratic republic of congo",
    "congo kinshasa": "democratic republic of congo",
    "congo brazzaville": "republic of congo",
    "cape verde": "cabo verde",
    "swaziland": "eswatini",
    "turkiye": "turkey",
    "russia": "russian federation",
    "syria": "syrian arab republic",
    "moldova": "moldova republic of",
    "laos": "lao pdr",
    "kyrgyzstan": "kyrgyz republic",
    "palestine": "west bank and gaza",
    "slovakia": "slovak republic",
    "turkey": "turkiye",
    "vietnam": "viet nam",
    "taiwan": "taiwan china",
    "micronesia": "micronesia fed sts",
}


def is_number(text: str) -> bool:
    try:
        float(text.replace(",", ""))
        return True
    except ValueError:
        return False


def pick_country_score(cells: list[str]) -> tuple[str, str] | None:
    """
    Return (country_name, score) from row cells.
    Handles both:
    - [rank, country, score, ...]
    - [country, score, ...]
    """
    if len(cells) < 2:
        return None

    if is_number(cells[0]) and len(cells) >= 3:
        country = cells[1].strip()
        score = cells[2].strip()
    else:
        country = cells[0].strip()
        score = cells[1].strip()

    if not country or not is_number(score):
        return None
    return country, score


def canonicalize_country(
    raw_name: str, lookup: dict[str, tuple[str, str]]
) -> tuple[str, str] | None:
    key = normalize_name(raw_name)
    if key in lookup:
        return lookup[key]

    alias_key = ALIASES.get(key)
    if alias_key and alias_key in lookup:
        return lookup[alias_key]

    return None


def main() -> None:
    base_countries = load_base_countries(REFERENCE_PATHS)
    lookup = build_reference_lookup(base_countries)

    parser = TableBodyParser()
    parser.feed(HTML_PATH.read_text(encoding="utf-8"))

    score_by_code: dict[str, str] = {}
    unmatched: list[str] = []

    for cells in parser.rows:
        country_score = pick_country_score(cells)
        if not country_score:
            continue
        raw_country, score = country_score

        canonical = canonicalize_country(raw_country, lookup)
        if not canonical:
            unmatched.append(raw_country)
            continue

        country_name, country_code = canonical
        # Preserve first score encountered for duplicates.
        score_by_code.setdefault(country_code, score)

    # Keep all countries from the previous two index files.
    final_rows = sorted(
        [
            (name, code, score_by_code.get(code, "N/A"))
            for code, name in base_countries.items()
        ],
        key=lambda r: r[0],
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Country Name", "Country Code", "Score"])
        writer.writerows(final_rows)

    print(f"Wrote {len(final_rows)} rows to {OUTPUT_PATH}")
    if unmatched:
        unique_unmatched = sorted(set(unmatched))
        print(f"Unmatched countries ({len(unique_unmatched)}): {', '.join(unique_unmatched)}")


if __name__ == "__main__":
    main()
