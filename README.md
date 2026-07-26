# Retail Data Pipeline 🚀

This project simulates a production-style, end-to-end data engineering pipeline. It takes a raw, messy dataset (like one you might receive from a third-party vendor or legacy system), cleans it using Python and Pandas, and loads it into a modeled MySQL relational data warehouse for business intelligence analysis.

## Architecture & Data Flow

```text
[Raw CSV Data] ---> [etl/clean.py] ---> [Cleaned CSV Data]
   (Messy)            (Pandas)              (Standardized)
                                                  |
                                                  v
                                       [etl/load_to_mysql.py]
                                          (mysql-connector)
                                                  |
                                                  v
                                     [MySQL Star Schema DB]
                                         /        |       \
                            dim_products    fact_sales   dim_customers
                                         \        |
                                            dim_regions
                                                  |
                                                  v
                                      [sql/analysis_queries.sql]
                                     (Analytics & Dashboarding)
```

## Project Structure

- `data/raw/`: The original, messy CSV data.
- `data/processed/`: The cleaned, standardized CSV ready for loading.
- `etl/generate_data.py`: A script to generate the synthetic messy dataset (useful for testing).
- `etl/clean.py`: The Pandas script that deduplicates, handles nulls, and fixes data types.
- `etl/load_to_mysql.py`: The Python script that inserts the cleaned data into our MySQL database.
- `sql/schema.sql`: The DDL statements to create our Star Schema.
- `sql/analysis_queries.sql`: Advanced SQL queries for answering business questions.

## Setup Instructions

### 1. Python Environment Setup

Create a virtual environment and install the required packages:

```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Generate the Raw Data

Run the generator script to create your synthetic `sales_raw.csv` file:
```bash
python etl/generate_data.py
```

### 3. Run the Cleaning Pipeline

Clean the raw data. This will output a file in `data/processed/`:
```bash
python etl/clean.py
```

### 4. Database Setup & Loading

1. Ensure you have MySQL running locally.
2. Copy `.env.example` to `.env` and fill in your database credentials:
   ```env
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=retail_db
   ```
3. Run the loader script to build the schema and load the data:
   ```bash
   python etl/load_to_mysql.py
   ```

## Sample Output / Business Insights

Here is an example of an insight generated from our `analysis_queries.sql`. By using a **Window Function**, we can calculate the **Month-over-Month (MoM) revenue growth**:

```sql
WITH monthly_revenue AS (
    SELECT 
        DATE_FORMAT(order_date, '%Y-%m') AS sales_month,
        SUM(sales_amount) AS current_month_revenue
    FROM fact_sales
    GROUP BY DATE_FORMAT(order_date, '%Y-%m')
)
SELECT 
    sales_month,
    current_month_revenue,
    LAG(current_month_revenue) OVER (ORDER BY sales_month) AS prev_month_revenue,
    ROUND((current_month_revenue - LAG(current_month_revenue) OVER (ORDER BY sales_month)) / 
          LAG(current_month_revenue) OVER (ORDER BY sales_month) * 100, 2) AS mom_growth_pct
FROM monthly_revenue;
```

**Output Example:**
| sales_month | current_month_revenue | prev_month_revenue | mom_growth_pct |
|-------------|-----------------------|--------------------|----------------|
| 2023-01     | 254300.50             | NULL               | NULL           |
| 2023-02     | 278500.25             | 254300.50          | 9.52           |
| 2023-03     | 261200.00             | 278500.25          | -6.21          |

This kind of query is crucial for executive dashboards tracking business health!
