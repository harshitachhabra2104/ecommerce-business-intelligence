-- ============================================================================
-- SCRIPT: 02_business_kpis.sql
-- PURPOSE: Executive headline KPIs answering core CEO & Board questions.
-- ============================================================================

-- Q1, Q2, Q3, Q21: Total orders, total item value, GMV, AOV, avg items per order
WITH order_item_agg AS (
    SELECT
        order_id,
        COUNT(*) AS items_in_order,
        SUM(price) AS order_item_rev,
        SUM(freight_value) AS order_freight,
        SUM(price + freight_value) AS order_gmv
    FROM fact_order_items
    GROUP BY order_id
),
order_summary AS (
    SELECT
        COUNT(DISTINCT o.order_id) AS total_orders,
        COUNT(DISTINCT CASE WHEN o.order_status = 'delivered' THEN o.order_id END) AS delivered_orders,
        COUNT(DISTINCT CASE WHEN o.order_status = 'canceled' THEN o.order_id END) AS canceled_orders,
        COUNT(DISTINCT c.customer_unique_id) AS unique_buyers
    FROM fact_orders o
    INNER JOIN dim_customers c ON o.customer_id = c.customer_id
)
SELECT
    os.total_orders,
    os.delivered_orders,
    ROUND(100.0 * os.delivered_orders / os.total_orders, 2) AS delivered_pct,
    os.canceled_orders,
    ROUND(100.0 * os.canceled_orders / os.total_orders, 2) AS canceled_pct,
    os.unique_buyers,
    COUNT(oi.order_id) AS orders_with_items,
    SUM(oi.items_in_order) AS total_units_sold,
    ROUND(1.0 * SUM(oi.items_in_order) / COUNT(oi.order_id), 3) AS avg_items_per_order,
    ROUND(SUM(oi.order_item_rev), 2) AS total_item_revenue,
    ROUND(SUM(oi.order_freight), 2) AS total_freight_value,
    ROUND(SUM(oi.order_gmv), 2) AS total_gmv,
    ROUND(AVG(oi.order_item_rev), 2) AS aov_item_revenue,
    ROUND(AVG(oi.order_gmv), 2) AS aov_gmv
FROM order_summary os
CROSS JOIN order_item_agg oi
GROUP BY os.total_orders, os.delivered_orders, os.canceled_orders, os.unique_buyers;

-- Q10, Q11, Q12: Freight, delivery duration, late rate & payment total (separate grain)
SELECT
    (SELECT ROUND(AVG(freight_value), 2) FROM fact_order_items) AS avg_freight_per_item,
    (SELECT ROUND(SUM(payment_value), 2) FROM fact_payments) AS total_payment_value,
    (SELECT ROUND(AVG(review_score), 2) FROM fact_reviews WHERE is_latest_for_order = 1) AS avg_review_score_dedup,
    ROUND(AVG(CASE WHEN is_delivered_valid = 1 THEN actual_delivery_days END), 2) AS avg_delivery_days,
    ROUND(AVG(CASE WHEN is_delivered_valid = 1 THEN estimated_delivery_days END), 2) AS avg_estimated_days,
    ROUND(100.0 * SUM(CASE WHEN is_delivered_valid = 1 AND is_late_delivery = 1 THEN 1 ELSE 0 END)
          / NULLIF(SUM(CASE WHEN is_delivered_valid = 1 THEN 1 ELSE 0 END), 0), 2) AS late_delivery_pct
FROM fact_orders;

-- Order status breakdown
SELECT
    order_status,
    COUNT(*) AS orders,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_orders), 2) AS pct_of_orders
FROM fact_orders
GROUP BY order_status
ORDER BY orders DESC;
