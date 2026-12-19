# Phase 1: Data Quality Audit Report — Olist Brazilian E-Commerce Dataset

**Source directory:** `d:\dekstop\WORKSPACE\DATA SCIENCE ROADMAP '\archive` (all 9 raw CSV files inspected read-only; raw data preserved unmodified)  
**Audit script:** `python/phase1_data_audit.py`  
**Machine-readable results:** `python/phase1_audit_results.json`  
**Main purchase timestamp range:** `2016-09-04 21:15:19` to `2018-10-17 17:30:18` (20 complete continuous months: `2017-01` to `2018-08`)

---

## 1. File Inventory & Schema Profile

| Table | File | Rows | Cols | Exact Dups | Expected Primary Key | PK Unique? |
|---|---|---:|---:|---:|---|---|
| `orders` | `olist_orders_dataset.csv` | 99,441 | 8 | 0 | `order_id` | Yes |
| `order_items` | `olist_order_items_dataset.csv` | 112,650 | 7 | 0 | `(order_id, order_item_id)` | Yes |
| `order_payments` | `olist_order_payments_dataset.csv` | 103,886 | 5 | 0 | `(order_id, payment_sequential)` | Yes |
| `order_reviews` | `olist_order_reviews_dataset.csv` | 99,224 | 7 | 0 | `(review_id, order_id)` | Yes* |
| `customers` | `olist_customers_dataset.csv` | 99,441 | 5 | 0 | `customer_id` | Yes† |
| `sellers` | `olist_sellers_dataset.csv` | 3,095 | 4 | 0 | `seller_id` | Yes |
| `products` | `olist_products_dataset.csv` | 32,951 | 9 | 0 | `product_id` | Yes |
| `geolocation` | `olist_geolocation_dataset.csv` | 1,000,163 | 5 | 261,831 | None (many coords/ZIP) | No |
| `category_translation` | `product_category_name_translation.csv` | 71 | 2 | 0 | `product_category_name` | Yes |

\* `review_id` alone is **not** unique (98,410 distinct values; 814 duplicate rows; 1,603 rows share 789 `review_id`s across 1,412 orders). `order_id` alone is also **not** unique (547 orders have 2–3 reviews; 202 orders have conflicting `review_score`s).  
† `customer_id` is unique **per order** (99,441 rows = 99,441 orders). Actual buyers are identified by `customer_unique_id` (**96,096 distinct buyers**; **2,997** placed >1 order; max **17 orders**).

---

## 2. Executive Data Quality Summary Table

