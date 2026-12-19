-- ============================================================================
-- SCRIPT: 06_seller_analysis.sql
-- PURPOSE: Top sellers by sales, cancellation rates, and seller review &
--          late-delivery performance (noting 35 sellers have state mismatches).
-- ============================================================================

-- Q8: Top 15 sellers by Item Revenue (with units, orders, avg review, late rate)
WITH latest_reviews AS (
    SELECT order_id, review_score
    FROM fact_reviews
    WHERE is_latest_for_order = 1
)
SELECT
    s.seller_id,
    s.seller_state,
    s.is_state_mismatch_vs_geo,
    COUNT(DISTINCT oi.order_id) AS orders,
    COUNT(*) AS units_sold,
    ROUND(SUM(oi.price), 2) AS item_revenue,
    ROUND(100.0 * SUM(oi.price) / SUM(SUM(oi.price)) OVER (), 2) AS pct_platform_rev,
    ROUND(AVG(lr.review_score), 2) AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN o.is_delivered_valid = 1 AND o.is_late_delivery = 1 THEN 1 ELSE 0 END)
          / NULLIF(SUM(CASE WHEN o.is_delivered_valid = 1 THEN 1 ELSE 0 END), 0), 2) AS late_delivery_pct
FROM fact_order_items oi
INNER JOIN dim_sellers s ON oi.seller_id = s.seller_id
INNER JOIN fact_orders o ON oi.order_id = o.order_id
LEFT JOIN latest_reviews lr ON oi.order_id = lr.order_id
GROUP BY s.seller_id, s.seller_state, s.is_state_mismatch_vs_geo
ORDER BY item_revenue DESC
LIMIT 15;

-- Q19: Sellers with highest cancellation rates (min 20 orders to avoid tiny-sample noise)
WITH seller_orders AS (
    SELECT DISTINCT oi.seller_id, oi.order_id, o.order_status
    FROM fact_order_items oi
    INNER JOIN fact_orders o ON oi.order_id = o.order_id
)
SELECT
    so.seller_id,
    s.seller_state,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN so.order_status = 'canceled' THEN 1 ELSE 0 END) AS canceled_orders,
    ROUND(100.0 * SUM(CASE WHEN so.order_status = 'canceled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct
FROM seller_orders so
INNER JOIN dim_sellers s ON so.seller_id = s.seller_id
GROUP BY so.seller_id, s.seller_state
HAVING COUNT(*) >= 20
ORDER BY cancel_rate_pct DESC, canceled_orders DESC
LIMIT 15;
