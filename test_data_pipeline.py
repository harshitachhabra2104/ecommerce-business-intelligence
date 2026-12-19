"""
Automated End-to-End QA & Unit Test Suite (stdlib unittest — zero extra deps)
Project: Olist E-Commerce Business Intelligence & Revenue Optimization

Covers:
  - Cleaning helper unit tests (normalize_city, clean_seller_city)
  - Star-schema existence, PK uniqueness, 5-digit ZIP preservation
  - Financial reconciliation parity (dashboard JSON vs star-schema CSVs)
  - Statistical & Logistic Regression summary sanity checks
  - Excel Executive Scorecard (.xlsx) sheets, live formulas & native charts
  - Jupyter Notebook (.ipynb) JSON validity, execution counts & embedded PNGs
  - Power BI custom theme JSON schema & 10 SQL script presence
"""

from pathlib import Path
import base64
import json
import sys
import unittest

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from phase2_build_star_schema import normalize_city, clean_seller_city

STAR = ROOT / "data" / "processed" / "star_schema"
DASH_JSON = ROOT / "data" / "processed" / "dashboard_data.json"
STATS_JSON = ROOT / "data" / "processed" / "advanced_stats_summary.json"
XLSX = ROOT / "reports" / "olist_executive_scorecard.xlsx"
NB = ROOT / "python" / "ecommerce_analysis.ipynb"
THEME = ROOT / "powerbi" / "olist_executive_theme.json"
SQL_DIR = ROOT / "sql"
DASH_HTML = ROOT / "dashboard" / "index.html"
DASH_JS = ROOT / "dashboard" / "data.js"


class TestCleaningHelpers(unittest.TestCase):
    def test_normalize_city_accents_and_spaces(self):
        self.assertEqual(normalize_city("  São   Paulo "), "sao paulo")
        self.assertEqual(normalize_city("Curitiba"), "curitiba")
        self.assertEqual(normalize_city(None), "unknown")
        self.assertEqual(normalize_city("   "), "unknown")

    def test_clean_seller_city_malformed(self):
        city, flag = clean_seller_city("vendas@creditparts.com.br")
        self.assertTrue(flag)
        self.assertEqual(city, "unknown_malformed")

        city2, flag2 = clean_seller_city("04482255")
        self.assertTrue(flag2)
        self.assertEqual(city2, "unknown_malformed")

        city3, flag3 = clean_seller_city("sao paulo / sao paulo")
        self.assertTrue(flag3)
        self.assertEqual(city3, "sao paulo")

        city4, flag4 = clean_seller_city("campinas")
        self.assertFalse(flag4)
        self.assertEqual(city4, "campinas")


class TestStarSchemaIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orders = pd.read_csv(STAR / "FACT_ORDERS.csv")
        cls.items = pd.read_csv(STAR / "FACT_ORDER_ITEMS.csv")
        cls.payments = pd.read_csv(STAR / "FACT_PAYMENTS.csv")
        cls.reviews = pd.read_csv(STAR / "FACT_REVIEWS.csv")
        cls.customers = pd.read_csv(STAR / "DIM_CUSTOMERS.csv", dtype={"zip_code_prefix": str})
        cls.sellers = pd.read_csv(STAR / "DIM_SELLERS.csv", dtype={"zip_code_prefix": str})
        cls.products = pd.read_csv(STAR / "DIM_PRODUCTS.csv")
        cls.geo = pd.read_csv(STAR / "DIM_GEOLOCATION.csv", dtype={"zip_code_prefix": str})
        cls.dates = pd.read_csv(STAR / "DIM_DATE.csv")
        cls.dash = json.loads(DASH_JSON.read_text(encoding="utf-8"))

    def test_all_nine_tables_non_empty(self):
        expected = {
            "orders": (self.orders, 99441),
            "items": (self.items, 112650),
            "payments": (self.payments, 103886),
            "reviews": (self.reviews, 99224),
            "customers": (self.customers, 99441),
            "sellers": (self.sellers, 3095),
            "products": (self.products, 32951),
            "geo": (self.geo, 19010),
            "dates": (self.dates, 852),
        }
        for name, (df, n) in expected.items():
            self.assertEqual(len(df), n, f"Row count mismatch on {name}")

    def test_primary_keys_unique(self):
        self.assertTrue(self.orders["order_id"].is_unique)
        self.assertFalse(self.items.duplicated(["order_id", "order_item_id"]).any())
        self.assertFalse(self.payments.duplicated(["order_id", "payment_sequential"]).any())
        self.assertFalse(self.reviews.duplicated(["review_id", "order_id"]).any())
        self.assertTrue(self.reviews.loc[self.reviews["is_latest_for_order"], "order_id"].is_unique)
        self.assertTrue(self.customers["customer_id"].is_unique)
        self.assertTrue(self.sellers["seller_id"].is_unique)
        self.assertTrue(self.products["product_id"].is_unique)
        self.assertTrue(self.geo["zip_code_prefix"].is_unique)
        self.assertTrue(self.dates["date_key"].is_unique)

    def test_zip_leading_zeros_preserved(self):
        self.assertTrue((self.customers["zip_code_prefix"].str.len() == 5).all())
        self.assertTrue((self.sellers["zip_code_prefix"].str.len() == 5).all())
        self.assertTrue((self.geo["zip_code_prefix"].str.len() == 5).all())

    def test_financial_reconciliation_vs_dashboard(self):
        k = self.dash["kpis"]
        self.assertAlmostEqual(float(self.items["price"].sum()), k["total_item_rev"], places=2)
        self.assertAlmostEqual(float(self.items["freight_value"].sum()), k["total_freight"], places=2)
        self.assertAlmostEqual(float(self.payments["payment_value"].sum()), k["total_payment_val"], places=2)
        self.assertEqual(int(self.customers["customer_unique_id"].nunique()), k["unique_customers"])
        self.assertEqual(int(self.orders["order_id"].nunique()), k["total_orders"])

    def test_geo_coordinates_within_brazil(self):
        self.assertTrue(self.geo["latitude_median"].between(-34.0, 5.5).all())
        self.assertTrue(self.geo["longitude_median"].between(-74.0, -34.0).all())


