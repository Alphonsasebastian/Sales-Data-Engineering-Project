
-- =========================================================
-- DATA ENGINEERING PROJECT
-- GOLD DATA WAREHOUSE ANALYTICAL QUERIES
-- =========================================================

-- 1. Overall business KPIs
SELECT
    ROUND(SUM(net_revenue), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(
        SUM(net_revenue) / NULLIF(COUNT(DISTINCT order_id), 0),
        2
    ) AS average_order_value,
    ROUND(
        SUM(profit) / NULLIF(SUM(net_revenue), 0) * 100,
        2
    ) AS profit_margin_percentage
FROM gold.fact_sales;


-- 2. Monthly revenue and profit
SELECT
    d.year,
    d.month,
    d.month_name,
    ROUND(SUM(f.net_revenue), 2) AS revenue,
    ROUND(SUM(f.profit), 2) AS profit
FROM gold.fact_sales f
JOIN gold.dim_date d
    ON f.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;


-- 3. Revenue by sales channel
SELECT
    channel,
    ROUND(SUM(net_revenue), 2) AS revenue,
    ROUND(SUM(profit), 2) AS profit,
    COUNT(DISTINCT order_id) AS orders
FROM gold.fact_sales
GROUP BY channel
ORDER BY revenue DESC;


-- 4. Top 10 products by revenue
SELECT
    p.product_id,
    p.product_name,
    p.category,
    ROUND(SUM(f.net_revenue), 2) AS revenue,
    ROUND(SUM(f.profit), 2) AS profit
FROM gold.fact_sales f
JOIN gold.dim_product p
    ON f.product_key = p.product_key
GROUP BY p.product_id, p.product_name, p.category
ORDER BY revenue DESC
LIMIT 10;


-- 5. Revenue and profit by category and subcategory
SELECT
    p.category,
    p.sub_category,
    ROUND(SUM(f.net_revenue), 2) AS revenue,
    ROUND(SUM(f.profit), 2) AS profit
FROM gold.fact_sales f
JOIN gold.dim_product p
    ON f.product_key = p.product_key
GROUP BY p.category, p.sub_category
ORDER BY revenue DESC;


-- 6. Revenue and profit by discount level
SELECT
    CASE
        WHEN discount_pct = 0 THEN 'No Discount'
        WHEN discount_pct <= 10 THEN 'Low Discount'
        WHEN discount_pct <= 25 THEN 'Medium Discount'
        ELSE 'High Discount'
    END AS discount_level,
    ROUND(SUM(net_revenue), 2) AS revenue,
    ROUND(SUM(profit), 2) AS profit,
    ROUND(
        SUM(profit) / NULLIF(SUM(net_revenue), 0) * 100,
        2
    ) AS profit_margin_percentage
FROM gold.fact_sales
GROUP BY 1
ORDER BY revenue DESC;


-- 7. Revenue by region and city
SELECT
    c.region,
    c.city,
    ROUND(SUM(f.net_revenue), 2) AS revenue
FROM gold.fact_sales f
JOIN gold.dim_customer c
    ON f.customer_key = c.customer_key
GROUP BY c.region, c.city
ORDER BY revenue DESC;


-- 8. Store ranking by revenue
SELECT
    s.store_id,
    s.store_name,
    s.region,
    s.store_type,
    ROUND(SUM(f.net_revenue), 2) AS revenue,
    RANK() OVER (
        ORDER BY SUM(f.net_revenue) DESC
    ) AS store_rank
FROM gold.fact_sales f
JOIN gold.dim_store s
    ON f.store_key = s.store_key
GROUP BY
    s.store_id, s.store_name, s.region, s.store_type
ORDER BY store_rank;


-- 9. Top 10 customers by lifetime revenue
SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    ROUND(SUM(f.net_revenue), 2) AS lifetime_revenue,
    COUNT(DISTINCT f.order_id) AS total_orders
FROM gold.fact_sales f
JOIN gold.dim_customer c
    ON f.customer_key = c.customer_key
GROUP BY
    c.customer_id, c.first_name, c.last_name
ORDER BY lifetime_revenue DESC
LIMIT 10;


-- 10. Customer purchase frequency
SELECT
    c.customer_id,
    COUNT(DISTINCT f.order_id) AS purchase_frequency,
    ROUND(SUM(f.net_revenue), 2) AS lifetime_revenue
FROM gold.fact_sales f
JOIN gold.dim_customer c
    ON f.customer_key = c.customer_key
GROUP BY c.customer_id
ORDER BY purchase_frequency DESC;


-- 11. New customers per month
SELECT
    EXTRACT(YEAR FROM registration_date) AS year,
    EXTRACT(MONTH FROM registration_date) AS month,
    COUNT(*) AS new_customers
FROM gold.dim_customer
WHERE is_current = TRUE
GROUP BY 1, 2
ORDER BY 1, 2;


-- 12. Payment method analysis
SELECT
    payment_method,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(net_revenue), 2) AS revenue
FROM gold.fact_sales
GROUP BY payment_method
ORDER BY revenue DESC;


-- 13. Year-over-year monthly revenue comparison
SELECT
    d.month,
    d.month_name,
    ROUND(
        SUM(f.net_revenue) FILTER (
            WHERE d.year = EXTRACT(YEAR FROM CURRENT_DATE)
        ), 2
    ) AS current_year_revenue,
    ROUND(
        SUM(f.net_revenue) FILTER (
            WHERE d.year = EXTRACT(YEAR FROM CURRENT_DATE) - 1
        ), 2
    ) AS previous_year_revenue
FROM gold.fact_sales f
JOIN gold.dim_date d
    ON f.date_key = d.date_key
WHERE d.year IN (
    EXTRACT(YEAR FROM CURRENT_DATE),
    EXTRACT(YEAR FROM CURRENT_DATE) - 1
)
GROUP BY d.month, d.month_name
ORDER BY d.month;
