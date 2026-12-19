-- ============================================================================
-- SCRIPT: 03_revenue_analysis.sql
-- PURPOSE: Time-series revenue trends, peak months, MoM growth, running totals,
--          and valid YoY comparison (Jan–Aug 2018 vs Jan–Aug 2017).
-- ============================================================================

-- Q4 & Q5: Peak months, MoM revenue growth (LAG), and running total revenue
-- Restricted to complete continuous months (2017-01 to 2018-08) for valid MoM trends.
WITH monthly_orders AS (
    SELECT
        d.year_month,
        COUNT(DISTINCT o.order_id) AS order_count
    FROM fact_orders o
    INNER JOIN dim_date d ON o.purchase_date_key = d.date_key
    WHERE d.is_complete_reporting_month = 1
    GROUP BY d.year_month
),
monthly_rev AS (
    SELECT
        d.year_month,
        ROUND(SUM(oi.price), 2) AS item_revenue,
        ROUND(SUM(oi.freight_value), 2) AS freight_value,
        COUNT(*) AS units_sold
    FROM fact_order_items oi
    INNER JOIN dim_date d ON oi.purchase_date_key = d.date_key
    WHERE d.is_complete_reporting_month = 1
    GROUP BY d.year_month
),
combined AS (
    SELECT
        mo.year_month,
        mo.order_count,
        mr.units_sold,
        mr.item_revenue,
        mr.freight_value,
        LAG(mr.item_revenue) OVER (ORDER BY mo.year_month) AS prev_month_rev,
        ROUND(SUM(mr.item_revenue) OVER (ORDER BY mo.year_month
              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS running_total_rev
    FROM monthly_orders mo
    INNER JOIN monthly_rev mr ON mo.year_month = mr.year_month
)
SELECT
    year_month,
    order_count,
    units_sold,
    item_revenue,
    prev_month_rev,
    ROUND(100.0 * (item_revenue - prev_month_rev) / NULLIF(prev_month_rev, 0), 2) AS mom_growth_pct,
    running_total_rev,
    RANK() OVER (ORDER BY order_count DESC) AS order_volume_rank
FROM combined
ORDER BY year_month;

-- Q5b: Valid apples-to-apples YoY comparison (Jan–Aug 2017 vs Jan–Aug 2018)
WITH yoy_agg AS (
    SELECT
        d.month,
        ROUND(SUM(CASE WHEN d.year = 2017 THEN oi.price ELSE 0 END), 2) AS rev_2017,
        ROUND(SUM(CASE WHEN d.year = 2018 THEN oi.price ELSE 0 END), 2) AS rev_2018
    FROM fact_order_items oi
    INNER JOIN dim_date d ON oi.purchase_date_key = d.date_key
    WHERE d.year IN (2017, 2018) AND d.month BETWEEN 1 AND 8
    GROUP BY d.month
)
SELECT
    month,
    rev_2017,
    rev_2018,
    ROUND(100.0 * (rev_2018 - rev_2017) / NULLIF(rev_2017, 0), 2) AS yoy_growth_pct
FROM yoy_agg
ORDER BY month;
