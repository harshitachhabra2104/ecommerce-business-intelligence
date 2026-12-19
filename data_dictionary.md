# Data Dictionary — Olist Star Schema (`data/processed/star_schema/`)

> All monetary values are in **Brazilian Real (BRL, `R$`)**. No discount/coupon or COGS/unit cost columns exist in the source dataset.

---

## `DIM_DATE` (852 rows | PK: `date_key`)
| Column | Type | Description |
|---|---|---|
| `date_key` | Text (`YYYY-MM-DD`) | Primary key calendar date (`2016-09-01` to `2018-12-31`) |
| `year` | Integer | Calendar year (2016–2018) |
| `quarter` | Integer | Calendar quarter (1–4) |
| `year_quarter` | Text | Formatted label e.g. `2018-Q2` |
| `month` | Integer | Month number (1–12) |
| `month_name` | Text | Full month name |
| `month_short` | Text | 3-letter month name |
| `year_month` | Text | Sortable `YYYY-MM` period |
| `day_of_month` | Integer | Day of month (1–31) |
| `day_of_week_num` | Integer | ISO day of week (`1=Monday` … `7=Sunday`) |
| `day_of_week_name` | Text | Weekday name |
| `is_weekend` | Boolean | `True` for Saturday/Sunday |
| `is_complete_reporting_month` | Boolean | `True` for the 20 continuous complete months (`2017-01` to `2018-08`) |

## `DIM_GEOLOCATION` (19,010 rows | PK: `zip_code_prefix`)
| Column | Type | Description |
|---|---|---|
| `zip_code_prefix` | Text (5 digits) | First 5 digits of Brazilian CEP (leading zeros preserved) |
| `latitude_median` | Float | Median latitude after deduplication & Brazil bounds filtering |
| `longitude_median` | Float | Median longitude after deduplication & Brazil bounds filtering |
| `geo_city` | Text | Mode normalized ASCII city name |
| `geo_state` | Text (2 chars) | Mode 2-letter Brazilian state code (UF) |
| `source_coord_count` | Integer | Number of valid source coordinate rows collapsed |
| `region` | Text | Brazilian macro-region (`Southeast`, `South`, `Northeast`, `Center-West`, `North`) |

## `DIM_CUSTOMERS` (99,441 rows | PK: `customer_id`)
| Column | Type | Description |
|---|---|---|
| `customer_id` | Text | Order-specific customer proxy (**1:1 with orders; do NOT use for repeat rate**) |
| `customer_unique_id` | Text | Persistent buyer ID (**96,096 unique buyers** — use for repeat rate, RFM, cohorts) |
| `zip_code_prefix` | Text (5 digits) | FK to `DIM_GEOLOCATION` (text!) |
| `customer_city` | Text | Standardized ASCII lowercase city name |
| `customer_state` | Text (2 chars) | 2-letter state code (UF) |
| `customer_region` | Text | Macro-region |
| `has_geo_match` | Boolean | Whether `zip_code_prefix` exists in `DIM_GEOLOCATION` |

