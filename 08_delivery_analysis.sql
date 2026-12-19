-- ============================================================================
-- SCRIPT: 08_delivery_analysis.sql
-- PURPOSE: Delivery duration, on-time vs late rates, same-state vs cross-state
--          transit comparison, and delay vs review score relationship.
-- ============================================================================

-- Q11 & Q12: Overall delivery SLA metrics (valid delivered orders only)
SELECT
    COUNT(*) AS valid_delivered_orders,
    SUM(CASE WHEN is_late_delivery = 0 THEN 1 ELSE 0 END) AS on_time_orders,
    SUM(CASE WHEN is_late_delivery = 1 THEN 1 ELSE 0 END) AS late_orders,
    ROUND(100.0 * SUM(CASE WHEN is_late_delivery = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS on_time_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN is_late_delivery = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_rate_pct,
    ROUND(AVG(actual_delivery_days), 2) AS avg_actual_days,
    ROUND(AVG(estimated_delivery_days), 2) AS avg_estimated_days,
    ROUND(AVG(CASE WHEN is_late_delivery = 1 THEN delivery_delay_days END), 2) AS avg_days_overdue_when_late
FROM fact_orders
WHERE is_delivered_valid = 1;

-- Q14: Relationship between delivery delay bucket and customer review score
-- Note: Association only; observational data does not establish sole causation.
SELECT
    CASE
        WHEN o.delivery_delay_days <= -10 THEN '1. 10+ days early'
        WHEN o.delivery_delay_days <= -3  THEN '2. 3-10 days early'
        WHEN o.delivery_delay_days <= 0   THEN '3. 0-3 days early'
        WHEN o.delivery_delay_days <= 3   THEN '4. 0-3 days late'
        WHEN o.delivery_delay_days <= 7   THEN '5. 3-7 days late'
        WHEN o.delivery_delay_days <= 14  THEN '6. 7-14 days late'
        ELSE '7. 14+ days late'
    END AS delay_bucket,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(r.review_score), 2) AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN r.review_score = 5 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_5star,
    ROUND(100.0 * SUM(CASE WHEN r.review_score = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_1star
FROM fact_orders o
INNER JOIN fact_reviews r ON o.order_id = r.order_id AND r.is_latest_for_order = 1
WHERE o.is_delivered_valid = 1
GROUP BY delay_bucket
ORDER BY delay_bucket;

-- Q14b: Intra-state vs Inter-state shipping comparison (associated factor)
WITH order_seller_scope AS (
    SELECT
        oi.order_id,
        MAX(CASE WHEN s.seller_state = c.customer_state THEN 1 ELSE 0 END) AS has_same_state_seller,
        MAX(CASE WHEN s.seller_state != c.customer_state THEN 1 ELSE 0 END) AS has_diff_state_seller
    FROM fact_order_items oi
    INNER JOIN dim_sellers s ON oi.seller_id = s.seller_id
    INNER JOIN dim_customers c ON oi.customer_id = c.customer_id
    GROUP BY oi.order_id
)
SELECT
    CASE
        WHEN oss.has_diff_state_seller = 0 THEN 'Same-State Fulfillment'
        WHEN oss.has_same_state_seller = 0 THEN 'Cross-State Fulfillment'
        ELSE 'Mixed Multi-Seller'
    END AS shipping_scope,
    COUNT(*) AS delivered_orders,
    ROUND(AVG(o.actual_delivery_days), 2) AS avg_delivery_days,
    ROUND(100.0 * SUM(CASE WHEN o.is_late_delivery = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_rate_pct
FROM fact_orders o
INNER JOIN order_seller_scope oss ON o.order_id = oss.order_id
WHERE o.is_delivered_valid = 1
GROUP BY shipping_scope
ORDER BY delivered_orders DESC;
