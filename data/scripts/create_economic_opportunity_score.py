#!/usr/bin/env python3
"""
Script to create an overall Economic Opportunity Score based on:
- Economic Freedom Score
- GDP per Capita Index
- GDP Index
"""

import csv
from pathlib import Path

def calculate_economic_opportunity_score(economic_freedom, gdp_per_capita_index, gdp_index):
    """Calculate overall economic opportunity score from the three components."""
    scores = []
    
    # Collect valid scores
    if economic_freedom and economic_freedom != 'N/A':
        try:
            scores.append(float(economic_freedom))
        except (ValueError, TypeError):
            pass
    
    if gdp_per_capita_index and gdp_per_capita_index != 'N/A':
        try:
            scores.append(float(gdp_per_capita_index))
        except (ValueError, TypeError):
            pass
    
    if gdp_index and gdp_index != 'N/A':
        try:
            scores.append(float(gdp_index))
        except (ValueError, TypeError):
            pass
    
    # Calculate average of available scores
    if scores:
        return round(sum(scores) / len(scores), 2)
    else:
        return 'N/A'

def main():
    base_path = Path(__file__).parent
    input_file = base_path / 'data' / 'countries' / 'gdp_per_capita' / 'latest_gdp_per_capita.csv'
    output_file = base_path / 'data' / 'countries' / 'indexes' / '1-economic-opportunity.csv'
    
    # Read input data
    print("Reading GDP per capita data...")
    rows = []
    with open(input_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    
    print(f"  Found {len(rows)} countries")
    
    # Calculate economic opportunity scores
    print("Calculating Economic Opportunity Scores...")
    output_rows = []
    for row in rows:
        country_code = row.get('Country Code', 'N/A')
        country_name = row.get('Country Name', '')
        economic_freedom = row.get('Economic Freedom Score', 'N/A')
        gdp_per_capita_index = row.get('GDP per Capita Index', 'N/A')
        gdp_index = row.get('GDP Index', 'N/A')
        
        score = calculate_economic_opportunity_score(
            economic_freedom,
            gdp_per_capita_index,
            gdp_index
        )
        
        output_rows.append({
            'Country Code': country_code,
            'Country Name': country_name,
            'Score': score
        })
    
    # Write output file
    print(f"Writing Economic Opportunity Score to {output_file}...")
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        fieldnames = ['Country Code', 'Country Name', 'Score']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in output_rows:
            writer.writerow(row)
    
    # Print some statistics
    valid_scores = [float(row['Score']) for row in output_rows if row['Score'] != 'N/A']
    if valid_scores:
        print(f"\n✓ Successfully created Economic Opportunity Score dataset")
        print(f"  - Total countries: {len(output_rows)}")
        print(f"  - Countries with valid scores: {len(valid_scores)}")
        print(f"  - Countries with N/A: {len(output_rows) - len(valid_scores)}")
        print(f"  - Average score: {sum(valid_scores) / len(valid_scores):.2f}")
        print(f"  - Min score: {min(valid_scores):.2f}")
        print(f"  - Max score: {max(valid_scores):.2f}")
        
        # Show top 5 and bottom 5
        sorted_rows = sorted([r for r in output_rows if r['Score'] != 'N/A'], 
                           key=lambda x: float(x['Score']), reverse=True)
        print(f"\n  Top 5 countries:")
        for i, row in enumerate(sorted_rows[:5], 1):
            print(f"    {i}. {row['Country Name']}: {row['Score']}")
        print(f"\n  Bottom 5 countries:")
        for i, row in enumerate(sorted_rows[-5:], 1):
            print(f"    {i}. {row['Country Name']}: {row['Score']}")

if __name__ == '__main__':
    main()
