
-- PERFORMANCE OPTIMIZATION

-- Query 1: Orders by date (BEFORE INDEX)
EXPLAIN ANALYZE
SELECT *
FROM staging.orders
WHERE order_date >= '2024-01-01'
  AND order_date < '2025-01-01'
  AND order_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';


-- Query 2: Sales by product (BEFORE INDEX)
EXPLAIN ANALYZE
SELECT *
FROM staging.sales_details
WHERE product_id = '100';


-- CREATE INDEXES
CREATE INDEX IF NOT EXISTS idx_orders_order_date
ON staging.orders(order_date);

CREATE INDEX IF NOT EXISTS idx_sales_product_id
ON staging.sales_details(product_id);


-- Query 1: Orders by date (AFTER INDEX)
EXPLAIN ANALYZE
SELECT *
FROM staging.orders
WHERE order_date >= '2024-01-01'
  AND order_date < '2025-01-01'
  AND order_date ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';


-- Query 2: Sales by product (AFTER INDEX)
EXPLAIN ANALYZE
SELECT *
FROM staging.sales_details
WHERE product_id = '100';
-- PERFORMANCE RESULTS

-- Query 1: Orders by date
-- Before Index: 722.343 ms
-- After Index: 273.200 ms

-- Query 2: Sales by product
-- Before Index: 209.745 ms
-- After Index: 0.068 ms