class TestPortfolioArtifacts(unittest.TestCase):
    def test_ten_sql_scripts_and_verified_outputs(self):
        scripts = sorted(SQL_DIR.glob("[0-9][0-9]_*.sql"))
        self.assertEqual(len(scripts), 10)
        self.assertTrue((SQL_DIR / "sql_verified_outputs.md").exists())
        out_text = (SQL_DIR / "sql_verified_outputs.md").read_text(encoding="utf-8")
        self.assertIn("MATCH", out_text)
        self.assertNotIn("MISMATCH", out_text)

    def test_excel_scorecard_sheets_formulas_and_charts(self):
        self.assertTrue(XLSX.exists())
        wb = openpyxl.load_workbook(XLSX, data_only=False)
        expected_sheets = ["Executive_Summary", "Monthly_Trend", "Category_Pareto", "State_SLA", "RFM_Payments"]
        self.assertEqual(wb.sheetnames, expected_sheets)

        formula_count = 0
        error_tokens = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A")
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                for val in row:
                    if isinstance(val, str):
                        if val.startswith("="):
                            formula_count += 1
                        for tok in error_tokens:
                            self.assertNotIn(tok, val, f"Error token {tok} found in sheet {ws.title}")

        self.assertGreater(formula_count, 100, "Expected rich live Excel formulas")
        self.assertGreaterEqual(len(wb["Monthly_Trend"]._charts), 1)
        self.assertGreaterEqual(len(wb["Category_Pareto"]._charts), 1)
        # Verify INDEX/MATCH lookup exists on Executive_Summary
        self.assertIn("INDEX(State_SLA!", str(wb["Executive_Summary"]["D12"].value))

    def test_jupyter_notebook_executed_with_images(self):
        self.assertTrue(NB.exists())
        nb = json.loads(NB.read_text(encoding="utf-8"))
        self.assertEqual(nb.get("nbformat"), 4)
        code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        self.assertGreaterEqual(len(code_cells), 6)
        img_count = 0
        for c in code_cells:
            self.assertIsNotNone(c.get("execution_count"))
            for out in c.get("outputs", []):
                if out.get("output_type") == "display_data" and "image/png" in out.get("data", {}):
                    raw = base64.b64decode(out["data"]["image/png"])
                    self.assertTrue(raw.startswith(b"\x89PNG"), "Invalid embedded PNG header")
                    img_count += 1
        self.assertEqual(img_count, 6)

    def test_advanced_stats_summary(self):
        st = json.loads(STATS_JSON.read_text(encoding="utf-8"))
        boot = st["bootstrap_ontime_minus_late"]
        self.assertLess(boot["ci_95_low"], boot["mean_gap"])
        self.assertGreater(boot["ci_95_high"], boot["mean_gap"])
        lr = st["logistic_regression_1star"]
        self.assertGreater(lr["test_roc_auc"], 0.70)
        self.assertGreater(lr["adjusted_or_is_late_binary"], 3.0)

    def test_powerbi_theme_json_schema(self):
        theme = json.loads(THEME.read_text(encoding="utf-8"))
        for key in ("name", "dataColors", "background", "foreground", "visualStyles"):
            self.assertIn(key, theme)
        self.assertEqual(theme["background"], "#F5F7FA")
        self.assertIn("#0B1F3A", theme["dataColors"])

    def test_dashboard_files_clean(self):
        self.assertTrue(DASH_HTML.exists())
        self.assertTrue(DASH_JS.exists())
        html = DASH_HTML.read_text(encoding="utf-8")
        # Ensure escaped R\$ regression does not return
        self.assertNotIn(r"R\$", html)
        self.assertIn("with_items_cnt", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
