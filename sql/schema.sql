-- ==============================================================================
-- RETAIL DATA PIPELINE SCHEMA (STAR SCHEMA)
-- ==============================================================================
-- This schema represents a small data warehouse modeled as a Star Schema.
-- It contains one central fact table (fact_sales) containing the measurable, 
-- quantitative data about the sales, surrounded by dimension tables containing 
-- descriptive attributes.

-- Create a fresh database (wiping old fake data)
DROP DATABASE IF EXISTS retail_db;
CREATE DATABASE retail_db;
USE retail_db;

-- ------------------------------------------------------------------------------
-- DIMENSION: Customers
-- ------------------------------------------------------------------------------
-- Stores unique customer information. 
-- In a real-world scenario, this would have email, phone, address, etc.
CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='Dimension table for customer details';

-- ------------------------------------------------------------------------------
-- DIMENSION: Products
-- ------------------------------------------------------------------------------
-- Stores unique product details.
CREATE TABLE IF NOT EXISTS dim_products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    -- Ensure we don't insert the exact same product twice
    UNIQUE (product_name, category)
) COMMENT='Dimension table for product details and hierarchy';

-- ------------------------------------------------------------------------------
-- DIMENSION: Regions
-- ------------------------------------------------------------------------------
-- Stores geographical sales regions.
CREATE TABLE IF NOT EXISTS dim_regions (
    region_id INT AUTO_INCREMENT PRIMARY KEY,
    region_name VARCHAR(50) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COMMENT='Dimension table for sales regions';

-- ------------------------------------------------------------------------------
-- FACT: Sales (Orders)
-- ------------------------------------------------------------------------------
-- The central fact table recording the transactional events (sales).
-- Contains foreign keys to the dimension tables and the core metrics/measures.
CREATE TABLE IF NOT EXISTS fact_sales (
    -- Surrogate key for the fact table
    sales_id INT AUTO_INCREMENT PRIMARY KEY,
    
    -- Business identifier from source system
    order_id INT NOT NULL,
    
    -- The date the order was placed (could also link to a dim_dates table)
    order_date DATE NOT NULL,
    
    -- Foreign keys to dimensions
    customer_id INT NOT NULL,
    product_id INT NOT NULL,
    region_id INT NOT NULL,
    
    -- Measures (Quantitative facts)
    sales_amount DECIMAL(10, 2) NOT NULL,
    quantity INT NOT NULL,
    profit DECIMAL(10, 2) NOT NULL,
    
    -- Metadata
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign Key Constraints
    CONSTRAINT fk_sales_customer FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id) ON DELETE CASCADE,
    CONSTRAINT fk_sales_product FOREIGN KEY (product_id) REFERENCES dim_products(product_id) ON DELETE CASCADE,
    CONSTRAINT fk_sales_region FOREIGN KEY (region_id) REFERENCES dim_regions(region_id) ON DELETE CASCADE
) COMMENT='Central fact table storing transactional sales data and metrics';
