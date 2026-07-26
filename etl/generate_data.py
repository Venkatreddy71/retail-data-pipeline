import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

# Configuration
NUM_ROWS = 10000
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2023, 12, 31)

REGIONS = ['North', 'South', 'East', 'West', 'Central']
CATEGORIES = [
    'Electronics', 'Clothing', 'Home & Garden', 'Sports', 'Toys',
    'Books', 'Health & Beauty', 'Automotive', 'Grocery', 'Pet Supplies'
]
CUSTOMERS = [f"Customer_{i}" for i in range(1, 1001)] # 1000 unique customers
PRODUCTS = [f"Product_{i}" for i in range(1, 101)] # 100 unique products

def generate_random_date(start, end):
    delta = end - start
    random_days = random.randrange(delta.days)
    return start + timedelta(days=random_days)

def create_synthetic_data(num_rows):
    data = []
    
    for i in range(num_rows):
        # Generate base clean data
        order_id = i + 1
        order_date = generate_random_date(START_DATE, END_DATE)
        customer = random.choice(CUSTOMERS)
        product = random.choice(PRODUCTS)
        category = random.choice(CATEGORIES)
        region = random.choice(REGIONS)
        
        # Quantity between 1 and 20
        quantity = random.randint(1, 20)
        
        # Price and Sales
        unit_price = round(random.uniform(10.0, 500.0), 2)
        sales_amount = round(quantity * unit_price, 2)
        
        # Profit margin roughly 10% to 40%
        profit_margin = random.uniform(0.1, 0.4)
        profit = round(sales_amount * profit_margin, 2)
        
        # Determine format of the date string to occasionally mess it up
        date_format = "%Y-%m-%d"
        # Intentionally create inconsistent date formats ~10% of the time
        if random.random() < 0.10:
            date_format = random.choice(["%m/%d/%Y", "%d-%m-%Y", "%B %d, %Y"])
            
        formatted_date = order_date.strftime(date_format)

        row = {
            'order_id': order_id,
            'order_date': formatted_date,
            'customer_name': customer,
            'product_name': product,
            'category': category,
            'region': region,
            'sales_amount': sales_amount,
            'quantity': quantity,
            'profit': profit
        }
        data.append(row)
        
    df = pd.DataFrame(data)
    
    # Intentionally inject nulls (~5% for customer, region, and profit)
    df.loc[df.sample(frac=0.05).index, 'customer_name'] = np.nan
    df.loc[df.sample(frac=0.05).index, 'region'] = np.nan
    df.loc[df.sample(frac=0.05).index, 'profit'] = np.nan
    
    # Intentionally duplicate some rows (~3% of rows)
    duplicates = df.sample(frac=0.03)
    df = pd.concat([df, duplicates], ignore_index=True)
    
    # Intentionally add type-mismatches (~2% of sales_amount as strings with currency symbols)
    mismatch_idx = df.sample(frac=0.02).index
    df['sales_amount'] = df['sales_amount'].astype(object)
    df.loc[mismatch_idx, 'sales_amount'] = df.loc[mismatch_idx, 'sales_amount'].apply(lambda x: f"${x}")
    
    # Shuffle dataframe to mix duplicates
    df = df.sample(frac=1).reset_index(drop=True)
    
    return df

if __name__ == "__main__":
    print("Generating synthetic retail data...")
    df = create_synthetic_data(NUM_ROWS)
    
    # Ensure data/raw directory exists
    os.makedirs('data/raw', exist_ok=True)
    
    output_path = 'data/raw/sales_raw.csv'
    df.to_csv(output_path, index=False)
    
    print(f"Successfully generated {len(df)} rows of data with intentional messiness.")
    print(f"Saved to {output_path}")
