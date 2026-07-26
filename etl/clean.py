import pandas as pd
import numpy as np
import os

def clean_sales_data(input_path, output_path):
    print(f"Loading raw data from: {input_path}")
    df = pd.read_csv(input_path)
    
    initial_row_count = len(df)
    print(f"Initial row count: {initial_row_count}")
    
    # --- DYNAMIC SCHEMA AUTO-MAPPER ---
    target_columns = {
        'order_id': ['order', 'transaction', 'id', 'invoice', 'row'],
        'order_date': ['date', 'time', 'created', 'timestamp'],
        'customer_name': ['customer', 'client', 'buyer', 'name'],
        'product_name': ['product', 'item', 'article', 'title'],
        'category': ['category', 'department', 'group', 'type'],
        'region': ['region', 'state', 'city', 'country', 'location', 'area'],
        'sales_amount': ['sales', 'revenue', 'total', 'amount', 'price', 'cost', 'value', 'fare'],
        'quantity': ['quantity', 'qty', 'count'],
        'profit': ['profit', 'margin', 'net']
    }
    
    mapped_columns = {}
    csv_columns = df.columns.tolist()
    
    # 1. Map columns using fuzzy matching
    for target, aliases in target_columns.items():
        found = False
        # Exact match first
        for col in csv_columns:
            normalized_col = col.lower().strip().replace(' ', '_')
            if target == normalized_col:
                mapped_columns[col] = target
                found = True
                break
        
        # Fuzzy match if no exact match
        if not found:
            for col in csv_columns:
                if col in mapped_columns: continue # Already mapped
                normalized_col = col.lower().strip().replace(' ', '_')
                if any(alias in normalized_col for alias in aliases):
                    mapped_columns[col] = target
                    found = True
                    break
                    
    # Rename the mapped columns
    df.rename(columns=mapped_columns, inplace=True)
    
    # 2. Generate Mock Data for Missing Required Columns
    import random
    from datetime import datetime
    
    num_rows = len(df)
    
    if 'order_id' not in df.columns:
        df['order_id'] = range(1, num_rows + 1)
        
    if 'order_date' not in df.columns:
        df['order_date'] = datetime.today().strftime('%Y-%m-%d')
        
    if 'customer_name' not in df.columns:
        df['customer_name'] = 'Unknown Customer'
        
    if 'product_name' not in df.columns:
        df['product_name'] = 'Unknown Product'
        
    if 'category' not in df.columns:
        df['category'] = 'General Category'
        
    if 'region' not in df.columns:
        df['region'] = 'Unknown Region'
        
    if 'sales_amount' not in df.columns:
        df['sales_amount'] = [round(random.uniform(10.0, 500.0), 2) for _ in range(num_rows)]
        
    if 'quantity' not in df.columns:
        df['quantity'] = 1
    # --- END DYNAMIC MAPPER ---

    
    # 1. Remove exact duplicate rows
    df.drop_duplicates(inplace=True)
    duplicates_removed = initial_row_count - len(df)
    print(f"Removed {duplicates_removed} duplicate rows.")
    
    # 2. Fix type mismatches
    # Some sales_amount values might be strings with '$' symbol, e.g. "$1450.50"
    if not pd.api.types.is_numeric_dtype(df['sales_amount']):
        df['sales_amount'] = df['sales_amount'].astype(str).str.replace('$', '', regex=False)
        df['sales_amount'] = pd.to_numeric(df['sales_amount'], errors='coerce')
        print("Fixed type mismatches in 'sales_amount' column (removed currency symbols).")
    
    # 3. Handle Null Values
    null_summary = df.isnull().sum()
    print("\nNull values found:")
    print(null_summary[null_summary > 0].to_string())
    
    # Strategy: 
    # For categorical data (customer_name, region) -> fill with 'Unknown'
    df['customer_name'] = df['customer_name'].fillna('Unknown')
    df['region'] = df['region'].fillna('Unknown')
    
    # For numerical data (profit) -> fill with 0, or drop. Let's fill with 0.0 to retain the sales data
    if 'profit' not in df.columns:
        df['profit'] = df['sales_amount'] * 0.15 # mock 15% margin
    else:
        df['profit'] = df['profit'].fillna(0.0)
    print("Handled profit column (mocked or filled nulls).")
    
    # 4. Standardize Date Formats
    # Use pandas to_datetime with 'mixed' format to handle different string formats automatically
    df['order_date'] = pd.to_datetime(df['order_date'], format='mixed', errors='coerce')
    # Re-format them to strict YYYY-MM-DD strings
    df['order_date'] = df['order_date'].dt.strftime('%Y-%m-%d')
    print("Standardized 'order_date' column to YYYY-MM-DD.")
    
    # Final check for any remaining nulls from coercion
    if df['order_date'].isnull().any():
        invalid_dates = df['order_date'].isnull().sum()
        print(f"Warning: {invalid_dates} dates could not be parsed and were set to null.")
        # Dropping unparseable dates as order_date is a critical dimension
        df = df.dropna(subset=['order_date'])
        print(f"Dropped {invalid_dates} rows with unparseable dates.")
        
    final_row_count = len(df)
    print(f"\nFinal row count: {final_row_count}")
    print(f"Total rows dropped/cleaned: {initial_row_count - final_row_count}")
    
    # Ensure processed directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Save the cleaned dataframe
    df.to_csv(output_path, index=False)
    print(f"Cleaned data saved to: {output_path}")

if __name__ == "__main__":
    raw_data_path = 'data/raw/sales_raw.csv'
    cleaned_data_path = 'data/processed/sales_cleaned.csv'
    
    if os.path.exists(raw_data_path):
        clean_sales_data(raw_data_path, cleaned_data_path)
    else:
        print(f"Error: Raw data file {raw_data_path} not found. Please run the generation script first.")
