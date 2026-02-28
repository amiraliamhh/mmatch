#!/usr/bin/env python3
"""
Script to merge economic freedom data into GDP per capita CSV file.
"""

import csv
import sys
from pathlib import Path

def normalize_country_name(name):
    """Normalize country name for matching."""
    if not name:
        return ""
    # Remove quotes and strip whitespace
    name = name.strip().strip('"')
    return name

def calculate_average(row_values):
    """Calculate average of numeric values, ignoring N/A."""
    numeric_values = []
    for val in row_values:
        if val and val.strip() != "N/A" and val.strip():
            try:
                numeric_values.append(float(val))
            except (ValueError, TypeError):
                pass
    if numeric_values:
        return sum(numeric_values) / len(numeric_values)
    return None

def read_economic_freedom(filepath):
    """Read economic freedom CSV and return a dictionary mapping country names to scores."""
    freedom_data = {}
    countries_in_freedom = set()
    
    with open(filepath, 'r', encoding='utf-8') as f:
        # Skip metadata lines (first 4 lines)
        for _ in range(4):
            next(f, None)
        
        reader = csv.DictReader(f)
        for row in reader:
            country = row['Country'].strip()
            countries_in_freedom.add(country)
            
            overall_score = row.get('Overall Score', '').strip()
            
            # If Overall Score is N/A, calculate average of all available values
            if overall_score == 'N/A' or not overall_score:
                # Get all numeric columns (excluding Country and Index Year)
                numeric_values = []
                for key, value in row.items():
                    if key not in ['Country', 'Index Year', 'Overall Score']:
                        if value and value.strip() != 'N/A' and value.strip():
                            try:
                                numeric_values.append(float(value))
                            except (ValueError, TypeError):
                                pass
                
                if numeric_values:
                    overall_score = str(sum(numeric_values) / len(numeric_values))
                else:
                    overall_score = 'N/A'
            
            freedom_data[country] = overall_score
    
    return freedom_data, countries_in_freedom

def read_gdp_file(filepath):
    """Read GDP per capita CSV file."""
    rows = []
    countries_in_gdp = set()
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            country = row['Country Name'].strip().strip('"')
            countries_in_gdp.add(country)
            rows.append(row)
    
    return rows, countries_in_gdp

def match_country_name(gdp_name, freedom_names):
    """Try to match GDP country name with economic freedom country names."""
    # Country name mapping for known variations
    name_mapping = {
        # GDP file -> Economic Freedom file
        "Korea, Rep.": "South Korea",
        "Micronesia, Fed. Sts.": "Micronesia",
        "Hong Kong SAR, China": "Hong Kong",
        "Macao SAR, China": "Macao",
        "Venezuela, RB": "Venezuela",
        "Yemen, Rep.": "Yemen",
        "Somalia, Fed. Rep.": "Somalia",
        "Cote d'Ivoire": "Côte d'Ivoire",
        "Czechia": "Czech Republic",
        "Lao PDR": "Laos",
        "Turkiye": "Türkiye",
        "Viet Nam": "Vietnam",
        "The Philippines": "The Philippines",
        "Russian Federation": "Russia",
        "Syrian Arab Republic": "Syria",
        "St. Lucia": "Saint Lucia",
        "St. Vincent and the Grenadines": "Saint Vincent and the Grenadines",
        "Sao Tome and Principe": "São Tomé and Príncipe",
        "Myanmar": "Burma",
        "Slovak Republic": "Slovakia",
    }
    
    # Check direct mapping first
    if gdp_name in name_mapping:
        mapped_name = name_mapping[gdp_name]
        if mapped_name in freedom_names:
            return mapped_name
    
    # Direct match
    if gdp_name in freedom_names:
        return gdp_name
    
    # Try case-insensitive match
    gdp_lower = gdp_name.lower()
    for freedom_name in freedom_names:
        if freedom_name.lower() == gdp_lower:
            return freedom_name
    
    # Try partial match (for cases like "The Bahamas" vs "Bahamas")
    gdp_words = set(gdp_name.lower().split())
    for freedom_name in freedom_names:
        freedom_words = set(freedom_name.lower().split())
        # If all words match (ignoring "the", "and", etc.)
        common_words = {'the', 'and', 'of', 'republic', 'democratic', 'federation', 'st.', 'saint'}
        gdp_clean = gdp_words - common_words
        freedom_clean = freedom_words - common_words
        if gdp_clean == freedom_clean and gdp_clean:
            return freedom_name
    
    return None

def main():
    base_path = Path(__file__).parent
    freedom_file = base_path / 'data' / 'countries' / 'economic-freedom.csv'
    gdp_file = base_path / 'data' / 'countries' / 'gdp_per_capita' / 'latest_gdp_per_capita.csv'
    output_file = gdp_file  # Overwrite the original file
    
    # Read economic freedom data
    print("Reading economic freedom data...")
    freedom_data, countries_in_freedom = read_economic_freedom(freedom_file)
    
    # Read GDP data
    print("Reading GDP per capita data...")
    gdp_rows, countries_in_gdp = read_gdp_file(gdp_file)
    
    # Create a mapping of normalized names
    freedom_names_normalized = {}
    for name in freedom_data.keys():
        normalized = normalize_country_name(name)
        freedom_names_normalized[normalized] = name
        freedom_names_normalized[name] = name  # Also keep original
    
    # Match countries and add economic freedom scores
    print("Matching countries and adding economic freedom scores...")
    matched_countries = set()
    unmatched_gdp_countries = []
    
    for row in gdp_rows:
        gdp_country = row['Country Name'].strip().strip('"')
        
        # Try to find matching country in freedom data
        matched_name = match_country_name(gdp_country, freedom_data.keys())
        
        if matched_name:
            row['Economic Freedom Score'] = freedom_data[matched_name]
            matched_countries.add(matched_name)
        else:
            row['Economic Freedom Score'] = 'N/A'
            unmatched_gdp_countries.append(gdp_country)
    
    # Find countries in freedom data but not in GDP data
    unmatched_freedom_countries = []
    for freedom_country in countries_in_freedom:
        # Check if this country was matched
        if freedom_country not in matched_countries:
            # Try to see if it matches any GDP country (reverse check)
            matched = False
            for gdp_country in countries_in_gdp:
                if match_country_name(gdp_country, [freedom_country]):
                    matched = True
                    break
            if not matched:
                unmatched_freedom_countries.append(freedom_country)
    
    # Write updated CSV
    print(f"Writing updated CSV to {output_file}...")
    fieldnames = ['Country Name', 'GDP per Capita', 'GDP per Capita Year', 'GDP', 'GDP Year', 'Economic Freedom Score']
    
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in gdp_rows:
            writer.writerow({
                'Country Name': row['Country Name'],
                'GDP per Capita': row['GDP per Capita'],
                'GDP per Capita Year': row['GDP per Capita Year'],
                'GDP': row['GDP'],
                'GDP Year': row['GDP Year'],
                'Economic Freedom Score': row.get('Economic Freedom Score', 'N/A')
            })
    
    print(f"\n✓ Successfully added Economic Freedom Score column to {output_file}")
    print(f"  - Matched {len(matched_countries)} countries")
    print(f"  - {len(unmatched_gdp_countries)} countries in GDP file not found in economic freedom file (set to N/A)")
    
    if unmatched_freedom_countries:
        print(f"\nCountries in economic freedom dataset but NOT in GDP per capita file:")
        for country in sorted(unmatched_freedom_countries):
            print(f"  - {country}")
    else:
        print("\n✓ All countries in economic freedom dataset are present in GDP per capita file")

if __name__ == '__main__':
    main()
