-- DATA ENGINEERING PROJECT
-- Database: data_engineering_db

-- Create staging schema
CREATE SCHEMA IF NOT EXISTS staging;

-- 1. CUSTOMERS
CREATE TABLE IF NOT EXISTS staging.customers (
    customer_id TEXT,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(255),
    phone VARCHAR(50),
    city VARCHAR(100),
    region VARCHAR(100),
    segment VARCHAR(50),
    registration_date DATE
);

-- 2. PRODUCTS
CREATE TABLE IF NOT EXISTS staging.products (
    product_id TEXT,
    product_name VARCHAR(150),
    category VARCHAR(100),
    sub_category VARCHAR(100),
    brand VARCHAR(100),
    unit_price NUMERIC(12,2),
    unit_cost NUMERIC(12,2)
);

-- 3. STORES
CREATE TABLE IF NOT EXISTS staging.stores (
    store_id TEXT,
    store_name VARCHAR(150),
    city VARCHAR(100),
    region VARCHAR(100),
    store_type VARCHAR(50),
    opened_date DATE
);

-- 4. ORDERS
-- TEXT preserves invalid and inconsistent source dates.
CREATE TABLE IF NOT EXISTS staging.orders (
    order_id TEXT,
    customer_id TEXT,
    store_id TEXT,
    order_date TEXT,
    channel VARCHAR(50),
    payment_method VARCHAR(50)
);

-- 5. SALES DETAILS
CREATE TABLE IF NOT EXISTS staging.sales_details (
    line_id TEXT,
    order_id TEXT,
    product_id TEXT,
    quantity INTEGER,
    unit_price NUMERIC(12,2),
    discount_pct NUMERIC(5,2)
);

-- Logical primary keys:
-- customers: customer_id
-- products: product_id
-- stores: store_id
-- orders: order_id
-- sales_details: line_id

-- Logical relationships:
-- orders.customer_id -> customers.customer_id
-- orders.store_id -> stores.store_id
-- sales_details.order_id -> orders.order_id
-- sales_details.product_id -> products.product_id
