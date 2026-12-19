# Phase 9: Validation & Quality Assurance Checklist

| # | QA Check | Result | Evidence / Verification Method |
|---:|---|---|---|
| 1 | All 9 raw CSV files loaded read-only & untouched | **PASS** | `python/phase1_data_audit.py` + `reports/data_quality_report.md` |
| 2 | Primary key uniqueness validated across all 9 star-schema tables | **PASS** | 10 / 10 assertions passed in `phase2_validation_summary.json` |
| 3 | Zero fan-out duplication (orders, items, payments, reviews kept at native grains) | **PASS** | `FACT_ORDERS` (99,441), `FACT_ORDER_ITEMS` (112,650), `FACT_PAYMENTS` (103,886), `FACT_REVIEWS` (99,224) |
| 4 | Financial reconciliation (Raw CSVs vs. Star Schema) | **PASS** | `price`, `freight_value`, `payment_value` all show **`0.0000`** diff |
| 5 | SQL vs. Python / Dashboard metric cross-check | **PASS** | 8 / 8 core KPIs matched with **`0.0`** diff in `sql/sql_verified_outputs.md` |
| 6 | Live 5-page dashboard visual & slicer QA | **PASS** | Verified in browser (`http://127.0.0.1:8050`); zero JS/console errors; caught & fixed multi-category AOV double-count (`98,666` orders, `R$ 137.75` AOV) and escaped `R\$` typo |
| 7 | Leading zeros preserved on Brazilian 5-digit ZIP codes | **PASS** | 100% of customer, seller, and geo ZIPs validated at length = 5 |
| 8 | Partial boundary months isolated from MoM/YoY claims | **PASS** | `is_complete_reporting_month` flag restricts growth claims to `2017-01`–`2018-08` |
| 9 | Missing business columns clearly disclosed | **PASS** | Explicitly noted absence of discount/coupon and COGS/unit cost columns |
| 10 | Automated unit & pipeline QA suite (`tests/test_data_pipeline.py`) | **PASS** | **13 / 13 tests passed** in 2.69s (cleaning helpers, PKs, ZIPs, reconciliation, Excel, notebook PNGs, stats, theme JSON, dashboard HTML) |
| 11 | Executed Jupyter notebook (`python/ecommerce_analysis.ipynb`) | **PASS** | Valid `nbformat 4` with execution counts & **6 embedded PNG plots** + Bootstrap 95% CI + Logistic Regression (`ROC-AUC = 0.7603`) |
| 12 | Excel executive scorecard (`reports/olist_executive_scorecard.xlsx`) | **PASS** | 5 styled sheets, 100+ live Excel formulas, `INDEX/MATCH` lookup, zero error tokens, 2 native charts |
| 13 | Executive charts embedded in `README.md` (`documentation/charts/*.png`) | **PASS** | 4 crisp PNG charts generated (219.2 KB total) & linked inside `README.md` |
| 14 | Native Power BI `.pbix` binary | **MANUAL (Not Installed)** | `PBIDesktop.exe` is not installed on this machine. Use `powerbi/olist_executive_theme.json` + `powerbi/power_query_m_scripts.md` + `documentation/dax_measures.md` once Power BI Desktop is available. |
| 15 | Local SQLite DB persisted on disk | **OPTIONAL (Disk)** | Scripts verified cleanly in-memory (`:memory:`). `C:` currently has `0.67 GB` free. |
| 16 | `review_id` & `seller_state` anomalies documented | **PASS** | `is_latest_for_order`, `is_shared_review_id`, `is_city_malformed`, `is_state_mismatch_vs_geo` flags preserved |

## Known Limitations
1. Slight rounding variance in late-order count: `7,826` unrounded raw timestamp comparison vs. `7,820` using 2-decimal rounded CSV `delivery_delay_days > 0` (both equal **8.11%**).
2. `Page 1` interactive **Unique Buyers** displays exact `96,096` when unfiltered, and labels filtered states/dates transparently as `Unique Buyers (Est.)` (cell-sum upper bound) because distinct buyer counts are non-additive across months/states in a pre-aggregated cube.
3. Category-filtered `Page 1` hides order-level `Avg Review Score` (`See P2`) rather than displaying a misleading cross-fact average.
4. No PostgreSQL instance was running locally; scripts `01`–`08` are pure ANSI SQL and scripts `09`–`10` note the 2 exact PostgreSQL syntax swaps (`LPAD` and `EXTRACT(EPOCH FROM ...)`).
