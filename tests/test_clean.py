import os
import tempfile
import unittest
import pandas as pd
from etl.clean import clean_sales_data


class TestCleanSalesData(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
