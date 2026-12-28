
-- DATA ENGINEERING PROJECT
-- BASIC SQL QUERIES

-- 1. Display all customers
SELECT * FROM staging.customers;

-- 2. Display customer names and cities
SELECT first_name, last_name, city
FROM staging.customers;

-- 3. Find customers from Kochi
SELECT *
FROM staging.customers
WHERE city = 'Kochi';

-- 4. Find premium customers
SELECT *
FROM staging.customers
WHERE segment = 'Premium';

-- 5. Sort customers alphabetically
SELECT *
FROM staging.customers
ORDER BY first_name;

-- 6. Display unique cities
SELECT DISTINCT city
FROM staging.customers;

-- 7. Count customers
SELECT COUNT(*)
FROM staging.customers;

-- 8. Count products
SELECT COUNT(*)
FROM staging.products;

-- 9. Find products costing more than 1000
SELECT *
FROM staging.products
WHERE unit_cost > 1000;

-- 10. Sort products by price
SELECT *
FROM staging.products
ORDER BY unit_price DESC;

-- 11. Display unique product categories
SELECT DISTINCT category
FROM staging.products;

-- 12. Count stores by region
SELECT region, COUNT(*)
FROM staging.stores
GROUP BY region;

-- 13. Find flagship stores
SELECT *
FROM staging.stores
WHERE store_type = 'Flagship';

-- 14. Count orders by channel
SELECT channel, COUNT(*)
FROM staging.orders
GROUP BY channel;

-- 15. Count orders by payment method
SELECT payment_method, COUNT(*)
FROM staging.orders
GROUP BY payment_method;

-- 16. Find orders after 2024-01-01
SELECT *
FROM staging.orders
WHERE order_date > '2024-01-01';

-- 17. Count orders by channel with more than 100 orders
SELECT channel, COUNT(*)
FROM staging.orders
GROUP BY channel
HAVING COUNT(*) > 100;

-- 18. Find the average product price
SELECT AVG(unit_price)
FROM staging.products;

-- 19. Find the highest product price
SELECT MAX(unit_price)
FROM staging.products;

-- 20. Find total sales quantity
SELECT SUM(quantity)
FROM staging.sales_details;

-- DATA QUALITY DETECTION QUERIES

-- 21. Detect duplicate customer IDs
SELECT customer_id, COUNT(*)
FROM staging.customers
GROUP BY customer_id
HAVING COUNT(*) > 1;

-- 22. Detect invalid product prices
SELECT *
FROM staging.products
WHERE unit_price IS NULL
   OR unit_price < unit_cost;

-- 23. Detect orders with missing customer IDs
SELECT *
FROM staging.orders
WHERE customer_id IS NULL
   OR customer_id = '';

-- 24. Detect invalid store references
SELECT o.*
FROM staging.orders o
LEFT JOIN staging.stores s
ON o.store_id = s.store_id
WHERE s.store_id IS NULL;

-- 25. Detect invalid sales quantities
SELECT *
FROM staging.sales_details
WHERE quantity <= 0;

-- 26. Monthly revenue
SELECT
    DATE_TRUNC('month', o.order_date::date) AS month,
    SUM(s.quantity * s.unit_price *
        (1 - s.discount_pct / 100.0)) AS monthly_revenue
FROM staging.orders o
JOIN staging.sales_details s
    ON o.order_id = s.order_id
GROUP BY DATE_TRUNC('month', o.order_date::date)
ORDER BY month;


-- 27. Top 10 products by revenue
SELECT
    p.product_name,
    SUM(s.quantity * s.unit_price *
        (1 - s.discount_pct / 100.0)) AS revenue
FROM staging.sales_details s
JOIN staging.products p
    ON s.product_id = p.product_id
GROUP BY p.product_name
ORDER BY revenue DESC
LIMIT 10;


-- 28. Revenue by product category
SELECT
    p.category,
    SUM(s.quantity * s.unit_price *
        (1 - s.discount_pct / 100.0)) AS revenue
FROM staging.sales_details s
JOIN staging.products p
    ON s.product_id = p.product_id
GROUP BY p.category
ORDER BY revenue DESC;


-- 29. Customer revenue ranking
SELECT
    o.customer_id,
    SUM(s.quantity * s.unit_price *
        (1 - s.discount_pct / 100.0)) AS total_revenue,
    RANK() OVER (
        ORDER BY SUM(s.quantity * s.unit_price *
        (1 - s.discount_pct / 100.0)) DESC
    ) AS customer_rank
FROM staging.orders o
JOIN staging.sales_details s
    ON o.order_id = s.order_id
GROUP BY o.customer_id
ORDER BY customer_rank;


-- 30. Month-on-month revenue growth
WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC('month', o.order_date::date) AS month,
        SUM(s.quantity * s.unit_price *
            (1 - s.discount_pct / 100.0)) AS revenue
    FROM staging.orders o
    JOIN staging.sales_details s
        ON o.order_id = s.order_id
    GROUP BY DATE_TRUNC('month', o.order_date::date)
)
SELECT
    month,
    revenue,
    LAG(revenue) OVER (ORDER BY month) AS previous_month,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY month))
        / NULLIF(LAG(revenue) OVER (ORDER BY month), 0) * 100,
        2
    ) AS growth_percentage
FROM monthly_revenue
ORDER BY month;


-- 31. Cumulative running revenue
WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC('month', o.order_date::date) AS month,
        SUM(s.quantity * s.unit_price *
            (1 - s.discount_pct / 100.0)) AS revenue
    FROM staging.orders o
    JOIN staging.sales_details s
        ON o.order_id = s.order_id
    GROUP BY DATE_TRUNC('month', o.order_date::date)
)
SELECT
    month,
    revenue,
    SUM(revenue) OVER (
        ORDER BY month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_total
FROM monthly_revenue
ORDER BY month;
-- 6. Month-over-Month Revenue Growth

WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC(
            'month',
            TO_DATE(o.order_date, 'YYYY-MM-DD')
        ) AS month,
        SUM(
            s.quantity::NUMERIC *
            s.unit_price::NUMERIC *
            (1 - s.discount_pct::NUMERIC / 100)
        ) AS revenue
    FROM staging.orders o
    JOIN staging.sales_details s
        ON o.order_id = s.order_id
    WHERE o.order_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
    GROUP BY 1
)
SELECT
    month,
    revenue,
    LAG(revenue) OVER (ORDER BY month) AS previous_month,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY month))
        / NULLIF(LAG(revenue) OVER (ORDER BY month), 0) * 100,
        2
    ) AS growth_percentage
FROM monthly_revenue
ORDER BY month;
-- 7. Running Total Revenue

WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC(
            'month',
            TO_DATE(o.order_date, 'YYYY-MM-DD')
        ) AS month,
        SUM(
            s.quantity::NUMERIC *
            s.unit_price::NUMERIC *
            (1 - s.discount_pct::NUMERIC / 100)
        ) AS revenue
    FROM staging.orders o
    JOIN staging.sales_details s
        ON o.order_id = s.order_id
    WHERE o.order_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
    GROUP BY 1
)
SELECT
    month,
    revenue,
    SUM(revenue) OVER (
        ORDER BY month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_total_revenue
FROM monthly_revenue
ORDER BY month;