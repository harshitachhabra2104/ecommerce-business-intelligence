-- ============================================================================
-- SCRIPT: 09_payment_analysis.sql
-- PURPOSE: Payment method share, installment distribution, and avg order value
--          by payment condition (explicitly noting NO discount column exists).
-- DIALECT: PostgreSQL 14+ / ANSI SQL compatible
--          (In SQLite, replace LPAD(CAST(payment_installments AS TEXT), 2, '0')
--           with printf('%02d', payment_installments) if LPAD is unavailable.)
-- ============================================================================

-- Q17: Most popular payment methods & total payment value
SELECT
    payment_type,
    COUNT(*) AS payment_rows,
    COUNT(DISTINCT order_id) AS orders_using_method,
    ROUND(SUM(payment_value), 2) AS total_payment_value,
    ROUND(100.0 * SUM(payment_value) / SUM(SUM(payment_value)) OVER (), 2) AS pct_of_payment_value,
    ROUND(AVG(payment_value), 2) AS avg_txn_value,
    ROUND(AVG(CASE WHEN is_installment_anomaly = 0 THEN payment_installments END), 2) AS avg_installments
FROM fact_payments
GROUP BY payment_type
ORDER BY total_payment_value DESC;

-- Q18: Credit card installment distribution & average transaction value
-- Pure ANSI CASE avoids SQLite-only printf() AND PostgreSQL-only LPAD differences!
SELECT
    CASE
        WHEN payment_installments >= 12 THEN '12+ installments'
        WHEN payment_installments < 10 THEN '0' || CAST(payment_installments AS TEXT) || ' installments'
        ELSE CAST(payment_installments AS TEXT) || ' installments'
    END AS installment_band,
    COUNT(*) AS txn_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_txns,
    ROUND(AVG(payment_value), 2) AS avg_payment_value,
    ROUND(SUM(payment_value), 2) AS total_payment_value
FROM fact_payments
WHERE payment_type = 'credit_card' AND is_installment_anomaly = 0
GROUP BY installment_band
ORDER BY installment_band;

-- Q18b: Single-method vs Split-payment orders (e.g., voucher + credit card)
WITH order_pay_profile AS (
    SELECT
        order_id,
        COUNT(*) AS pay_rows,
        COUNT(DISTINCT payment_type) AS distinct_methods,
        MAX(CASE WHEN payment_type = 'voucher' THEN 1 ELSE 0 END) AS used_voucher,
        SUM(payment_value) AS total_paid
    FROM fact_payments
    GROUP BY order_id
)
SELECT
    CASE
        WHEN distinct_methods > 1 THEN 'Mixed Methods (e.g., Voucher + Card)'
        WHEN used_voucher = 1 THEN 'Voucher Only'
        WHEN pay_rows > 1 THEN 'Single Method, Split Rows'
        ELSE 'Single Payment Row'
    END AS payment_pattern,
    COUNT(*) AS orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_orders,
    ROUND(AVG(total_paid), 2) AS avg_order_payment
FROM order_pay_profile
GROUP BY payment_pattern
ORDER BY orders DESC;
