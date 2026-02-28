#!/usr/bin/env python3
"""
Script to create cost of living index dataset from Cost_of_Living_Index_2022.csv
"""

import csv
from pathlib import Path

def normalize_country_name(name):
    """Normalize country name by removing quotes and extra whitespace."""
    if not name:
        return ""
    return name.strip().strip('"')

def match_country_name(economic_opp_name, cost_living_names):
    """Try to match country name from economic opportunity file with cost of living file."""
    # Country name mapping for known variations
    # Economic Opportunity file name -> Cost of Living file name
    name_mapping = {
        "The Bahamas": "Bahamas",
        "Bosnia and Herzegovina": "Bosnia And Herzegovina",
        "Cote d'Ivoire": "Ivory Coast",
        "Kosovo": "Kosovo (Disputed Territory)",
        "Macao SAR, China": "Macao",
        "Hong Kong SAR, China": "Hong Kong",
        "West Bank and Gaza": "Palestine",
        "Korea, Rep.": "South Korea",
        "Turkiye": "Turkey",
        "Russian Federation": "Russia",
        "Czechia": "Czech Republic",
        "Trinidad and Tobago": "Trinidad And Tobago",
        "Myanmar": "Myanmar",  # Same
        "Syrian Arab Republic": "Syria",
        "Yemen, Rep.": "Yemen",
        "Somalia, Fed. Rep.": "Somalia",
    }
    
    # Check direct mapping first
    if economic_opp_name in name_mapping:
        mapped_name = name_mapping[economic_opp_name]
        if mapped_name in cost_living_names:
            return mapped_name
    
    # Direct match
    if economic_opp_name in cost_living_names:
        return economic_opp_name
    
    # Try case-insensitive match
    economic_opp_lower = economic_opp_name.lower()
    for cost_living_name in cost_living_names:
        if cost_living_name.lower() == economic_opp_lower:
            return cost_living_name
    
    # Try partial match (for cases like "The Bahamas" vs "Bahamas")
    economic_opp_words = set(economic_opp_lower.split())
    for cost_living_name in cost_living_names:
        cost_living_words = set(cost_living_name.lower().split())
        # If all words match (ignoring "the", "and", etc.)
        common_words = {'the', 'and', 'of', 'republic', 'democratic', 'federation', 'st.', 'saint', 'fed.', 'rep.', 'sar', 'china'}
        economic_opp_clean = economic_opp_words - common_words
        cost_living_clean = cost_living_words - common_words
        if economic_opp_clean == cost_living_clean and economic_opp_clean:
            return cost_living_name
    
    return None

def read_cost_of_living_file(filepath):
    """Read Cost of Living Index CSV and return a dictionary mapping country names to scores."""
    cost_living_data = {}
    cost_living_names = set()
    
    with open(filepath, 'r', encoding='utf-8') as f:
        # Skip the first empty line
        next(f, None)
        
        reader = csv.DictReader(f)
        for row in reader:
            # Skip empty rows
            if not row.get('Country', '').strip():
                continue
            
            country = normalize_country_name(row['Country'])
            cost_of_living_index = row.get('Cost of Living Index', '').strip()
            
            if country and cost_of_living_index:
                try:
                    # Convert to float to validate
                    score = float(cost_of_living_index)
                    cost_living_data[country] = score
                    cost_living_names.add(country)
                except (ValueError, TypeError):
                    pass
    
    return cost_living_data, cost_living_names

def read_economic_opportunity_file(filepath):
    """Read economic opportunity CSV file."""
    rows = []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    
    return rows

def main():
    base_path = Path(__file__).parent
    cost_living_file = base_path / 'data' / 'countries' / 'Cost_of_Living_Index_2022.csv'
    economic_opp_file = base_path / 'data' / 'countries' / 'indexes' / '1-economic-opportunity.csv'
    output_file = base_path / 'data' / 'countries' / 'indexes' / '2-cost-of-living.csv'
    
    # Read cost of living data
    print("Reading Cost of Living Index data...")
    cost_living_data, cost_living_names = read_cost_of_living_file(cost_living_file)
    print(f"  Found {len(cost_living_data)} countries in Cost of Living file")
    
    # Read economic opportunity data
    print("Reading Economic Opportunity data...")
    economic_opp_rows = read_economic_opportunity_file(economic_opp_file)
    print(f"  Found {len(economic_opp_rows)} countries in Economic Opportunity file")
    
    # Match countries and create output
    print("Matching countries and creating cost of living index...")
    output_rows = []
    matched_count = 0
    unmatched_countries = []
    
    for row in economic_opp_rows:
        country_code = row['Country Code']
        country_name = normalize_country_name(row['Country Name'])
        
        # Try to find matching country in cost of living data
        matched_name = match_country_name(country_name, cost_living_names)
        
        if matched_name:
            score = cost_living_data[matched_name]
            output_rows.append({
                'Country Code': country_code,
                'Country Name': country_name,
                'Score': score
            })
            matched_count += 1
        else:
            output_rows.append({
                'Country Code': country_code,
                'Country Name': country_name,
                'Score': 'N/A'
            })
            unmatched_countries.append(country_name)
    
    # Write output file
    print(f"Writing cost of living index to {output_file}...")
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['Country Code', 'Country Name', 'Score']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in output_rows:
            writer.writerow(row)
    
    print(f"\n✓ Successfully created cost of living index dataset")
    print(f"  - Total countries: {len(output_rows)}")
    print(f"  - Countries with scores: {matched_count}")
    print(f"  - Countries with N/A: {len(unmatched_countries)}")
    
    if unmatched_countries:
        print(f"\n  Countries not found in Cost of Living file (set to N/A):")
        for country in sorted(unmatched_countries)[:20]:  # Show first 20
            print(f"    - {country}")
        if len(unmatched_countries) > 20:
            print(f"    ... and {len(unmatched_countries) - 20} more")

if __name__ == '__main__':
    main()
