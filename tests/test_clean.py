import os
import tempfile
import unittest
from unittest.mock import MagicMock
import pandas as pd
from etl.generate_data import create_synthetic_data
from etl.clean import clean_sales_data
from etl.load_to_mysql import execute_schema_file, load_dimensions_and_facts


class TestRetailPipeline(unittest.TestCase):
    def test_fuzzy_mapping_dedup_currency_and_dates(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            raw_csv = os.path.join(tmpdir, "raw.csv")
            out_csv = os.path.join(tmpdir, "clean.csv")
            df = pd.DataFrame([
                {"Invoice ID": 101, "Date": "2026/07/01", "Client Name": "Alice", "Item": "Laptop", "Department": "Tech", "State": "North", "Revenue": "$1200.50", "Qty": 1, "Margin": 200.0},
                {"Invoice ID": 101, "Date": "2026/07/01", "Client Name": "Alice", "Item": "Laptop", "Department": "Tech", "State": "North", "Revenue": "$1200.50", "Qty": 1, "Margin": 200.0},
                {"Invoice ID": 102, "Date": "07-02-2026", "Client Name": None, "Item": "Mouse", "Department": "Tech", "State": "South", "Revenue": "$25.00", "Qty": 2, "Margin": None},
            ])
            df.to_csv(raw_csv, index=False)

            clean_sales_data(raw_csv, out_csv)
            cleaned = pd.read_csv(out_csv)

            self.assertEqual(len(cleaned), 2)
            self.assertIn("sales_amount", cleaned.columns)
            self.assertAlmostEqual(float(cleaned.loc[0, "sales_amount"]), 1200.50)
            self.assertEqual(cleaned.loc[1, "customer_name"], "Unknown")
            self.assertEqual(cleaned.loc[0, "order_date"], "2026-07-01")

    def test_synthetic_data_end_to_end_clean_and_isolated_db_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            raw_csv = os.path.join(tmpdir, "synth_raw.csv")
            clean_csv = os.path.join(tmpdir, "synth_clean.csv")

            synth_df = create_synthetic_data(120)
            synth_df.to_csv(raw_csv, index=False)
            clean_sales_data(raw_csv, clean_csv)
            cleaned_df = pd.read_csv(clean_csv)

            self.assertEqual(len(cleaned_df), 120)
            self.assertFalse(cleaned_df["order_id"].isna().any())

            mock_cursor = MagicMock()
            mock_cursor.fetchall.side_effect = [
                [(c, idx + 1) for idx, c in enumerate(cleaned_df["customer_name"].unique())],
                [(p, idx + 1) for idx, p in enumerate(cleaned_df["product_name"].unique())],
                [(r, idx + 1) for idx, r in enumerate(cleaned_df["region"].unique())],
            ]
            mock_conn = MagicMock()
            mock_conn.cursor.return_value = mock_cursor

            execute_schema_file(mock_conn, "sql/schema.sql")
            self.assertTrue(mock_cursor.execute.called)

            load_dimensions_and_facts(mock_conn, cleaned_df)
            self.assertTrue(mock_cursor.executemany.called)
            mock_conn.commit.assert_called()

    def test_streamlit_dashboard_renders_without_exception(self):
        from streamlit.testing.v1 import AppTest

        dash_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "dashboard.py"))
        at = AppTest.from_file(dash_path).run(timeout=15)
        self.assertEqual(len(at.exception), 0)
        info_texts = " ".join(box.value for box in at.info)
        self.assertIn("synthetic", info_texts.lower())


if __name__ == "__main__":
    unittest.main()
