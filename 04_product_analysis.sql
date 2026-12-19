-- ============================================================================
-- SCRIPT: 04_product_analysis.sql
-- PURPOSE: Category revenue leaders, % contribution, Pareto cumulative share,
--          freight burden, bottom performers, and category review scores.
-- ============================================================================

-- Q6, Q7, Q20: Top 15 categories by Item Revenue with Pareto cumulative % & freight burden
WITH cat_metrics AS (
    SELECT
        p.product_category_en AS category,
        COUNT(*) AS units_sold,
        COUNT(DISTINCT oi.order_id) AS order_count,
        ROUND(SUM(oi.price), 2) AS item_revenue,
        ROUND(SUM(oi.freight_value), 2) AS freight_value,
        ROUND(AVG(oi.price), 2) AS avg_unit_price,
        ROUND(AVG(oi.freight_value), 2) AS avg_freight
    FROM fact_order_items oi
    INNER JOIN dim_products p ON oi.product_id = p.product_id
    GROUP BY p.product_category_en
),
cat_ranked AS (
    SELECT
        category,
        units_sold,
        order_count,
        item_revenue,
        avg_unit_price,
        avg_freight,
        ROUND(100.0 * freight_value / NULLIF(item_revenue + freight_value, 0), 2) AS freight_burden_pct,
        ROUND(100.0 * item_revenue / SUM(item_revenue) OVER (), 2) AS pct_contribution,
        ROUND(100.0 * SUM(item_revenue) OVER (ORDER BY item_revenue DESC
              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
              / SUM(item_revenue) OVER (), 2) AS cumulative_pct,
        DENSE_RANK() OVER (ORDER BY item_revenue DESC) AS rev_rank
    FROM cat_metrics
)
SELECT *
FROM cat_ranked
WHERE rev_rank <= 15
ORDER BY rev_rank;

-- Q13: Top 10 & Bottom 10 categories by avg review score (min 100 reviewed items)
-- Deduplicates reviews to 1 latest row per order BEFORE joining to order_items.
WITH latest_reviews AS (
    SELECT order_id, review_score
    FROM fact_reviews
    WHERE is_latest_for_order = 1
),
cat_reviews AS (
    SELECT
        p.product_category_en AS category,
        COUNT(*) AS reviewed_items,
        ROUND(AVG(lr.review_score), 2) AS avg_review_score,
        ROUND(100.0 * SUM(CASE WHEN lr.review_score = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_1star
    FROM fact_order_items oi
    INNER JOIN dim_products p ON oi.product_id = p.product_id
    INNER JOIN latest_reviews lr ON oi.order_id = lr.order_id
    GROUP BY p.product_category_en
    HAVING COUNT(*) >= 100
)
SELECT category, reviewed_items, avg_review_score, pct_1star, 'Top 10' AS bucket
FROM (SELECT * FROM cat_reviews ORDER BY avg_review_score DESC LIMIT 10)
UNION ALL
SELECT category, reviewed_items, avg_review_score, pct_1star, 'Bottom 10' AS bucket
FROM (SELECT * FROM cat_reviews ORDER BY avg_review_score ASC LIMIT 10);

-- Q20b: Highest freight-burden categories (min 100 units sold)
SELECT
    p.product_category_en AS category,
    COUNT(*) AS units_sold,
    ROUND(AVG(oi.price), 2) AS avg_price,
    ROUND(AVG(oi.freight_value), 2) AS avg_freight,
    ROUND(100.0 * SUM(oi.freight_value) / NULLIF(SUM(oi.price + oi.freight_value), 0), 2) AS freight_burden_pct
FROM fact_order_items oi
INNER JOIN dim_products p ON oi.product_id = p.product_id
GROUP BY p.product_category_en
HAVING COUNT(*) >= 100
ORDER BY freight_burden_pct DESC
LIMIT 10;
