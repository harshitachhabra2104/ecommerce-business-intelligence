# E-Commerce Business Intelligence & Revenue Optimization (Olist Brazil)

An end-to-end, industry-grade Business Intelligence portfolio project analyzing **99,441 real Brazilian marketplace orders** (2016–2018) from the [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Built to demonstrate production-style analytics engineering: data auditing, star-schema modeling, ANSI/PostgreSQL SQL, statistical Python analysis, interactive 5-page executive BI visualization, DAX documentation, and honest management storytelling.

---

## Business Problem & Objectives
Senior leadership (CEO, Sales, Marketing, Operations) needed a unified, mathematically trustworthy analytics layer to evaluate:
- Financial performance (Item Revenue vs. GMV vs. Payment Value—without fabricating profit or discount metrics)
- Product/category concentration and freight exposure
- True buyer repeat rates, RFM segmentation, and cohort retention
- Delivery SLA efficiency, regional delay risk, and association with customer review scores
- Payment behavior and installment patterns

> **Dataset License & Attribution:** Public anonymized dataset generously provided by Olist on Kaggle. Check Kaggle's dataset page for current license terms before commercial reuse. No raw Kaggle CSVs are committed to this repository.

---

## Tools & Architecture
- **Python 3.14:** `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`, `seaborn`, `openpyxl`, `unittest` (data audit, star-schema ETL, statistical tests, logistic regression, executed Jupyter notebook, Excel `.xlsx` scorecard, automated test suite)
- **SQL (ANSI / PostgreSQL 14+ / SQLite 3.35+):** 10 modular scripts, 28 business queries, verified in-memory via SQLite with 8/8 KPI cross-checks against Python
- **Excel:** 5-tab executive scorecard (`reports/olist_executive_scorecard.xlsx`) with live formulas (`SUM`, `AVERAGE`, `SUMIF`, `AVERAGEIF`, `COUNTIF`, `INDEX/MATCH`), conditional formatting & native charts
- **Interactive 5-Page Dashboard + Power BI Kit:** Self-contained HTML/CSS/SVG executive app (`dashboard/index.html`) + Star Schema CSV exports, 20 documented DAX measures, custom theme JSON & Power Query M guide (`powerbi/`)

```text
ecommerce-business-intelligence/
├── data/
│   ├── raw/                        # Place Kaggle CSVs here (git-ignored)
│   └── processed/                  # dashboard_data.json + star_schema/ CSVs
├── sql/
│   ├── 01_data_validation.sql      # Schema, PK, reconciliation, flags
│   ├── 02_business_kpis.sql        # Headline executive KPIs
│   ├── 03_revenue_analysis.sql     # MoM (LAG), running totals, YoY
│   ├── 04_product_analysis.sql     # Pareto, DENSE_RANK, reviews, freight
│   ├── 05_customer_analysis.sql    # Repeat rate, LTV, value tiers
│   ├── 06_seller_analysis.sql      # Top sellers & cancellation rates
│   ├── 07_geographic_analysis.sql  # State & macro-region metrics
│   ├── 08_delivery_analysis.sql    # SLA, delay vs review, cross-state gap
│   ├── 09_payment_analysis.sql     # Payment mix, installments, split pay
│   ├── 10_advanced_analysis.sql    # Market basket, ROW_NUMBER, LEAD gap
│   └── sql_verified_outputs.md     # Executed outputs & Python cross-check
├── python/
│   ├── phase1_data_audit.py
│   ├── phase2_build_star_schema.py
│   ├── phase3_run_sql.py
│   ├── phase4_stats_check.py
│   ├── build_dashboard_data.py
│   └── ecommerce_analysis.ipynb
├── dashboard/                      # Live 5-page interactive web BI dashboard
├── powerbi/dashboard_screenshots/  # Add .pbix & Power BI captures here
├── documentation/
│   ├── data_model.md               # Mermaid ER diagram & PBI relationships
│   ├── data_dictionary.md          # Column reference for all 9 star tables
│   └── dax_measures.md             # 20 documented DAX measures
├── reports/
│   ├── data_quality_report.md
│   ├── business_insights.md
│   ├── management_summary.md
│   ├── qa_validation_checklist.md
│   └── hiring_manager_review.md
└── README.md
```

---

## Visual Analytical Summary

![Monthly Orders and Item Revenue](documentation/charts/01_executive_revenue_orders.png)

![Category Pareto Concentration](documentation/charts/02_category_pareto.png)

![Delivery Delay vs Review Score](documentation/charts/03_delivery_delay_vs_review.png)

![Logistic Regression 1-Star Risk Drivers](documentation/charts/04_logistic_risk_drivers.png)

---

## Verified Key Findings
- **Scale & Growth:** **99,441 orders** | **96,096 unique buyers** (`customer_unique_id`) | **R$ 13.59M** Item Revenue | **R$ 15.84M** GMV | **R$ 16.01M** Payment Value (**+R$ 165.3K** diff vs GMV) | **+137.26% YoY** (Jan–Aug 2018 vs 2017 complete months).
- **Pareto Concentration:** **18 / 74 categories** and **544 / 3,095 sellers (17.58%)** generate **80%** of Item Revenue.
- **Retention Bottleneck:** Repeat buyer rate is only **3.12%** (`2,997` buyers; avg gap **86.5 days**). **High-Value Recent** + **Hibernating High-Value** RFM segments represent **58.1%** of revenue.
- **Delivery SLA vs. Reviews:** **8.11%** of valid delivered orders arrive late. On-time orders average **4.29 / 5** (**6.59%** 1-star) vs. late orders at **2.56 / 5** (**46.24%** 1-star; Mann-Whitney `p < 0.0001`, Bootstrap 95% CI `[1.692, 1.769]` stars).
- **Adjusted 1-Star Risk (Logistic Regression, `ROC-AUC = 0.760`):** Late delivery raises 1-star odds **`5.86×`** holding transit, price, freight share, item count, cross-state routing, and region constant; multi-item orders add **`1.47×`** per SD. Once delivery is controlled for, `Northeast` (`0.99×`) and `is_cross_state` (`1.02×`) carry near-zero residual effect.
- **Payment Mix:** Credit cards account for **78.34%** of payment value (avg **3.51** installments; `10x` orders average **R$ 415.09** vs. `1x` **R$ 95.87**).

### Automated QA Verification
Run `python tests/test_data_pipeline.py` — **13 / 13 unit & integration tests PASS** (cleaning helpers, 9 star-schema table row counts, PK uniqueness, 5-digit ZIP preservation, financial parity, Excel formulas/charts, executed notebook PNGs, logistic regression metrics, Power BI theme JSON, and dashboard cleanliness).

---

## How to Reproduce
1. Download the Olist dataset from Kaggle and point `RAW_DIR` in `python/phase1_data_audit.py`, `phase2_build_star_schema.py`, and `build_dashboard_data.py` to your local CSV folder.
2. Run in order:
   ```bash
   python python/phase1_data_audit.py
   python python/phase2_build_star_schema.py
   python python/phase3_run_sql.py
   python python/phase4_stats_check.py
   python python/build_dashboard_data.py
   ```
3. Serve the interactive dashboard locally:
   ```bash
   python -m http.server 8050 --bind 127.0.0.1 --directory dashboard
   ```
   Open `http://127.0.0.1:8050`.
4. To build the optional `.pbix` in Power BI Desktop, import `data/processed/star_schema/*.csv`, set `zip_code_prefix` to **Text**, configure relationships from `documentation/data_model.md`, and add formulas from `documentation/dax_measures.md`.

---

## Limitations
- No discount/coupon or COGS/unit-cost columns exist → no discount elasticity or net-profit claims.
- No carrier IDs, warehouse handling timestamps, or marketing channel attribution → associations are reported honestly without causal overclaiming.
- Complete reporting window is `2017-01` to `2018-08` (boundary months are partial).