| Check | Result (Verified Actual Count) | Action Taken / Planned Treatment |
|---|---|---|
| **Missing values — `orders`** | `order_approved_at`: 160 (0.16%); `order_delivered_carrier_date`: 1,783 (1.79%); `order_delivered_customer_date`: 2,965 (2.98%). Most belong to non-delivered statuses, **but** 8 `delivered` orders lack `order_delivered_customer_date`, 2 lack carrier date, and 14 lack approval date. | **Do not impute dates.** Flag `delivered` rows missing delivery dates and exclude them from delivery-duration/on-time rate denominators. |
| **Missing values — `order_reviews`** | `review_comment_title`: 87,656 nulls (88.34%) + 2 whitespace-only; `review_comment_message`: 58,247 nulls (58.70%) + 27 whitespace-only. | Optional free-text fields. Trim whitespace-only to NULL/empty; retain all 99,224 rows for score analysis. |
| **Missing values — `products`** | 610 products (1.85%) missing `product_category_name`, `product_name_lenght`, `product_description_lenght`, and `product_photos_qty`. 2 products (0.01%) missing weight/length/height/width. | Impute category as `'unknown'` for BI grouping so revenue is never dropped; keep numeric dimensions NULL (do not impute zero). Fix typo columns (`lenght` → `length`) in processed/SQL layer. |
| **Missing translations** | 13 products have Portuguese categories absent from `product_category_name_translation.csv`: `portateis_cozinha_e_preparadores_de_alimentos` (10) and `pc_gamer` (3). | Add explicit mappings (`small_appliances_kitchen_food_prep`, `pc_gamer`) in cleaning/dimension layer; document in data dictionary. |
| **Exact duplicates** | 0 exact duplicates in 8 of 9 tables. **`geolocation` has 261,831 exact duplicate rows** (26.18% of 1,000,163 rows). | Deduplicate `geolocation` and aggregate to 1 row per 5-digit `zip_code_prefix` (median lat/lng to resist bad coordinates) in Phase 2. |
| **Key integrity (core FKs)** | 0 orphan rows across `orders → customers`, `order_items → orders/products/sellers`, `order_payments → orders`, `order_reviews → orders`. | Core relational integrity is clean. |
| **Key integrity (zip prefixes)** | 278 customer rows (157 unique ZIP prefixes) and 7 seller rows (7 unique ZIP prefixes) have no match in `geolocation`. | Use `LEFT JOIN` to `DIM_GEOLOCATION` so no customers, sellers, or orders are dropped; coordinates stay NULL when missing. |
| **Reverse coverage gaps** | 775 orders have no items (`unavailable`: 603, `canceled`: 164, `created`: 5, `invoiced`: 2, `shipped`: 1; 0 `delivered`). 1 `delivered` order (`bfbd0f9bdef84302105ad712db648a6c`, `2016-09-15`) has no payment row. 768 orders have no review (incl. 646 `delivered`). | Document clearly; use `LEFT JOIN` and status-specific filters when calculating revenue, payment, delivery, and review KPIs. |
| **Invalid/inconsistent dates** | `carrier < purchase`: 166; `carrier < approved`: 1,359; `customer < carrier`: 23; `customer < approved`: 61; `approved < purchase`: 0; `customer < purchase`: 0; `estimated < purchase`: 0; `review_answer < review_creation`: 0. 6 `canceled` orders have a non-null `order_delivered_customer_date`. 4 `order_items` have `shipping_limit_date` in Feb–Apr 2020. | Do **not** alter raw timestamps. Add boolean quality flags (`is_timestamp_anomaly`, `is_canceled_after_delivery`); exclude anomalous negative transit segments from stage-level SLA averages and document impact. |
| **Partial boundary months** | `2016-09`: 4 orders; `2016-12`: 1 order; `2018-09`: 16 orders; `2018-10`: 4 orders (and 0 orders in `2016-11`). | Restrict MoM/YoY trend charts and growth rates to the **20 complete months (`2017-01` to `2018-08`)**; keep full range in raw facts with a filter/flag. |
| **Zero/negative values** | 0 negative values across `price`, `freight_value`, `payment_value`, `payment_installments`. `price == 0`: 0. `freight == 0`: 383 items (free shipping/promo). `payment == 0`: 9 rows (6 `voucher`, 3 `not_defined`). `payment_installments == 0`: 2 `credit_card` rows (`payment_sequential = 2`, R$58.69 & R$129.94). `product_weight_g <= 0`: 4 products. | Keep `freight == 0` and `voucher == 0` (valid business cases). Flag `payment_type == 'not_defined'` (3 rows), `payment_installments == 0` (2 rows), and `product_weight_g <= 0` (4 rows) for exclusion only in metrics where they distort calculations (e.g., installment averages, shipping weight regressions). |
| **Outliers (IQR method)** | Heavy right skew across monetary metrics: `price` median R$74.99 vs mean R$120.65, max R$6,735.00 (8,427 / 7.48% > IQR upper R$277.40). `freight_value` median R$16.26 vs mean R$19.99, max R$409.68 (12,134 / 10.77% outside IQR bounds). `payment_value` max R$13,664.08 (`03caa2c082116e1d31e67e9ae3700499`, verified as 8 items × R$1,680 + R$224.08 freight). | **Retain legitimate high-value outliers** (they represent real revenue). Report **both mean and median** (plus P99) in EDA and Power BI narratives. |
| **Geolocation multiplicity & bounds** | 19,015 unique ZIP prefixes across 1,000,163 rows; 17,972 prefixes have multiple rows (median 29, max 1,146). **42 rows** fall outside Brazil bounding box (lat `[-34, 5.5]`, lng `[-74, -34]`). | Filter out-of-Brazil coordinates **before** computing median lat/lng per ZIP prefix. |
| **Text / state anomalies** | **18 sellers** have malformed `seller_city` values (containing `/`, `\`, `@`, or digits—e.g. `vendas@creditparts.com.br`, `04482255`). **35 sellers** have `seller_state` mismatch vs geolocation mode state (0 mismatches for customers). ZIP prefixes preserve all 5 digits (leading zeros intact when loaded as `str`). | Standardize city strings (strip accents/casing/state suffixes) in Phase 2/4; always load ZIP prefixes as **text**, never integers. Flag 35 seller state mismatches; verify before mapping seller states. |
| **Join fan-out risk** | 9,803 orders have >1 item (max 21); 1,278 orders have >1 seller; 2,961 orders have >1 payment row (max 29); 547 orders have >1 review (max 3). | **Critical modeling rule:** Never join `order_items`, `order_payments`, and `order_reviews` directly on `order_id` in one flat table. Model separate fact tables at each table's native grain (Phase 2). |
| **Missing business fields** | **No discount/coupon column** and **no COGS/unit cost column** exist in any of the 9 files. | Explicitly state limitation: do **not** claim discount impact (only voucher payment usage) and do **not** calculate product profit/margin. Distinguish Item Value, GMV (`price + freight`), and Payment Value. |

---

## 3. Order Status Distribution (`olist_orders_dataset.csv`)

| `order_status` | Orders | % of Total |
|---|---:|---:|
| `delivered` | 96,478 | 97.02% |
| `shipped` | 1,107 | 1.11% |
| `canceled` | 625 | 0.63% |
| `unavailable` | 609 | 0.61% |
| `invoiced` | 314 | 0.32% |
| `processing` | 301 | 0.30% |
| `created` | 5 | 0.01% |
| `approved` | 2 | <0.01% |
| **Total** | **99,441** | **100.00%** |

---

## 4. Revenue vs. Payment Reconciliation (Cross-Table Sanity Check)

| Metric | Value (BRL / Count) |
|---|---:|
| `SUM(order_items.price)` (all rows) | R$ 13,591,643.70 |
| `SUM(order_items.freight_value)` (all rows) | R$ 2,251,909.54 |
| `SUM(price + freight_value)` (GMV, all item rows) | R$ 15,843,553.24 |
| `SUM(order_payments.payment_value)` (all rows) | R$ 16,008,872.12 |
| Difference (`payments − (price + freight)`) | **+R$ 165,318.88** |
| Orders present in both `order_items` and `order_payments` | 98,665 |
| Orders matching within R$ 0.01 | 98,362 (99.69%) |
| Orders differing by > R$ 0.01 | 303 (249 differ by > R$ 1.00) |

> **Why this matters:** In finance and BI, reporting `SUM(payment_value)` as "Product Revenue" overstates revenue by ~R$2.42M (freight + installment/interest/status differences across unshipped orders). All three metrics—**Item Revenue**, **GMV (`price + freight`)**, and **Total Payment Value**—will be tracked separately and labeled clearly.

---

## 5. Payment Types & Review Score Distributions

**Payment rows (`order_payments`, n = 103,886):**
- `credit_card`: 76,795 (73.92%)
- `boleto`: 19,784 (19.04%)
- `voucher`: 5,775 (5.56%)
- `debit_card`: 1,529 (1.47%)
- `not_defined`: 3 (<0.01%, all R$ 0.00)

**Review scores (`order_reviews`, n = 99,224; valid range 1–5 only):**
- Score 5: 57,328 (57.78%)
- Score 4: 19,142 (19.29%)
- Score 3: 8,179 (8.24%)
- Score 2: 3,151 (3.18%)
- Score 1: 11,424 (11.51%)

---

## 6. Key Analytical Decisions Carried Into Phase 2 (Data Modeling)

1. Keep `data/raw/` untouched and read-only (reference source folder directly to avoid duplicating ~126 MB of raw CSVs in Git).
2. Build `DIM_GEOLOCATION` at 1 row per 5-digit `zip_code_prefix` after dropping exact duplicates and out-of-Brazil coordinates.
3. Preserve `customer_unique_id` inside `DIM_CUSTOMERS` to enable accurate repeat-buyer and RFM analysis (never measure repeat rate using `customer_id`).
4. Model 4 separate fact tables (`FACT_ORDERS`, `FACT_ORDER_ITEMS`, `FACT_PAYMENTS`, `FACT_REVIEWS`) at their native grains to prevent fan-out duplication.
5. Retain all legitimate high-value orders and label `2017-01` through `2018-08` as the complete-month reporting window in `DIM_DATE`.
