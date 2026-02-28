#!/usr/bin/env python3
"""
Extract a normalized education index (2019 only) from data/countries/edu.html.

Input:
- data/countries/edu.html

Reference country list (for canonical names/codes):
- data/countries/indexes/1-economic-opportunity.csv
- data/countries/indexes/2-cost-of-living.csv

Output:
- data/countries/indexes/6-education-index.csv
  Columns: Country Code, Country Name, Score

The output keeps all countries from the reference set and uses N/A
when a country has no 2019 score in the education table.
"""

import csv
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HTML_PATH = PROJECT_ROOT / "data" / "countries" / "edu.html"
REFERENCE_PATHS = [
    PROJECT_ROOT / "data" / "countries" / "indexes" / "1-economic-opportunity.csv",
    PROJECT_ROOT / "data" / "countries" / "indexes" / "2-cost-of-living.csv",
]
OUTPUT_PATH = PROJECT_ROOT / "data" / "countries" / "indexes" / "6-education-index.csv"


ALIASES = {
    "bahamas": "the bahamas",
    "gambia": "the gambia",
    "hong kong": "hong kong sar china",
    "macau": "macao sar china",
    "south korea": "korea rep",
    "korea": "korea rep",
    "north korea": "korea dem people s rep",
    "ivory coast": "cote d ivoire",
    "czech republic": "czechia",
    "dr congo": "democratic republic of congo",
    "congo democratic republic of the": "democratic republic of congo",
    "congo": "republic of congo",
    "congo kinshasa": "democratic republic of congo",
    "congo brazzaville": "republic of congo",
    "cape verde": "cabo verde",
    "swaziland": "eswatini",
    "kingdom of eswatini": "eswatini",
    "korea republic of": "korea rep",
    "lao people s democratic republic": "lao pdr",
    "micronesia federated states of": "micronesia fed sts",
    "micronesia": "micronesia fed sts",
    "russia": "russian federation",
    "syria": "syrian arab republic",
    "syrian arab republic": "syria",
    "moldova": "moldova republic of",
    "laos": "lao pdr",
    "kyrgyzstan": "kyrgyz republic",
    "palestine": "west bank and gaza",
    "palestine state of": "west bank and gaza",
    "slovakia": "slovak republic",
    "saint kitts and nevis": "st kitts and nevis",
    "saint lucia": "st lucia",
    "saint vincent and the grenadines": "st vincent and the grenadines",
    "turkey": "turkiye",
    "vietnam": "viet nam",
    "brunei": "brunei darussalam",
    "taiwan": "taiwan china",
    "usa": "united states",
    "uk": "united kingdom",
}


class TableBodyParser(HTMLParser):
    """Collect td cells by row from the HTML table."""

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
    text = re.sub(r"\(.*?\)", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_base_countries(paths: list[Path]) -> dict[str, str]:
    """Load union of countries from reference CSVs: code -> canonical name."""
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


def is_number(text: str) -> bool:
    try:
        float(text.replace(",", ""))
        return True
    except ValueError:
        return False


def pick_country_score_2019(cells: list[str]) -> tuple[str, str] | None:
    """
    For rows shaped like [country, 2019, 2018, ...], return (country, score_2019).
    """
    if len(cells) < 2:
        return None
    country = cells[0].strip()
    score_2019 = cells[1].strip()
    if not country or not is_number(score_2019):
        return None
    return country, score_2019


def main() -> None:
    base_countries = load_base_countries(REFERENCE_PATHS)
    lookup = build_reference_lookup(base_countries)

    parser = TableBodyParser()
    parser.feed(HTML_PATH.read_text(encoding="utf-8"))

    score_by_code: dict[str, str] = {}
    unmatched: list[str] = []

    for cells in parser.rows:
        parsed = pick_country_score_2019(cells)
        if not parsed:
            continue
        raw_country, score = parsed

        canonical = canonicalize_country(raw_country, lookup)
        if not canonical:
            unmatched.append(raw_country)
            continue

        _country_name, country_code = canonical
        score_by_code.setdefault(country_code, score)

    final_rows = sorted(
        [
            (code, name, score_by_code.get(code, "N/A"))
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
        unique_unmatched = sorted(set(unmatched))
        print(f"Unmatched countries ({len(unique_unmatched)}): {', '.join(unique_unmatched)}")


if __name__ == "__main__":
    main()
