-- ============================================================================
-- SCRIPT: 05_customer_analysis.sql
-- PURPOSE: Repeat purchase rate, lifetime purchase value (via customer_unique_id),
--          order frequency distribution, and high-value customer segmentation.
-- ============================================================================

-- Q15: Repeat customer rate (using persistent customer_unique_id, NOT customer_id!)
WITH buyer_orders AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS order_count
    FROM fact_orders o
    INNER JOIN dim_customers c ON o.customer_id = c.customer_id
    GROUP BY c.customer_unique_id
)
SELECT
    COUNT(*) AS total_unique_customers,
    SUM(CASE WHEN order_count = 1 THEN 1 ELSE 0 END) AS one_time_buyers,
    SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
    ROUND(100.0 * SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_customer_rate_pct,
    ROUND(AVG(order_count), 3) AS avg_orders_per_buyer,
    MAX(order_count) AS max_orders_single_buyer
FROM buyer_orders;

-- Q16: Top 15 customers by lifetime item purchase value (non-canceled orders)
WITH order_vals AS (
    SELECT order_id, SUM(price) AS item_rev, SUM(freight_value) AS freight_val
    FROM fact_order_items
    GROUP BY order_id
)
SELECT
    c.customer_unique_id,
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(ov.item_rev), 2) AS lifetime_item_value,
    ROUND(SUM(ov.item_rev + ov.freight_val), 2) AS lifetime_gmv
FROM fact_orders o
INNER JOIN dim_customers c ON o.customer_id = c.customer_id
INNER JOIN order_vals ov ON o.order_id = ov.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY c.customer_unique_id, c.customer_state
ORDER BY lifetime_item_value DESC
LIMIT 15;

-- Q23: Customer Value Tier Segmentation (Spend + Frequency buckets)
WITH order_vals AS (
    SELECT order_id, SUM(price) AS item_rev
    FROM fact_order_items
    GROUP BY order_id
),
buyer_profile AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS orders,
        SUM(ov.item_rev) AS total_spend
    FROM fact_orders o
    INNER JOIN dim_customers c ON o.customer_id = c.customer_id
    INNER JOIN order_vals ov ON o.order_id = ov.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY c.customer_unique_id
)
SELECT
    CASE
        WHEN orders >= 2 AND total_spend >= 200 THEN 'VIP Repeat (2+ ord, >=R$200)'
        WHEN orders >= 2 THEN 'Repeat Standard (2+ ord, <R$200)'
        WHEN total_spend >= 300 THEN 'High-Value One-Time (>=R$300)'
        WHEN total_spend >= 100 THEN 'Mid-Value One-Time (R$100-299)'
        ELSE 'Entry One-Time (<R$100)'
    END AS customer_segment,
    COUNT(*) AS buyers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_buyers,
    ROUND(SUM(total_spend), 2) AS segment_item_revenue,
    ROUND(100.0 * SUM(total_spend) / SUM(SUM(total_spend)) OVER (), 2) AS pct_revenue,
    ROUND(AVG(total_spend), 2) AS avg_spend
FROM buyer_profile
GROUP BY customer_segment
ORDER BY segment_item_revenue DESC;
