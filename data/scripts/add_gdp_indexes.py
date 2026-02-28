#!/usr/bin/env python3
"""
Script to add GDP per Capita Index and GDP Index columns to latest_gdp_per_capita.csv
"""

import csv
import math
from pathlib import Path

def read_gdp_file(filepath):
    """Read GDP per capita CSV file."""
    rows = []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    
    return rows

def calculate_percentile_rank(value, sorted_values):
    """Calculate percentile rank of a value in a sorted list."""
    if not sorted_values:
        return 0
    
    # Count how many values are below this value
    count_below = sum(1 for v in sorted_values if v < value)
    total = len(sorted_values)
    
    # Percentile rank: (count_below / total) * 100
    # For values that are equal, we use the midpoint approach
    count_equal = sum(1 for v in sorted_values if v == value)
    percentile = ((count_below + 0.5 * count_equal) / total) * 100
    
    return percentile

def calculate_indexes(rows):
    """Calculate GDP per Capita Index and GDP Index for all rows."""
    # Collect valid values for GDP per capita
    gdp_per_capita_values = []
    gdp_values = []
    
    for row in rows:
        gdp_per_capita_str = row.get('GDP per Capita', '').strip()
        gdp_str = row.get('GDP', '').strip()
        
        if gdp_per_capita_str and gdp_per_capita_str != 'N/A':
            try:
                gdp_per_capita_values.append(float(gdp_per_capita_str))
            except (ValueError, TypeError):
                pass
        
        if gdp_str and gdp_str != 'N/A':
            try:
                gdp_values.append(float(gdp_str))
            except (ValueError, TypeError):
                pass
    
    # Sort GDP per capita values for percentile calculation
    gdp_per_capita_sorted = sorted(gdp_per_capita_values) if gdp_per_capita_values else []
    
    # Calculate min and max for GDP (using log transformation)
    if gdp_values:
        # Apply log transformation to handle wide range
        log_gdp_values = [math.log10(val) for val in gdp_values if val > 0]
        if log_gdp_values:
            log_gdp_min = min(log_gdp_values)
            log_gdp_max = max(log_gdp_values)
            log_gdp_range = log_gdp_max - log_gdp_min
        else:
            log_gdp_min = log_gdp_max = log_gdp_range = 0
    else:
        log_gdp_min = log_gdp_max = log_gdp_range = 0
    
    # Calculate indexes for each row
    for row in rows:
        gdp_per_capita_str = row.get('GDP per Capita', '').strip()
        gdp_str = row.get('GDP', '').strip()
        
        # Calculate GDP per Capita Index using percentile ranking
        if gdp_per_capita_str and gdp_per_capita_str != 'N/A' and gdp_per_capita_sorted:
            try:
                gdp_per_capita = float(gdp_per_capita_str)
                gdp_per_capita_index = calculate_percentile_rank(gdp_per_capita, gdp_per_capita_sorted)
                row['GDP per Capita Index'] = round(gdp_per_capita_index, 2)
            except (ValueError, TypeError):
                row['GDP per Capita Index'] = 'N/A'
        else:
            row['GDP per Capita Index'] = 'N/A'
        
        # Calculate GDP Index (using log transformation)
        if gdp_str and gdp_str != 'N/A' and log_gdp_range > 0:
            try:
                gdp = float(gdp_str)
                if gdp > 0:
                    log_gdp = math.log10(gdp)
                    gdp_index = ((log_gdp - log_gdp_min) / log_gdp_range) * 100
                    row['GDP Index'] = round(gdp_index, 2)
                else:
                    row['GDP Index'] = 'N/A'
            except (ValueError, TypeError):
                row['GDP Index'] = 'N/A'
        else:
            row['GDP Index'] = 'N/A'
    
    return rows

def main():
    base_path = Path(__file__).parent
    gdp_file = base_path / 'data' / 'countries' / 'gdp_per_capita' / 'latest_gdp_per_capita.csv'
    
    # Read GDP data
    print("Reading GDP per capita data...")
    gdp_rows = read_gdp_file(gdp_file)
    print(f"  Found {len(gdp_rows)} countries")
    
    # Calculate indexes
    print("Calculating GDP per Capita Index and GDP Index...")
    gdp_rows = calculate_indexes(gdp_rows)
    
    # Write updated CSV
    print(f"Writing updated CSV to {gdp_file}...")
    fieldnames = [
        'Country Code',
        'Country Name',
        'GDP per Capita',
        'GDP per Capita Year',
        'GDP',
        'GDP Year',
        'Economic Freedom Score',
        'GDP per Capita Index',
        'GDP Index'
    ]
    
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
                'Economic Freedom Score': row.get('Economic Freedom Score', 'N/A'),
                'GDP per Capita Index': row.get('GDP per Capita Index', 'N/A'),
                'GDP Index': row.get('GDP Index', 'N/A')
            })
    
    print(f"\n✓ Successfully added GDP per Capita Index and GDP Index columns to {gdp_file}")

if __name__ == '__main__':
    main()
