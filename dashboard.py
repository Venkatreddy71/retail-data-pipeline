import streamlit as st
import pandas as pd
import mysql.connector
import os
from dotenv import load_dotenv
import plotly.express as px
import sys

# Add current directory to path so we can import our etl scripts
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from etl.clean import clean_sales_data
from etl.load_to_mysql import create_db_connection, execute_schema_file, load_dimensions_and_facts

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(page_title="Retail Dashboard", page_icon="📊", layout="wide")
st.title("📊 Retail Data Pipeline Dashboard")
st.markdown("Upload raw data, run the ETL pipeline automatically, and view the results!")
st.info("Demo & Synthetic Data Notice: Sample datasets produced by etl/generate_data.py contain synthetic customers (Customer_1..Customer_1000), synthetic products (Product_1..Product_100), and randomized metrics. Replace with real CSV uploads before operational use.")

# Sidebar for File Upload & ETL execution
with st.sidebar:
    st.header("⚙️ Data Pipeline")
    uploaded_file = st.file_uploader("Upload Raw Sales CSV", type=['csv'])
    
    if uploaded_file is not None:
        if st.button("Run ETL Pipeline"):
            with st.spinner("Executing Pipeline..."):
                try:
                    # 1. Save uploaded file to raw directory
                    raw_path = "data/raw/sales_raw.csv"
                    os.makedirs(os.path.dirname(raw_path), exist_ok=True)
                    with open(raw_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    st.success("File uploaded to data/raw/")
                    
                    # 2. Clean the data
                    processed_path = "data/processed/sales_cleaned.csv"
                    clean_sales_data(raw_path, processed_path)
                    st.success("Data cleaned and saved to data/processed/")
                    
                    # 3. Load to MySQL
                    df_cleaned = pd.read_csv(processed_path)
                    conn = create_db_connection()
                    if conn:
                        execute_schema_file(conn, "sql/schema.sql")
                        load_dimensions_and_facts(conn, df_cleaned)
                        conn.close()
                        st.success("Data successfully loaded into MySQL!")
                        
                        # Clear cache so new data shows up
                        st.cache_data.clear()
                    else:
                        st.error("Failed to connect to MySQL database.")
                except Exception as e:
                    st.error(f"Pipeline failed: {e}")

def get_secret(key, default_val):
    try:
        if key in st.secrets:
            return st.secrets[key]
        if "env" in st.secrets and key in st.secrets["env"]:
            return st.secrets["env"][key]
    except Exception:
        pass
    return os.getenv(key, default_val)

# Function to fetch data
@st.cache_data(ttl=600)
def load_data(query):
    try:
        host = get_secret("DB_HOST", "localhost")
        port = get_secret("DB_PORT", "3306")
        user = get_secret("DB_USER", "root")
        password = get_secret("DB_PASSWORD", "")
        database = get_secret("DB_NAME", "retail_db")
        
        conn = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database
        )
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        error_msg = str(e)
        if "1146" not in error_msg:
            st.error("Database connection error. Please verify database configuration and connectivity.")
        return pd.DataFrame()

# 1. High-Level Metrics
st.header("Executive Summary")
kpi_query = """
SELECT 
    SUM(sales_amount) as total_revenue,
    SUM(profit) as total_profit,
    COUNT(order_id) as total_orders
FROM fact_sales
"""
kpi_df = load_data(kpi_query)

if not kpi_df.empty and kpi_df['total_revenue'][0] is not None:
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Revenue", f"${kpi_df['total_revenue'][0]:,.2f}")
    col2.metric("Total Profit", f"${kpi_df['total_profit'][0]:,.2f}")
    col3.metric("Total Orders", f"{kpi_df['total_orders'][0]:,}")
else:
    st.info("No data in the database yet. Use the sidebar to upload a CSV and run the pipeline!")

st.divider()

if not kpi_df.empty and kpi_df['total_revenue'][0] is not None:
    # 2. Charts Row 1
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Revenue by Category")
        cat_query = """
        SELECT p.category, SUM(f.sales_amount) as revenue
        FROM fact_sales f
        JOIN dim_products p ON f.product_id = p.product_id
        GROUP BY p.category
        ORDER BY revenue DESC
        """
        cat_df = load_data(cat_query)
        if not cat_df.empty:
            fig_cat = px.bar(cat_df, x='category', y='revenue', color='category')
            st.plotly_chart(fig_cat, use_container_width=True)

    with col2:
        st.subheader("Revenue by Region")
        reg_query = """
        SELECT r.region_name, SUM(f.sales_amount) as revenue
        FROM fact_sales f
        JOIN dim_regions r ON f.region_id = r.region_id
        GROUP BY r.region_name
        """
        reg_df = load_data(reg_query)
        if not reg_df.empty:
            fig_reg = px.pie(reg_df, names='region_name', values='revenue', hole=0.3)
            st.plotly_chart(fig_reg, use_container_width=True)

    # 3. Time Series Chart
    st.subheader("Monthly Revenue Trend")
    trend_query = """
    SELECT 
        DATE_FORMAT(order_date, '%Y-%m') AS month,
        SUM(sales_amount) as revenue
    FROM fact_sales
    GROUP BY DATE_FORMAT(order_date, '%Y-%m')
    ORDER BY month
    """
    trend_df = load_data(trend_query)
    if not trend_df.empty:
        fig_trend = px.line(trend_df, x='month', y='revenue', markers=True)
        st.plotly_chart(fig_trend, use_container_width=True)

st.caption("Automated retail data pipeline — sample datasets use synthetic data generated by etl/generate_data.py unless replaced with uploaded CSV files.")
