-- ============================================================================
-- SCRIPT: 10_advanced_analysis.sql
-- PURPOSE: Market basket (frequently bought together), top category per state
--          (ROW_NUMBER), seller Pareto concentration, and LEAD/LAG retention gap.
-- ============================================================================

-- Q24: Category pairs frequently purchased together in the same order
WITH order_cats AS (
    SELECT DISTINCT oi.order_id, p.product_category_en AS category
    FROM fact_order_items oi
    INNER JOIN dim_products p ON oi.product_id = p.product_id
)
SELECT
    a.category AS category_a,
    b.category AS category_b,
    COUNT(*) AS co_occurrence_orders
FROM order_cats a
INNER JOIN order_cats b
    ON a.order_id = b.order_id AND a.category < b.category
GROUP BY a.category, b.category
HAVING COUNT(*) >= 10
ORDER BY co_occurrence_orders DESC
LIMIT 15;

-- Q25a: #1 revenue-generating category in each of the top 10 states (ROW_NUMBER)
WITH state_cat_rev AS (
    SELECT
        c.customer_state,
        p.product_category_en AS category,
        ROUND(SUM(oi.price), 2) AS item_rev,
        SUM(SUM(oi.price)) OVER (PARTITION BY c.customer_state) AS state_total_rev
    FROM fact_order_items oi
    INNER JOIN dim_customers c ON oi.customer_id = c.customer_id
    INNER JOIN dim_products p ON oi.product_id = p.product_id
    GROUP BY c.customer_state, p.product_category_en
),
ranked AS (
    SELECT
        customer_state,
        category,
        item_rev,
        ROUND(100.0 * item_rev / NULLIF(state_total_rev, 0), 2) AS pct_of_state_rev,
        ROW_NUMBER() OVER (PARTITION BY customer_state ORDER BY item_rev DESC) AS rn,
        state_total_rev
    FROM state_cat_rev
)
SELECT customer_state, category AS top_category, item_rev, pct_of_state_rev
FROM ranked
WHERE rn = 1
ORDER BY state_total_rev DESC
LIMIT 10;

-- Q25b: Average days between consecutive orders for repeat customers (LEAD)
-- Note: SQLite uses julianday() below; PostgreSQL 14+ equivalent:
--       EXTRACT(EPOCH FROM (next_purchase_ts::timestamp - purchase_ts::timestamp)) / 86400.0
WITH buyer_seq AS (
    SELECT
        c.customer_unique_id,
        o.order_purchase_timestamp AS purchase_ts,
        LEAD(o.order_purchase_timestamp) OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY o.order_purchase_timestamp
        ) AS next_purchase_ts
    FROM fact_orders o
    INNER JOIN dim_customers c ON o.customer_id = c.customer_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
),
gaps AS (
    SELECT
        customer_unique_id,
        julianday(next_purchase_ts) - julianday(purchase_ts) AS days_to_next
    FROM buyer_seq
    WHERE next_purchase_ts IS NOT NULL
)
SELECT
    COUNT(*) AS repeat_order_transitions,
    COUNT(DISTINCT customer_unique_id) AS repeat_buyers_measured,
    ROUND(AVG(days_to_next), 1) AS avg_days_between_orders,
    ROUND(MIN(days_to_next), 1) AS min_days,
    ROUND(MAX(days_to_next), 1) AS max_days
FROM gaps
WHERE days_to_next > 0;
