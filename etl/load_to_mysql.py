import os
import pandas as pd
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

def get_secret(key, default_val):
    if HAS_STREAMLIT:
        try:
            # Check top level
            if key in st.secrets:
                return st.secrets[key]
            # Check nested [env] block
            if "env" in st.secrets and key in st.secrets["env"]:
                return st.secrets["env"][key]
        except Exception:
            pass
    return os.getenv(key, default_val)

def create_db_connection():
    """Establishes connection to the MySQL server."""
    try:
        connection = mysql.connector.connect(
            host=get_secret("DB_HOST", "localhost"),
            port=get_secret("DB_PORT", "3306"),
            user=get_secret("DB_USER", "root"),
            password=get_secret("DB_PASSWORD", ""),
            database=get_secret("DB_NAME", "defaultdb")
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL (errno={getattr(e, 'errno', 'unknown')})")
        # In streamlit, avoid surfacing raw connection strings/host details to public visitors
        if HAS_STREAMLIT:
            st.error("MySQL connection error. Please verify database configuration and connectivity.")
        return None

def execute_schema_file(connection, schema_file_path):
    """Executes the SQL schema file to ensure tables exist."""
    print("Initializing database schema...")
    try:
        cursor = connection.cursor()
        with open(schema_file_path, 'r') as file:
            sql_script = file.read()
        
        # Split by statements
        statements = sql_script.split(';')
        for statement in statements:
            if statement.strip():
                cursor.execute(statement)
        connection.commit()
        
        print("Schema initialized successfully.")
    except Error as e:
        print(f"Error executing schema file: {e}")

def load_dimensions_and_facts(connection, df):
    """Loads dimension tables first, retrieves their IDs, then loads the fact table."""
    cursor = connection.cursor()
    
    print("Loading dim_customers...")
    unique_customers = df[['customer_name']].drop_duplicates()
    for _, row in unique_customers.iterrows():
        sql = "INSERT IGNORE INTO dim_customers (customer_name) VALUES (%s)"
        cursor.execute(sql, (row['customer_name'],))
    connection.commit()
    
    print("Loading dim_products...")
    unique_products = df[['product_name', 'category']].drop_duplicates()
    for _, row in unique_products.iterrows():
        sql = "INSERT IGNORE INTO dim_products (product_name, category) VALUES (%s, %s)"
        cursor.execute(sql, (row['product_name'], row['category']))
    connection.commit()
    
    print("Loading dim_regions...")
    unique_regions = df[['region']].drop_duplicates()
    for _, row in unique_regions.iterrows():
        sql = "INSERT IGNORE INTO dim_regions (region_name) VALUES (%s)"
        cursor.execute(sql, (row['region'],))
    connection.commit()
    
    print("Fetching dimension IDs for fact table mapping...")
    # Fetch customer map
    cursor.execute("SELECT customer_name, customer_id FROM dim_customers")
    customer_map = {name: cid for name, cid in cursor.fetchall()}
    
    # Fetch product map
    cursor.execute("SELECT product_name, product_id FROM dim_products")
    product_map = {name: pid for name, pid in cursor.fetchall()}
    
    # Fetch region map
    cursor.execute("SELECT region_name, region_id FROM dim_regions")
    region_map = {name: rid for name, rid in cursor.fetchall()}
    
    print("Loading fact_sales...")
    # Prepare data for batch insertion
    fact_data = []
    for _, row in df.iterrows():
        customer_id = customer_map.get(row['customer_name'])
        product_id = product_map.get(row['product_name'])
        region_id = region_map.get(row['region'])
        
        if customer_id and product_id and region_id:
            fact_data.append((
                row['order_id'],
                row['order_date'],
                customer_id,
                product_id,
                region_id,
                row['sales_amount'],
                row['quantity'],
                row['profit']
            ))
            
    # Insert facts
    insert_fact_sql = """
    INSERT INTO fact_sales 
    (order_id, order_date, customer_id, product_id, region_id, sales_amount, quantity, profit)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    # We use executemany for bulk inserts to speed up the process
    # Note: In a production environment with millions of rows, we would chunk this
    cursor.executemany(insert_fact_sql, fact_data)
    connection.commit()
    
    print(f"Successfully loaded {len(fact_data)} records into fact_sales.")

if __name__ == "__main__":
    cleaned_data_path = 'data/processed/sales_cleaned.csv'
    schema_path = 'sql/schema.sql'
    
    if not os.path.exists(cleaned_data_path):
        print(f"Error: Could not find {cleaned_data_path}. Run clean.py first.")
        exit(1)
        
    print("Reading cleaned CSV data...")
    df = pd.read_csv(cleaned_data_path)
    
    conn = create_db_connection()
    if conn:
        execute_schema_file(conn, schema_path)
        load_dimensions_and_facts(conn, df)
        conn.close()
        print("Database loading complete.")
