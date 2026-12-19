-- ============================================================================
-- SCRIPT: 07_geographic_analysis.sql
-- PURPOSE: Revenue, order behavior, freight burden, and SLA by state & region.
-- ============================================================================

-- Q9: Top 15 states by Item Revenue with share, AOV, freight %, and late delivery %
WITH state_items AS (
    SELECT
        c.customer_state,
        c.customer_region,
        SUM(oi.price) AS item_rev,
        SUM(oi.freight_value) AS freight_val,
        COUNT(*) AS units_sold,
        COUNT(DISTINCT oi.order_id) AS orders_with_items
    FROM fact_order_items oi
    INNER JOIN dim_customers c ON oi.customer_id = c.customer_id
    GROUP BY c.customer_state, c.customer_region
),
state_orders AS (
    SELECT
        c.customer_state,
        COUNT(DISTINCT c.customer_unique_id) AS unique_buyers,
        COUNT(DISTINCT o.order_id) AS total_orders,
        AVG(CASE WHEN o.is_delivered_valid = 1 THEN o.actual_delivery_days END) AS avg_deliv_days,
        100.0 * SUM(CASE WHEN o.is_delivered_valid = 1 AND o.is_late_delivery = 1 THEN 1 ELSE 0 END)
            / NULLIF(SUM(CASE WHEN o.is_delivered_valid = 1 THEN 1 ELSE 0 END), 0) AS late_rate_pct
    FROM fact_orders o
    INNER JOIN dim_customers c ON o.customer_id = c.customer_id
    GROUP BY c.customer_state
)
SELECT
    si.customer_state AS state,
    si.customer_region AS region,
    so.unique_buyers,
    so.total_orders,
    ROUND(si.item_rev, 2) AS item_revenue,
    ROUND(100.0 * si.item_rev / SUM(si.item_rev) OVER (), 2) AS pct_revenue,
    ROUND(si.item_rev / NULLIF(si.orders_with_items, 0), 2) AS aov_item,
    ROUND(100.0 * si.freight_val / NULLIF(si.item_rev + si.freight_val, 0), 2) AS freight_burden_pct,
    ROUND(so.avg_deliv_days, 2) AS avg_deliv_days,
    ROUND(so.late_rate_pct, 2) AS late_rate_pct
FROM state_items si
INNER JOIN state_orders so ON si.customer_state = so.customer_state
ORDER BY si.item_rev DESC
LIMIT 15;

-- Q22: Regional comparison (Macro-region behavior & operational performance)
WITH reg_items AS (
    SELECT
        c.customer_region,
        SUM(oi.price) AS item_rev,
        SUM(oi.freight_value) AS freight_val,
        COUNT(DISTINCT oi.order_id) AS ord_with_items
    FROM fact_order_items oi
    INNER JOIN dim_customers c ON oi.customer_id = c.customer_id
    GROUP BY c.customer_region
),
reg_orders AS (
    SELECT
        c.customer_region,
        COUNT(DISTINCT c.customer_unique_id) AS unique_buyers,
        COUNT(DISTINCT o.order_id) AS orders,
        AVG(lr.review_score) AS avg_review,
        AVG(CASE WHEN o.is_delivered_valid = 1 THEN o.actual_delivery_days END) AS avg_deliv_days,
        100.0 * SUM(CASE WHEN o.is_delivered_valid = 1 AND o.is_late_delivery = 1 THEN 1 ELSE 0 END)
            / NULLIF(SUM(CASE WHEN o.is_delivered_valid = 1 THEN 1 ELSE 0 END), 0) AS late_rate_pct
    FROM fact_orders o
    INNER JOIN dim_customers c ON o.customer_id = c.customer_id
    LEFT JOIN fact_reviews lr ON o.order_id = lr.order_id AND lr.is_latest_for_order = 1
    GROUP BY c.customer_region
)
SELECT
    ri.customer_region AS region,
    ro.unique_buyers,
    ro.orders,
    ROUND(ri.item_rev, 2) AS item_revenue,
    ROUND(100.0 * ri.item_rev / SUM(ri.item_rev) OVER (), 2) AS pct_revenue,
    ROUND(ri.item_rev / NULLIF(ri.ord_with_items, 0), 2) AS aov_item,
    ROUND(100.0 * ri.freight_val / NULLIF(ri.item_rev + ri.freight_val, 0), 2) AS freight_burden_pct,
    ROUND(ro.avg_deliv_days, 2) AS avg_deliv_days,
    ROUND(ro.late_rate_pct, 2) AS late_rate_pct,
    ROUND(ro.avg_review, 2) AS avg_review
FROM reg_items ri
INNER JOIN reg_orders ro ON ri.customer_region = ro.customer_region
ORDER BY ri.item_rev DESC;
