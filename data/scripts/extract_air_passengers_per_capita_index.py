#!/usr/bin/env python3
"""
Build an air-passengers-per-capita index from:
- data/countries/airpassengers.html
- data/countries/population.html

Output:
- data/countries/indexes/9-air-passengers-per-capita-index.csv
  Columns: Country Code, Country Name, Score

Method:
1. Parse latest available passenger count per country (uses max year in table).
2. Parse latest available population per country (uses latest date when parseable;
   otherwise first available entry).
3. Compute per-capita value = passengers / population.
4. Percentile-normalize per-capita values to [0, 100].
5. Keep full canonical country set from index base files; fill missing as N/A.
"""

import csv
import re
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
PASSENGERS_PATH = PROJECT_ROOT / "data" / "countries" / "airpassengers.html"
POPULATION_PATH = PROJECT_ROOT / "data" / "countries" / "population.html"
REFERENCE_PATHS = [
    PROJECT_ROOT / "data" / "countries" / "indexes" / "1-economic-opportunity.csv",
    PROJECT_ROOT / "data" / "countries" / "indexes" / "2-cost-of-living.csv",
]
OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "countries" / "indexes" / "9-air-passengers-per-capita-index.csv"
)


ALIASES = {
    "bahamas": "the bahamas",
    "gambia": "the gambia",
    "hong kong": "hong kong sar china",
    "macau": "macao sar china",
    "macao": "macao sar china",
    "south korea": "korea rep",
    "korea republic of": "korea rep",
    "north korea": "korea dem people s rep",
    "ivory coast": "cote d ivoire",
    "czech republic": "czechia",
    "dr congo": "democratic republic of congo",
    "democratic republic of the congo": "democratic republic of congo",
    "congo democratic republic of the": "democratic republic of congo",
    "congo": "republic of congo",
    "republic of the congo": "republic of congo",
    "congo kinshasa": "democratic republic of congo",
    "congo brazzaville": "republic of congo",
    "cape verde": "cabo verde",
    "swaziland": "eswatini",
    "kingdom of eswatini": "eswatini",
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
    "united states of america": "united states",
    "uk": "united kingdom",
}


class TableParser(HTMLParser):
    """Collect table rows as lists of cell text."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._in_tr = False
        self._in_cell = False
        self._current_row: list[str] = []
        self._current_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._in_tr = True
            self._current_row = []
        elif tag in ("td", "th") and self._in_tr:
            self._in_cell = True
            self._current_parts = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._in_cell:
            self._in_cell = False
            cell = " ".join("".join(self._current_parts).split()).strip()
            self._current_row.append(cell)
        elif tag == "tr" and self._in_tr:
            self._in_tr = False
            if self._current_row:
                self.rows.append(self._current_row)

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._current_parts.append(data)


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


def build_reference_lookup(countries: dict[str, str]) -> dict[str, tuple[str, str]]:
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


def parse_int(text: str) -> int | None:
    cleaned = re.sub(r"[^0-9]", "", text)
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def parse_year(text: str) -> int | None:
    m = re.search(r"(19|20)\d{2}", text)
    return int(m.group(0)) if m else None


def parse_date_for_order(text: str) -> date | None:
    """
    Parse common date patterns found in population table.
    Returns a date for ordering recency.
    """
    t = text.strip()
    # Patterns like '1 Jul 2025', '31 Dec 2024', '2024'
    for fmt in ("%d %b %Y", "%d %B %Y"):
        try:
            from datetime import datetime

            return datetime.strptime(t, fmt).date()
        except ValueError:
            pass
    m = re.fullmatch(r"(19|20)\d{2}", t)
    if m:
        return date(int(t), 12, 31)
    return None


def format_score(value: float) -> str:
    text = f"{value:.2f}"
    return text.rstrip("0").rstrip(".")


def percentile_scores(values_by_code: dict[str, float]) -> dict[str, str]:
    """
    Convert raw values to percentile-based scores in [0, 100].
    Uses average rank for ties, then scales rank to percent.
    """
    if not values_by_code:
        return {}

    items = sorted(values_by_code.items(), key=lambda kv: kv[1])  # ascending
    n = len(items)
    if n == 1:
        code, _ = items[0]
        return {code: "100"}

    # Assign average rank for ties (1-based ranks).
    avg_rank_by_code: dict[str, float] = {}
    i = 0
    while i < n:
        j = i
        v = items[i][1]
        while j + 1 < n and items[j + 1][1] == v:
            j += 1
        avg_rank = ((i + 1) + (j + 1)) / 2.0
        for k in range(i, j + 1):
            avg_rank_by_code[items[k][0]] = avg_rank
        i = j + 1

    return {
        code: format_score((rank - 1.0) * 100.0 / (n - 1.0))
        for code, rank in avg_rank_by_code.items()
    }


def main() -> None:
    base_countries = load_base_countries(REFERENCE_PATHS)
    lookup = build_reference_lookup(base_countries)

    # Parse passengers table and keep latest year per country.
    p_parser = TableParser()
    p_parser.feed(PASSENGERS_PATH.read_text(encoding="utf-8"))
    passengers_by_code: dict[str, tuple[int, int]] = {}  # code -> (year, passengers)
    unmatched_passengers: list[str] = []

    for cells in p_parser.rows:
        if len(cells) < 3:
            continue
        country_raw = cells[0].strip()
        passengers = parse_int(cells[1])
        year = parse_year(cells[2])
        if not country_raw or passengers is None or year is None:
            continue

        canonical = canonicalize_country(country_raw, lookup)
        if not canonical:
            unmatched_passengers.append(country_raw)
            continue
        _name, code = canonical

        current = passengers_by_code.get(code)
        if current is None or year > current[0]:
            passengers_by_code[code] = (year, passengers)

    # Parse population table and keep latest date per country.
    pop_parser = TableParser()
    pop_parser.feed(POPULATION_PATH.read_text(encoding="utf-8"))
    population_by_code: dict[str, tuple[date | None, int]] = {}  # code -> (date, pop)
    unmatched_population: list[str] = []

    for cells in pop_parser.rows:
        if len(cells) < 4:
            continue
        location_raw = cells[0].strip()
        population = parse_int(cells[1])
        d = parse_date_for_order(cells[3])
        if not location_raw or population is None:
            continue
        if normalize_name(location_raw) == "world":
            continue

        canonical = canonicalize_country(location_raw, lookup)
        if not canonical:
            unmatched_population.append(location_raw)
            continue
        _name, code = canonical

        current = population_by_code.get(code)
        if current is None:
            population_by_code[code] = (d, population)
        else:
            cur_date, _cur_pop = current
            # Prefer parseable newer date; if dates missing, keep existing.
            if d and (cur_date is None or d > cur_date):
                population_by_code[code] = (d, population)

    # Compute per-capita values.
    per_capita_by_code: dict[str, float] = {}
    for code, (_year, passengers) in passengers_by_code.items():
        pop_entry = population_by_code.get(code)
        if not pop_entry:
            continue
        _pop_date, population = pop_entry
        if population <= 0:
            continue
        per_capita_by_code[code] = passengers / population

    # Percentile-normalize to 0..100 among available values.
    score_by_code = percentile_scores(per_capita_by_code)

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
    if unmatched_passengers:
        u = sorted(set(unmatched_passengers))
        print(f"Unmatched in passengers ({len(u)}): {', '.join(u)}")
    if unmatched_population:
        u = sorted(set(unmatched_population))
        print(f"Unmatched in population ({len(u)}): {', '.join(u)}")


if __name__ == "__main__":
    main()
