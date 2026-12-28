
-- GOLD LAYER: DIMENSIONAL MODEL
-- Star Schema
-- Grain: One row per sales order line

CREATE SCHEMA IF NOT EXISTS gold;

-- 1. CUSTOMER DIMENSION (SCD Type 2)

CREATE TABLE IF NOT EXISTS gold.dim_customer (
    customer_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id TEXT NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(255),
    phone VARCHAR(50),
    city VARCHAR(100),
    region VARCHAR(100),
    segment VARCHAR(100),
    registration_date DATE,
    effective_start_date DATE NOT NULL,
    effective_end_date DATE NOT NULL DEFAULT '9999-12-31',
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (effective_end_date >= effective_start_date)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_dim_customer_current
ON gold.dim_customer(customer_id)
WHERE is_current = TRUE;


-- 2. PRODUCT DIMENSION

CREATE TABLE IF NOT EXISTS gold.dim_product (
    product_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id TEXT NOT NULL UNIQUE,
    product_name VARCHAR(255),
    category VARCHAR(100),
    sub_category VARCHAR(100),
    brand VARCHAR(100),
    unit_price NUMERIC(12,2),
    unit_cost NUMERIC(12,2)
);


-- 3. STORE DIMENSION

CREATE TABLE IF NOT EXISTS gold.dim_store (
    store_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    store_id TEXT NOT NULL UNIQUE,
    store_name VARCHAR(255),
    city VARCHAR(100),
    region VARCHAR(100),
    store_type VARCHAR(100),
    opened_date DATE
);


-- 4. DATE DIMENSION

CREATE TABLE IF NOT EXISTS gold.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    week INTEGER NOT NULL,
    day INTEGER NOT NULL,
    day_name VARCHAR(20) NOT NULL,
    is_weekend BOOLEAN NOT NULL
);


-- 5. SALES FACT TABLE
-- One row per sales_details line

CREATE TABLE IF NOT EXISTS gold.fact_sales (
    sales_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    line_id TEXT NOT NULL UNIQUE,
    order_id TEXT NOT NULL,

    customer_key BIGINT NOT NULL
        REFERENCES gold.dim_customer(customer_key),

    product_key BIGINT NOT NULL
        REFERENCES gold.dim_product(product_key),

    store_key BIGINT NOT NULL
        REFERENCES gold.dim_store(store_key),

    date_key INTEGER NOT NULL
        REFERENCES gold.dim_date(date_key),

    channel VARCHAR(50),
    payment_method VARCHAR(100),
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(12,2) NOT NULL,
    discount_pct NUMERIC(5,2) DEFAULT 0,
    gross_amount NUMERIC(14,2) NOT NULL,
    discount_amount NUMERIC(14,2) NOT NULL,
    net_revenue NUMERIC(14,2) NOT NULL,
    total_cost NUMERIC(14,2) NOT NULL,
    profit NUMERIC(14,2) NOT NULL
);


-- 6. PERFORMANCE INDEXES

CREATE INDEX IF NOT EXISTS idx_fact_customer
ON gold.fact_sales(customer_key);

CREATE INDEX IF NOT EXISTS idx_fact_product
ON gold.fact_sales(product_key);

CREATE INDEX IF NOT EXISTS idx_fact_store
ON gold.fact_sales(store_key);

CREATE INDEX IF NOT EXISTS idx_fact_date
ON gold.fact_sales(date_key);

CREATE INDEX IF NOT EXISTS idx_fact_order
ON gold.fact_sales(order_id);
