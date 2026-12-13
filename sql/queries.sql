-- Retail & Market Basket Analysis SQL Queries (SQLite)
-- Each query is preceded by `-- name: <output_name>` so run_sql_pipeline.py
-- exports each result to data/outputs/<output_name>.csv.

-- name: q1_monthly_sales_mom_trend
-- Business Q1: How do monthly net sales, basket count, and average basket value trend over 2025 (MoM % via LAG)?
-- ORACLE DIFF: SQLite requires 100.0 * ... for float division; Oracle does decimal division automatically.
-- If grouping directly on timestamp instead of dim_date, SQLite uses strftime('%Y-%m', transaction_at) vs Oracle TO_CHAR(transaction_at, 'YYYY-MM').
WITH monthly_sales AS (
    SELECT
        d.year_num,
        d.month_num,
        d.month_name,
        COUNT(*) AS basket_count,
        ROUND(SUM(t.net_amount), 2) AS total_net_revenue,
        ROUND(AVG(t.net_amount), 2) AS avg_basket_value,
        ROUND(AVG(t.item_count), 2) AS avg_items_per_basket
    FROM fact_transactions t
    JOIN dim_date d ON t.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.month_name
)
SELECT
    year_num,
    month_num,
    month_name,
    basket_count,
    total_net_revenue,
    avg_basket_value,
    avg_items_per_basket,
    LAG(total_net_revenue) OVER (ORDER BY year_num, month_num) AS prev_month_revenue,
    ROUND(
        100.0 * (total_net_revenue - LAG(total_net_revenue) OVER (ORDER BY year_num, month_num))
        / NULLIF(LAG(total_net_revenue) OVER (ORDER BY year_num, month_num), 0),
        2
    ) AS mom_revenue_growth_pct,
    CASE
        WHEN LAG(total_net_revenue) OVER (ORDER BY year_num, month_num) IS NULL THEN 'Baseline'
        WHEN total_net_revenue > LAG(total_net_revenue) OVER (ORDER BY year_num, month_num) THEN 'Up'
        WHEN total_net_revenue < LAG(total_net_revenue) OVER (ORDER BY year_num, month_num) THEN 'Down'
        ELSE 'Flat'
    END AS trend_direction
FROM monthly_sales
ORDER BY year_num, month_num;

-- name: q2_sales_by_region_and_segment
-- Business Q2: Which store regions and customer segments generate the highest revenue and basket value?
-- ORACLE DIFF: Standard ANSI JOIN, GROUP BY, and CASE; runs identically in Oracle (no .0 needed in Oracle).
SELECT
    r.region_name,
    c.segment,
    COUNT(*) AS basket_count,
    ROUND(SUM(t.net_amount), 2) AS total_net_revenue,
    ROUND(AVG(t.net_amount), 2) AS avg_basket_value,
    ROUND(AVG(t.item_count), 2) AS avg_items_per_basket,
    ROUND(100.0 * SUM(t.is_returned) / COUNT(*), 2) AS return_rate_pct,
    CASE
        WHEN SUM(t.net_amount) >= 10000 THEN 'Tier 1 Revenue'
        WHEN SUM(t.net_amount) >= 3000 THEN 'Tier 2 Revenue'
        ELSE 'Tier 3 Revenue'
    END AS revenue_tier
FROM fact_transactions t
JOIN dim_region r ON t.region_key = r.region_key
JOIN dim_customer c ON t.customer_id = c.customer_id
GROUP BY r.region_name, c.segment
ORDER BY total_net_revenue DESC;

-- name: q3_category_revenue_and_margin
-- Business Q3: How do product categories compare on units sold, gross revenue, gross profit, and margin %?
-- ORACLE DIFF: Standard ANSI JOIN and GROUP BY; Oracle uses NUMBER arithmetic without needing 100.0 *.
SELECT
    p.category,
    COUNT(DISTINCT fi.transaction_id) AS baskets_with_category,
    SUM(fi.quantity) AS units_sold,
    ROUND(SUM(fi.line_total), 2) AS gross_revenue,
    ROUND(SUM(fi.quantity * p.unit_cost), 2) AS total_cost,
    ROUND(SUM(fi.line_total - fi.quantity * p.unit_cost), 2) AS gross_profit,
    ROUND(
        100.0 * SUM(fi.line_total - fi.quantity * p.unit_cost) / NULLIF(SUM(fi.line_total), 0),
        2
    ) AS gross_margin_pct,
    CASE
        WHEN 100.0 * SUM(fi.line_total - fi.quantity * p.unit_cost) / NULLIF(SUM(fi.line_total), 0) >= 45
            THEN 'High Margin'
        WHEN 100.0 * SUM(fi.line_total - fi.quantity * p.unit_cost) / NULLIF(SUM(fi.line_total), 0) >= 38
            THEN 'Medium Margin'
        ELSE 'Low Margin'
    END AS margin_band
FROM fact_transaction_items fi
JOIN dim_product p ON fi.product_id = p.product_id
GROUP BY p.category
ORDER BY gross_revenue DESC;

-- name: q4_top_products_by_basket_penetration
-- Business Q4: Which top 10 SKUs appear in the highest share of shopping baskets (individual item Support %)?
-- ORACLE DIFF: Replace `LIMIT 10` with `FETCH FIRST 10 ROWS ONLY` in Oracle 12c+ (or `ROWNUM <= 10`).
WITH total_baskets AS (
    SELECT COUNT(*) AS n_baskets FROM fact_transactions
)
SELECT
    p.product_id,
    p.product_name,
    p.category,
    COUNT(DISTINCT fi.transaction_id) AS basket_appearances,
    ROUND(100.0 * COUNT(DISTINCT fi.transaction_id) / tb.n_baskets, 2) AS support_pct,
    SUM(fi.quantity) AS total_units_sold,
    ROUND(SUM(fi.line_total), 2) AS gross_revenue,
    CASE
        WHEN 100.0 * COUNT(DISTINCT fi.transaction_id) / tb.n_baskets >= 15 THEN 'Anchor Staple'
        WHEN 100.0 * COUNT(DISTINCT fi.transaction_id) / tb.n_baskets >= 10 THEN 'Core Item'
        ELSE 'Standard SKU'
    END AS basket_role
