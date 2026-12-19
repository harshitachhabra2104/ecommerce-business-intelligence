-- ============================================================================
-- SCRIPT: 01_data_validation.sql
-- PHASE 3: SQL ANALYSIS — OLIST E-COMMERCE BI
-- PURPOSE: Validate star-schema row counts, PK uniqueness, FK integrity,
--          order status mix, and cross-table financial reconciliation.
-- DIALECT: ANSI SQL (SQLite 3.35+ / PostgreSQL 14+ compatible)
-- ============================================================================

-- Q0.1: Table row counts across the Star Schema
SELECT 'DIM_DATE' AS table_name, COUNT(*) AS row_count FROM dim_date
UNION ALL SELECT 'DIM_GEOLOCATION', COUNT(*) FROM dim_geolocation
UNION ALL SELECT 'DIM_CUSTOMERS', COUNT(*) FROM dim_customers
UNION ALL SELECT 'DIM_SELLERS', COUNT(*) FROM dim_sellers
UNION ALL SELECT 'DIM_PRODUCTS', COUNT(*) FROM dim_products
UNION ALL SELECT 'FACT_ORDERS', COUNT(*) FROM fact_orders
UNION ALL SELECT 'FACT_ORDER_ITEMS', COUNT(*) FROM fact_order_items
UNION ALL SELECT 'FACT_PAYMENTS', COUNT(*) FROM fact_payments
UNION ALL SELECT 'FACT_REVIEWS', COUNT(*) FROM fact_reviews;

-- Q0.2: Primary key uniqueness check on fact tables
SELECT 'FACT_ORDERS(order_id)' AS pk_check,
       COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_keys
FROM fact_orders
UNION ALL
SELECT 'FACT_ORDER_ITEMS(order_id, order_item_id)',
       COUNT(*) - COUNT(DISTINCT order_id || '|' || order_item_id)
FROM fact_order_items
UNION ALL
SELECT 'FACT_PAYMENTS(order_id, payment_sequential)',
       COUNT(*) - COUNT(DISTINCT order_id || '|' || payment_sequential)
FROM fact_payments
UNION ALL
SELECT 'FACT_REVIEWS(review_id, order_id)',
       COUNT(*) - COUNT(DISTINCT review_id || '|' || order_id)
FROM fact_reviews;

-- Q0.3: Cross-table reconciliation (Item Revenue vs Freight vs GMV vs Payments)
-- Business rule: Aggregate each fact table to order_id BEFORE joining to avoid fan-out.
WITH item_totals AS (
    SELECT order_id,
           SUM(price) AS item_rev,
           SUM(freight_value) AS freight_val,
           SUM(price + freight_value) AS gmv
    FROM fact_order_items
    GROUP BY order_id
),
pay_totals AS (
    SELECT order_id,
           SUM(payment_value) AS payment_val
    FROM fact_payments
    GROUP BY order_id
)
SELECT
    COUNT(*) AS orders_with_items,
    ROUND(SUM(i.item_rev), 2) AS total_item_revenue,
    ROUND(SUM(i.freight_val), 2) AS total_freight,
    ROUND(SUM(i.gmv), 2) AS total_gmv,
    ROUND(SUM(COALESCE(p.payment_val, 0)), 2) AS payments_on_item_orders,
    SUM(CASE WHEN p.order_id IS NOT NULL AND ABS(p.payment_val - i.gmv) <= 0.01 THEN 1 ELSE 0 END) AS exact_match_orders,
    SUM(CASE WHEN p.order_id IS NOT NULL AND ABS(p.payment_val - i.gmv) > 0.01 THEN 1 ELSE 0 END) AS mismatch_orders
FROM item_totals i
LEFT JOIN pay_totals p ON i.order_id = p.order_id;

-- Q0.4: Data quality flag audit summary
SELECT
    SUM(CASE WHEN is_timestamp_anomaly = 1 THEN 1 ELSE 0 END) AS timestamp_anomalies,
    SUM(CASE WHEN is_canceled_after_delivery = 1 THEN 1 ELSE 0 END) AS canceled_after_delivery,
    SUM(CASE WHEN is_delivered_missing_date = 1 THEN 1 ELSE 0 END) AS delivered_missing_date,
    SUM(CASE WHEN has_items = 0 THEN 1 ELSE 0 END) AS orders_without_items,
    SUM(CASE WHEN has_payments = 0 THEN 1 ELSE 0 END) AS orders_without_payments,
    SUM(CASE WHEN has_reviews = 0 THEN 1 ELSE 0 END) AS orders_without_reviews
FROM fact_orders;
