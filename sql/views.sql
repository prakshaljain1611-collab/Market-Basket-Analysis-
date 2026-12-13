-- Analytical Views for Retail Market Basket Analysis (SQLite)

DROP VIEW IF EXISTS v_basket_summary;
DROP VIEW IF EXISTS v_category_performance;
DROP VIEW IF EXISTS v_product_pair_metrics;

CREATE VIEW v_basket_summary AS
SELECT
    t.transaction_id,
    t.transaction_at,
    d.full_date,
    d.month_name,
    d.day_name,
    CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    r.region_name AS store_region,
    c.customer_id,
    c.segment AS customer_segment,
    t.payment_method,
    t.discount_pct,
    t.is_returned,
    t.unique_skus,
    t.item_count,
    t.gross_amount,
    t.net_amount
FROM fact_transactions t
JOIN dim_date d ON t.date_key = d.date_key
JOIN dim_region r ON t.region_key = r.region_key
JOIN dim_customer c ON t.customer_id = c.customer_id;

CREATE VIEW v_category_performance AS
SELECT
    p.category,
    COUNT(DISTINCT fi.transaction_id) AS baskets_with_category,
    SUM(fi.quantity) AS units_sold,
    ROUND(SUM(fi.line_total), 2) AS gross_revenue,
    ROUND(SUM(fi.line_total - fi.quantity * p.unit_cost), 2) AS gross_profit,
    ROUND(100.0 * SUM(fi.line_total - fi.quantity * p.unit_cost) / NULLIF(SUM(fi.line_total), 0), 2) AS gross_margin_pct
FROM fact_transaction_items fi
JOIN dim_product p ON fi.product_id = p.product_id
GROUP BY p.category;

CREATE VIEW v_product_pair_metrics AS
WITH total_baskets AS (
    SELECT COUNT(*) AS n_baskets FROM fact_transactions
),
basket_skus AS (
    SELECT DISTINCT transaction_id, product_id FROM fact_transaction_items
),
item_counts AS (
    SELECT product_id, COUNT(*) AS item_baskets FROM basket_skus GROUP BY product_id
),
pair_counts AS (
    SELECT
        a.product_id AS product_a_id,
        b.product_id AS product_b_id,
        COUNT(*) AS pair_baskets
    FROM basket_skus a
    JOIN basket_skus b
      ON a.transaction_id = b.transaction_id
     AND a.product_id < b.product_id
    GROUP BY a.product_id, b.product_id
)
SELECT
    pa.product_name AS product_a,
    pb.product_name AS product_b,
    pc.pair_baskets,
    ROUND(1.0 * pc.pair_baskets / tb.n_baskets, 4) AS support,
    ROUND(1.0 * pc.pair_baskets / ia.item_baskets, 4) AS confidence_a_to_b,
    ROUND(1.0 * pc.pair_baskets / ib.item_baskets, 4) AS confidence_b_to_a,
    ROUND(
        (1.0 * pc.pair_baskets / tb.n_baskets)
        / ((1.0 * ia.item_baskets / tb.n_baskets) * (1.0 * ib.item_baskets / tb.n_baskets)),
        4
    ) AS lift
FROM pair_counts pc
JOIN dim_product pa ON pc.product_a_id = pa.product_id
JOIN dim_product pb ON pc.product_b_id = pb.product_id
JOIN item_counts ia ON pc.product_a_id = ia.product_id
JOIN item_counts ib ON pc.product_b_id = ib.product_id
CROSS JOIN total_baskets tb;
