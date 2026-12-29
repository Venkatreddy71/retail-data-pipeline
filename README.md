# Retail Data Pipeline 🚀

## 📊 Interactive Local Data Application
This project features an interactive **Streamlit** + **Plotly** BI dashboard backed by an automated **Python ETL pipeline** and **MySQL Star Schema**.

> **Implemented vs. Synthetic / Simulated Data Scope:** `etl/generate_data.py` creates synthetic retail datasets (`Customer_1..Customer_1000`, `Product_1..Product_100`), and `etl/clean.py` fills demonstration placeholder defaults (`10–500` `sales_amount` or `15%` margin) when required columns are absent from uploaded CSVs. The Pandas schema mapper, deduplicator, MySQL Star Schema loader (`fact_sales` + `dim_customers`, `dim_products`, `dim_regions`), SQL analytics queries, and Streamlit BI charts execute end-to-end against MySQL.

**How to use it locally:**
1. **Upload or Generate Data:** Upload raw sales CSV files in the Streamlit sidebar or generate a synthetic dataset with `etl/generate_data.py`.
2. **Automated ETL:** Clicking "Run ETL Pipeline" executes `etl/clean.py` (Pandas cleaning/mapping) and `etl/load_to_mysql.py` to initialize the Star Schema and load rows into MySQL.
3. **Interactive BI:** Once loaded, the dashboard queries MySQL (`st.cache_data`) to render executive KPI cards, Sales by Category charts (Plotly), Regional Performance metrics, and Monthly Revenue trends.

---

## 🛠️ Architecture & Data Flow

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
- `etl/clean.py`: The Pandas script that deduplicates, handles nulls, and fixes data types *(Note: if required columns such as `sales_amount` or `profit` are absent from arbitrary CSV inputs, `clean.py` fills demonstration placeholder values rather than deriving genuine accounting figures)*.
- `etl/load_to_mysql.py`: The Python script that inserts the cleaned data into our MySQL database.
- `sql/schema.sql`: The DDL statements to create our Star Schema.
- `sql/analysis_queries.sql`: Advanced SQL queries for answering business questions.

## Setup Instructions

### 1. Python Environment Setup

Create a virtual environment (`.venv` is excluded by `.gitignore`) and install the required packages:

```bash
python -m venv .venv
# On Windows:
.\.venv\Scripts\activate
# On Mac/Linux:
source .venv/bin/activate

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
2. Copy `.env.example` to `.env` and fill in your database credentials (or configure `.streamlit/secrets.toml` locally without committing it):
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=retail_db
   ```
3. Run the loader script to build the schema and load the data:
   ```bash
   python etl/load_to_mysql.py
   ```

### 5. Run Dashboard & Automated Tests

Launch the Streamlit dashboard locally:
```bash
streamlit run dashboard.py
```

Run the automated test suite covering Pandas ETL cleaning, synthetic end-to-end loading, and Streamlit `AppTest` rendering:
```bash
python -m unittest discover -s tests -v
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

**Output Example (Illustrative Placeholder Metrics on Synthetic Data):**

> *Note: The figures below are illustrative placeholder examples matching the synthetic dataset schema generated by `etl/generate_data.py` (`Customer_1..1000`, `Product_1..100`), not real retail sales figures.*

| sales_month | current_month_revenue | prev_month_revenue | mom_growth_pct |
|-------------|-----------------------|--------------------|----------------|
| 2023-01     | 254300.50             | NULL               | NULL           |
| 2023-02     | 278500.25             | 254300.50          | 9.52           |
| 2023-03     | 261200.00             | 278500.25          | -6.21          |

This kind of query is crucial for executive dashboards tracking business health!
