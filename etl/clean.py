import pandas as pd
import numpy as np
import os

def clean_sales_data(input_path, output_path):
    print(f"Loading raw data from: {input_path}")
    df = pd.read_csv(input_path)
    
    initial_row_count = len(df)
    print(f"Initial row count: {initial_row_count}")
    
    # Automatically map Kaggle Superstore column names to our pipeline's expected names
    column_mapping = {
        'Row ID': 'order_id',
        'Order ID': 'order_id_string', # Keep original if needed, but we need an int for order_id
        'Order Date': 'order_date',
        'Customer Name': 'customer_name',
        'Product Name': 'product_name',
        'Category': 'category',
        'Region': 'region',
        'Sales': 'sales_amount',
        'Quantity': 'quantity',
        'Profit': 'profit'
    }
    df.rename(columns=column_mapping, inplace=True)
    
    # If this is the Kaggle dataset, 'Row ID' became 'order_id'. 
    # If the file didn't have 'Row ID' or 'order_id', generate it.
    if 'order_id' not in df.columns:
        df['order_id'] = range(1, len(df) + 1)
        
    # Some Kaggle datasets are missing quantity and profit, we'll mock them so the SQL doesn't crash
    if 'quantity' not in df.columns:
        df['quantity'] = 1
    if 'profit' not in df.columns:
        # We can't multiply if sales_amount is still a string with '$', so we do it after type fixing!
        pass

    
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