FROM fact_transaction_items fi
JOIN dim_product p ON fi.product_id = p.product_id
CROSS JOIN total_baskets tb
GROUP BY p.product_id, p.product_name, p.category, tb.n_baskets
ORDER BY basket_appearances DESC, gross_revenue DESC
LIMIT 10;

-- name: q5_frequent_product_pairs
-- Business Q5: Which product pairs are most frequently bought together (Support %, Confidence %, Lift)?
-- ORACLE DIFF: Replace `LIMIT 15` with `FETCH FIRST 15 ROWS ONLY` in Oracle 12c+.
WITH total_baskets AS (
    SELECT COUNT(*) AS n_baskets FROM fact_transactions
),
item_counts AS (
    SELECT
        product_id,
        COUNT(DISTINCT transaction_id) AS item_baskets
    FROM fact_transaction_items
    GROUP BY product_id
),
pair_counts AS (
    SELECT
        a.product_id AS prod_a,
        b.product_id AS prod_b,
        COUNT(*) AS co_occurrence_baskets
    FROM fact_transaction_items a
    JOIN fact_transaction_items b
      ON a.transaction_id = b.transaction_id
     AND a.product_id < b.product_id
    GROUP BY a.product_id, b.product_id
)
SELECT
    pa.product_name AS item_a,
    pb.product_name AS item_b,
    pc.co_occurrence_baskets,
    ROUND(100.0 * pc.co_occurrence_baskets / tb.n_baskets, 2) AS pair_support_pct,
    ROUND(100.0 * pc.co_occurrence_baskets / ia.item_baskets, 2) AS confidence_a_to_b_pct,
    ROUND(
        (1.0 * pc.co_occurrence_baskets / tb.n_baskets)
        / ((1.0 * ia.item_baskets / tb.n_baskets) * (1.0 * ib.item_baskets / tb.n_baskets)),
        2
    ) AS lift,
    CASE
        WHEN (1.0 * pc.co_occurrence_baskets / tb.n_baskets)
             / ((1.0 * ia.item_baskets / tb.n_baskets) * (1.0 * ib.item_baskets / tb.n_baskets)) >= 3.0
            THEN 'Strong Bundle Candidate'
        ELSE 'Moderate Association'
    END AS association_strength
FROM pair_counts pc
JOIN dim_product pa ON pc.prod_a = pa.product_id
JOIN dim_product pb ON pc.prod_b = pb.product_id
JOIN item_counts ia ON pc.prod_a = ia.product_id
JOIN item_counts ib ON pc.prod_b = ib.product_id
CROSS JOIN total_baskets tb
ORDER BY co_occurrence_baskets DESC, lift DESC
LIMIT 15;

-- name: q6_discount_and_return_impact
-- Business Q6: How do discount tiers affect basket size, net spend, and return rates?
-- ORACLE DIFF: Repeating the CASE expression in GROUP BY ensures compatibility with both SQLite and Oracle
-- (Oracle does not allow SELECT aliases in GROUP BY).
SELECT
    CASE
        WHEN discount_pct = 0 THEN 'No Discount (0%)'
        WHEN discount_pct <= 10 THEN 'Low Discount (5-10%)'
        ELSE 'High Discount (15-20%)'
    END AS discount_tier,
    COUNT(*) AS basket_count,
    ROUND(AVG(item_count), 2) AS avg_items_per_basket,
    ROUND(AVG(gross_amount), 2) AS avg_gross_amount,
    ROUND(AVG(net_amount), 2) AS avg_net_amount,
    SUM(is_returned) AS returned_baskets,
    ROUND(100.0 * SUM(is_returned) / COUNT(*), 2) AS return_rate_pct
FROM fact_transactions
GROUP BY
    CASE
        WHEN discount_pct = 0 THEN 'No Discount (0%)'
        WHEN discount_pct <= 10 THEN 'Low Discount (5-10%)'
        ELSE 'High Discount (15-20%)'
    END
ORDER BY avg_net_amount DESC;

-- name: q7_weekday_vs_weekend_basket_size
-- Business Q7: How do daily shopping traffic and basket size vary Monday-Sunday (day-over-day LAG)?
-- ORACLE DIFF: Repeating the CASE expression in GROUP BY makes this Oracle-compatible. Oracle 23ai BOOLEAN uses TRUE/FALSE instead of 1/0.
WITH daily_baskets AS (
    SELECT
        d.day_of_week,
        d.day_name,
        CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
        COUNT(*) AS basket_count,
        ROUND(SUM(t.net_amount), 2) AS total_net_revenue,
        ROUND(AVG(t.net_amount), 2) AS avg_basket_value,
        ROUND(AVG(t.item_count), 2) AS avg_items_per_basket
    FROM fact_transactions t
    JOIN dim_date d ON t.date_key = d.date_key
    GROUP BY
        d.day_of_week,
        d.day_name,
        CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END
)
SELECT
    day_of_week,
    day_name,
    day_type,
    basket_count,
    LAG(basket_count) OVER (ORDER BY day_of_week) AS prev_day_baskets,
    basket_count - LAG(basket_count) OVER (ORDER BY day_of_week) AS day_change,
    total_net_revenue,
    avg_basket_value,
    avg_items_per_basket
FROM daily_baskets
ORDER BY day_of_week;
