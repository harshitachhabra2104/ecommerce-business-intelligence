# Phase 2: Relational Star Schema Data Model — Olist E-Commerce BI

**Builder script:** `python/phase2_build_star_schema.py`  
**Output directory:** `data/processed/star_schema/`  
**Validation summary:** `data/processed/star_schema/phase2_validation_summary.json`

---

## 1. Why a Star Schema Instead of One Flat Table?

From Phase 1, we proved that an order can have:
- up to **21 items** (`9,803` multi-item orders) and multiple sellers (`1,278` orders)
- up to **29 payment rows** (`2,961` multi-payment orders)
- up to **3 review rows** (`547` multi-review orders; `202` with conflicting scores)

If you join `order_items`, `order_payments`, and `order_reviews` into a single flat table on `order_id`, a 3-item order paid by 2 vouchers and reviewed twice expands to `3 × 2 × 2 = 12 rows`, inflating revenue by 4× and payments by 6× (**fan-out multiplication**).

**Industry solution:** Model **4 separate fact tables**—each strictly at its own native grain—surrounded by **5 conformed dimension tables**.

---

## 2. Star Schema ER Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_ORDERS : "purchase_date_key (active)"
    DIM_DATE ||--o{ FACT_ORDER_ITEMS : "purchase_date_key (active)"
    DIM_DATE ||--o{ FACT_PAYMENTS : "purchase_date_key (active)"
    DIM_DATE ||--o{ FACT_REVIEWS : "review_creation_date_key (active)"

    DIM_CUSTOMERS ||--o{ FACT_ORDERS : "customer_id (1:1 in Olist)"
    DIM_CUSTOMERS ||--o{ FACT_ORDER_ITEMS : "customer_id"
    DIM_CUSTOMERS ||--o{ FACT_PAYMENTS : "customer_id"
    DIM_CUSTOMERS ||--o{ FACT_REVIEWS : "customer_id"

    DIM_PRODUCTS ||--o{ FACT_ORDER_ITEMS : "product_id"
    DIM_SELLERS ||--o{ FACT_ORDER_ITEMS : "seller_id"

    DIM_GEOLOCATION ||--o{ DIM_CUSTOMERS : "zip_code_prefix (LEFT)"
    DIM_GEOLOCATION ||--o{ DIM_SELLERS : "zip_code_prefix (LEFT)"

    FACT_ORDERS {
        string order_id PK
        string customer_id FK
        string purchase_date_key FK
        string delivered_date_key FK
        string estimated_date_key FK
        string order_status
        float actual_delivery_days
        float delivery_delay_days
        bool is_delivered_valid
        bool is_late_delivery
        bool is_complete_reporting_month
        bool is_timestamp_anomaly
    }

    FACT_ORDER_ITEMS {
        string order_id PK
        int order_item_id PK
        string product_id FK
        string seller_id FK
        string customer_id FK
        string purchase_date_key FK
        float price
        float freight_value
        float line_gmv
        bool is_free_shipping
    }

    FACT_PAYMENTS {
        string order_id PK
        int payment_sequential PK
        string customer_id FK
        string purchase_date_key FK
        string payment_type
        int payment_installments
        float payment_value
        bool is_not_defined
        bool is_installment_anomaly
    }

    FACT_REVIEWS {
        string review_id PK
        string order_id PK
        string customer_id FK
        string review_creation_date_key FK
        int review_score
        bool is_latest_for_order
        bool is_shared_review_id
    }

    DIM_CUSTOMERS {
        string customer_id PK
        string customer_unique_id
        string zip_code_prefix FK
        string customer_city
        string customer_state
        string customer_region
    }

    DIM_PRODUCTS {
        string product_id PK
        string product_category_en
        string product_category_pt
        float product_weight_g
        float volume_cm3
        bool is_category_missing
    }

    DIM_SELLERS {
        string seller_id PK
        string zip_code_prefix FK
        string seller_city
        string seller_state
        string seller_region
        bool is_city_malformed
        bool is_state_mismatch_vs_geo
    }

    DIM_GEOLOCATION {
        string zip_code_prefix PK
        float latitude_median
        float longitude_median
        string geo_city
        string geo_state
        string region
    }

    DIM_DATE {
        string date_key PK
        int year
        int quarter
        int month
        string year_month
        bool is_weekend
        bool is_complete_reporting_month
    }
```

---

## 3. Fact Table Grains & Safe Aggregation Rules

| Fact Table | Rows | Native Grain (PK) | Allowed Aggregations | Do NOT Do |
|---|---:|---|---|---|
| `FACT_ORDERS` | 99,441 | 1 row per `order_id` | `DISTINCTCOUNT(order_id)`, delivery SLA averages filtered on `is_delivered_valid = TRUE` | Do not sum item prices or payments directly from this table |
| `FACT_ORDER_ITEMS` | 112,650 | 1 row per `(order_id, order_item_id)` | `SUM(price)` (Item Revenue), `SUM(freight_value)`, `SUM(line_gmv)`, `COUNT(order_item_id)` (Units) | Do not divide `SUM(price)` by `COUNTROWS(FACT_ORDER_ITEMS)` for AOV—use `DISTINCTCOUNT(order_id)` |
| `FACT_PAYMENTS` | 103,886 | 1 row per `(order_id, payment_sequential)` | `SUM(payment_value)` (Total Payment Value), avg installments filtered on `is_installment_anomaly = FALSE` | Do not label `SUM(payment_value)` as "Product Revenue" |
| `FACT_REVIEWS` | 99,224 | 1 row per `(review_id, order_id)` | `AVERAGE(review_score)`; filter `is_latest_for_order = TRUE` (98,673 rows) for 1:1 order-level CSAT | Do not join directly to `FACT_ORDER_ITEMS` without aggregating first |

> **Important Customer Modeling Rule:** `DIM_CUSTOMERS` keeps 1 row per `customer_id` (99,441 rows) so it cleanly joins to all fact tables, **but** all buyer-count, repeat-rate, RFM, and cohort measures MUST aggregate by **`customer_unique_id`** (96,096 distinct buyers).

---

## 4. Power BI Relationship Configuration

| From (One Side) | To (Many Side) | Join Key | Cardinality | Cross-Filter | Status |
|---|---|---|---|---|---|
| `DIM_DATE` | `FACT_ORDERS` | `date_key → purchase_date_key` | `1:*` | Single | **Active** |
| `DIM_DATE` | `FACT_ORDERS` | `date_key → delivered_date_key` | `1:*` | Single | Inactive (`USERELATIONSHIP`) |
| `DIM_DATE` | `FACT_ORDERS` | `date_key → estimated_date_key` | `1:*` | Single | Inactive (`USERELATIONSHIP`) |
| `DIM_DATE` | `FACT_ORDER_ITEMS` | `date_key → purchase_date_key` | `1:*` | Single | **Active** |
| `DIM_DATE` | `FACT_PAYMENTS` | `date_key → purchase_date_key` | `1:*` | Single | **Active** |
| `DIM_DATE` | `FACT_REVIEWS` | `date_key → review_creation_date_key` | `1:*` | Single | **Active** |
| `DIM_CUSTOMERS` | `FACT_ORDERS` | `customer_id → customer_id` | `1:1` (model as `1:*` single) | Single | **Active** |
| `DIM_CUSTOMERS` | `FACT_ORDER_ITEMS` | `customer_id → customer_id` | `1:*` | Single | **Active** |
| `DIM_CUSTOMERS` | `FACT_PAYMENTS` | `customer_id → customer_id` | `1:*` | Single | **Active** |
| `DIM_CUSTOMERS` | `FACT_REVIEWS` | `customer_id → customer_id` | `1:*` | Single | **Active** |
| `DIM_PRODUCTS` | `FACT_ORDER_ITEMS` | `product_id → product_id` | `1:*` | Single | **Active** |
| `DIM_SELLERS` | `FACT_ORDER_ITEMS` | `seller_id → seller_id` | `1:*` | Single | **Active** |
| `DIM_GEOLOCATION` | `DIM_CUSTOMERS` | `zip_code_prefix → zip_code_prefix` | `1:*` | Single | **Active** (snowflake extension; or disable if using state/region only) |
| `DIM_GEOLOCATION` | `DIM_SELLERS` | `zip_code_prefix → zip_code_prefix` | `1:*` | Single | **Inactive** (avoid ambiguous paths; use `USERELATIONSHIP` when mapping seller coords) |

> **Data-Type Reminder for Power BI Import:** Explicitly set `zip_code_prefix` to **Text** (`"01310"`, not `1310`) in Power Query for `DIM_GEOLOCATION`, `DIM_CUSTOMERS`, and `DIM_SELLERS`.

---

## 5. Reconciliation & Quality Flags Verified (Phase 2 Build)

- **Exact Financial Match (Star Schema vs. Raw CSVs):**
  - `SUM(price)`: Raw `13,591,643.70` vs. Star `13,591,643.70` (diff: **`0.0000`**)
  - `SUM(freight_value)`: Raw `2,251,909.54` vs. Star `2,251,909.54` (diff: **`0.0000`**)
  - `SUM(payment_value)`: Raw `16,008,872.12` vs. Star `16,008,872.12` (diff: **`0.0000`**)
- **Geolocation Note:** 1,000,163 raw rows → 261,831 exact duplicates removed → 42 out-of-Brazil coordinates removed → collapsed cleanly to **19,010 valid unique 5-digit ZIP prefixes** (5 raw ZIP prefixes had *all* coordinates outside Brazil's bounding box).
- **Additive Quality Flags Preserved:** `1,382` orders flagged `is_timestamp_anomaly`, `6` `is_canceled_after_delivery`, `8` `is_delivered_missing_date`, `383` `is_free_shipping`, `4` `is_shipping_limit_anomaly` (year 2020), `3` `is_not_defined` payments, `2` `is_installment_anomaly` (`0` installments), `18` `is_city_malformed` sellers, `35` `is_state_mismatch_vs_geo` sellers, `610` `is_category_missing` products, `6` `is_weight_anomaly` products (4 zero/neg + 2 null).