## `DIM_SELLERS` (3,095 rows | PK: `seller_id`)
| Column | Type | Description |
|---|---|---|
| `seller_id` | Text | Unique merchant identifier |
| `zip_code_prefix` | Text (5 digits) | FK to `DIM_GEOLOCATION` (text!) |
| `seller_city` | Text | Standardized city name (`unknown_malformed` for email/numeric entries) |
| `seller_state` | Text (2 chars) | Seller-reported state code (UF) |
| `seller_region` | Text | Macro-region |
| `has_geo_match` | Boolean | Whether `zip_code_prefix` exists in `DIM_GEOLOCATION` |
| `is_city_malformed` | Boolean | Flag for 18 source entries containing `@`, `/`, `\`, or digits |
| `is_state_mismatch_vs_geo` | Boolean | Flag for 35 sellers whose state disagrees with geolocation ZIP mode |

## `DIM_PRODUCTS` (32,951 rows | PK: `product_id`)
| Column | Type | Description |
|---|---|---|
| `product_id` | Text | Unique product SKU identifier |
| `product_category_en` | Text | English category name (includes 2 manual translations + `'unknown'` for 610 nulls) |
| `product_category_pt` | Text | Original Portuguese category name (`'unknown'` if null) |
| `product_name_length` | Float | Character count of product name (raw typo `lenght` fixed) |
| `product_description_length` | Float | Character count of description (raw typo `lenght` fixed) |
| `product_photos_qty` | Float | Number of published listing photos |
| `product_weight_g` | Float | Product weight in grams |
| `product_length_cm` | Float | Length in cm |
| `product_height_cm` | Float | Height in cm |
| `product_width_cm` | Float | Width in cm |
| `volume_cm3` | Float | Derived cubic volume (`length × height × width`) |
| `is_category_missing` | Boolean | `True` for 610 products missing category metadata |
| `is_manual_translation` | Boolean | `True` for `pc_gamer` (3) & `portateis_cozinha_e_preparadores_de_alimentos` (10) |
| `is_weight_anomaly` | Boolean | `True` for 6 products with null or `<= 0` weight |

## `FACT_ORDERS` (99,441 rows | Grain: 1 row per `order_id`)
| Column | Type | Description |
|---|---|---|
| `order_id` | Text | PK unique order ID |
| `customer_id` | Text | FK to `DIM_CUSTOMERS` |
| `order_status` | Text | Lifecycle status (`delivered`, `shipped`, `canceled`, `unavailable`, `invoiced`, `processing`, `created`, `approved`) |
| `order_purchase_timestamp` | Datetime | Order placed timestamp |
| `order_approved_at` | Datetime | Payment approval timestamp (160 nulls) |
| `order_delivered_carrier_date` | Datetime | Carrier hand-off timestamp (1,783 nulls) |
| `order_delivered_customer_date` | Datetime | Customer receipt timestamp (2,965 nulls) |
| `order_estimated_delivery_date` | Datetime | Promised delivery timestamp |
| `purchase_date_key` | Text | Active FK to `DIM_DATE` |
| `delivered_date_key` | Text | Inactive role-playing FK to `DIM_DATE` |
| `estimated_date_key` | Text | Inactive role-playing FK to `DIM_DATE` |
| `is_complete_reporting_month` | Boolean | `True` if purchased in `2017-01`–`2018-08` |
| `actual_delivery_days` | Float | `(delivered - purchase)` in days (valid delivered orders only) |
| `estimated_delivery_days` | Float | `(estimated - purchase)` in days (valid delivered orders only) |
| `delivery_delay_days` | Float | `(delivered - estimated)` in days (`>0` = late, `<0` = early) |
| `is_delivered_valid` | Boolean | `order_status='delivered'` AND non-null delivery date (`96,470`) |
| `is_late_delivery` | Boolean | `True` when `delivery_delay_days > 0` (`7,826` orders) |
| `is_canceled_after_delivery` | Boolean | Flag for 6 canceled orders with a delivery date |
| `is_delivered_missing_date` | Boolean | Flag for 8 delivered orders missing delivery date |
| `is_timestamp_anomaly` | Boolean | Flag for out-of-sequence intermediate timestamps (`1,382` orders) |
| `has_items` / `has_payments` / `has_reviews` | Boolean | Coverage flags across related facts |

## `FACT_ORDER_ITEMS` (112,650 rows | PK: `order_id, order_item_id`)
| Column | Type | Description |
|---|---|---|
| `order_id` | Text | Composite PK & order reference |
| `order_item_id` | Integer | Sequential item number inside order (1..21) |
| `product_id` | Text | FK to `DIM_PRODUCTS` |
| `seller_id` | Text | FK to `DIM_SELLERS` |
| `shipping_limit_date` | Datetime | Seller carrier handoff deadline |
| `price` | Float | Item price in BRL (excl. freight) — **Item Revenue** |
| `freight_value` | Float | Shipping fee allocated to item in BRL |
| `line_gmv` | Float | `price + freight_value` |
| `freight_share_pct` | Float | `freight_value / line_gmv × 100` |
| `is_free_shipping` | Boolean | `True` for 383 items with `freight_value = 0` |
| `is_shipping_limit_anomaly` | Boolean | `True` for 4 items with year-2020 deadlines |
| `purchase_date_key` | Text | Active FK to `DIM_DATE` |
| `customer_id` | Text | FK to `DIM_CUSTOMERS` |

## `FACT_PAYMENTS` (103,886 rows | PK: `order_id, payment_sequential`)
| Column | Type | Description |
|---|---|---|
| `order_id` | Text | Composite PK & order reference |
| `payment_sequential` | Integer | Payment sequence number per order (1..29) |
| `payment_type` | Text | `credit_card`, `boleto`, `voucher`, `debit_card`, `not_defined` |
| `payment_installments` | Integer | Number of installments chosen |
| `payment_value` | Float | Transaction payment value in BRL (**≠ Item Revenue**) |
| `is_not_defined` | Boolean | Flag for 3 `not_defined` rows (all R$ 0.00) |
| `is_zero_value` | Boolean | Flag for 9 zero-value rows |
| `is_installment_anomaly` | Boolean | Flag for 2 credit-card rows with `0` installments |
| `purchase_date_key` | Text | Active FK to `DIM_DATE` |
| `customer_id` | Text | FK to `DIM_CUSTOMERS` |

## `FACT_REVIEWS` (99,224 rows | PK: `review_id, order_id`)
| Column | Type | Description |
|---|---|---|
| `review_id` | Text | Survey ID (NOT globally unique by itself!) |
| `order_id` | Text | Order reference (547 orders have 2–3 reviews) |
| `review_score` | Integer | Satisfaction score (`1`–`5`, valid range only) |
| `review_comment_title` | Text | Optional trimmed title (`88.34%` null) |
| `review_comment_message` | Text | Optional trimmed comment (`58.70%` null) |
| `review_creation_date` | Datetime | Survey email sent date |
| `review_answer_timestamp` | Datetime | Customer response timestamp |
| `review_creation_date_key` | Text | Active FK to `DIM_DATE` |
| `has_comment_message` | Boolean | `True` when customer wrote text feedback |
| `is_latest_for_order` | Boolean | `True` for exactly 1 latest review per order (`98,673` orders) |
| `is_shared_review_id` | Boolean | `True` for `1,603` rows sharing a `review_id` across orders |
| `customer_id` | Text | FK to `DIM_CUSTOMERS` |
| `purchase_date_key` | Text | Order purchase date reference |
