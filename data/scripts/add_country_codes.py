#!/usr/bin/env python3
"""
Script to add country codes from meta.csv to latest_gdp_per_capita.csv
"""

import csv
from pathlib import Path

def normalize_country_name(name):
    """Normalize country name by removing quotes and extra whitespace."""
    if not name:
        return ""
    return name.strip().strip('"')

def match_country_name(gdp_name, meta_names_dict):
    """Try to match GDP country name with meta country names."""
    # Country name mapping for known variations
    # GDP file name -> Meta file name
    name_mapping = {
        "The Bahamas": "Bahamas, The",
        "The Gambia": "Gambia, The",
        "Democratic Republic of Congo": "Congo, Dem. Rep.",
        "Republic of Congo": "Congo, Rep.",
        "Egypt": "Egypt, Arab Rep.",
        "Cote d'Ivoire": "Côte d'Ivoire",
        "Curacao": "Curaçao",
        "Iran": "Iran, Islamic Rep.",
        "Sao Tome and Principe": "São Tomé and Principe",
        "Virgin Islands (U.S.)": "Virgin Islands (US)",
        "Czechia": "Czechia",  # Same in both
        "Lao PDR": "Lao PDR",  # Same in both
        "Turkiye": "Türkiye",  # Same in both
        "Viet Nam": "Viet Nam",  # Same in both
        "Myanmar": "Myanmar",  # Same in both
        "Slovak Republic": "Slovak Republic",  # Same in both
    }
    
    # Check direct mapping first
    if gdp_name in name_mapping:
        mapped_name = name_mapping[gdp_name]
        if mapped_name in meta_names_dict:
            return mapped_name
    
    # Direct match
    if gdp_name in meta_names_dict:
        return gdp_name
    
    # Try case-insensitive match
    gdp_lower = gdp_name.lower()
    for meta_name in meta_names_dict.keys():
        if meta_name.lower() == gdp_lower:
            return meta_name
    
    # Try partial match (for cases like "The Bahamas" vs "Bahamas, The")
    gdp_words = set(gdp_lower.split())
    for meta_name in meta_names_dict.keys():
        meta_words = set(meta_name.lower().split())
        # If all words match (ignoring "the", "and", etc.)
        common_words = {'the', 'and', 'of', 'republic', 'democratic', 'federation', 'st.', 'saint', 'fed.', 'rep.'}
        gdp_clean = gdp_words - common_words
        meta_clean = meta_words - common_words
        if gdp_clean == meta_clean and gdp_clean:
            return meta_name
    
    return None

def read_meta_file(filepath):
    """Read meta CSV and return a dictionary mapping country names to country codes."""
    meta_data = {}
    
    with open(filepath, 'r', encoding='utf-8-sig') as f:  # utf-8-sig handles BOM
        reader = csv.DictReader(f)
        for row in reader:
            # Get column values - handle quoted column names
            country_code_key = None
            country_name_key = None
            
            # Find the actual keys (they might have quotes or BOM)
            for key in row.keys():
                key_clean = key.strip().strip('\ufeff').strip('"')
                if 'Country Code' in key_clean or key_clean == 'Country Code':
                    country_code_key = key
                if key_clean == 'TableName':
                    country_name_key = key
            
            if country_code_key and country_name_key:
                country_code = row[country_code_key].strip().strip('"')
                country_name = row[country_name_key].strip().strip('"')
                
                # Skip empty country codes or aggregate regions
                if country_code and len(country_code) == 3 and country_name:
                    meta_data[country_name] = country_code
    
    return meta_data

def read_gdp_file(filepath):
    """Read GDP per capita CSV file."""
    rows = []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    
    return rows

def main():
    base_path = Path(__file__).parent
    meta_file = base_path / 'data' / 'countries' / 'gdp' / 'meta.csv'
    gdp_file = base_path / 'data' / 'countries' / 'gdp_per_capita' / 'latest_gdp_per_capita.csv'
    
    # Read meta data
    print("Reading meta data...")
    meta_data = read_meta_file(meta_file)
    print(f"  Found {len(meta_data)} countries in meta file")
    
    # Read GDP data
    print("Reading GDP per capita data...")
    gdp_rows = read_gdp_file(gdp_file)
    print(f"  Found {len(gdp_rows)} countries in GDP file")
    
    # Match countries and add country codes
    print("Matching countries and adding country codes...")
    matched_countries = 0
    unmatched_countries = []
    
    for row in gdp_rows:
        gdp_country = normalize_country_name(row['Country Name'])
        
        # Try to find matching country in meta data
        matched_name = match_country_name(gdp_country, meta_data)
        
        if matched_name:
            row['Country Code'] = meta_data[matched_name]
            matched_countries += 1
        else:
            row['Country Code'] = 'N/A'
            unmatched_countries.append(gdp_country)
    
    # Write updated CSV
    print(f"Writing updated CSV to {gdp_file}...")
    fieldnames = ['Country Code', 'Country Name', 'GDP per Capita', 'GDP per Capita Year', 'GDP', 'GDP Year', 'Economic Freedom Score']
    
    with open(gdp_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in gdp_rows:
            writer.writerow({
                'Country Code': row.get('Country Code', 'N/A'),
                'Country Name': row['Country Name'],
                'GDP per Capita': row['GDP per Capita'],
                'GDP per Capita Year': row['GDP per Capita Year'],
                'GDP': row['GDP'],
                'GDP Year': row['GDP Year'],
                'Economic Freedom Score': row.get('Economic Freedom Score', 'N/A')
            })
    
    print(f"\n✓ Successfully added Country Code column to {gdp_file}")
    print(f"  - Matched {matched_countries} countries")
    print(f"  - {len(unmatched_countries)} countries not found in meta file (set to N/A)")
    
    if unmatched_countries:
        print(f"\nCountries in GDP file but NOT in meta file:")
        for country in sorted(unmatched_countries):
            print(f"  - {country}")

if __name__ == '__main__':
    main()
