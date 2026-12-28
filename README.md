# Sales Analytics – Data Engineering Project

## 1. Project Overview

This project implements an end-to-end data engineering pipeline for sales analytics using Python, PostgreSQL, Parquet and Power BI.

The pipeline processes sales data through Bronze, Silver and Gold layers and supports full and incremental data loading.

## 2. Architecture

The project follows a Medallion Architecture:

- **Source:** Raw CSV datasets and batch manifests.
- **Bronze:** Raw data ingestion with batch metadata.
- **Silver:** Data cleaning, validation, deduplication and Parquet storage.
- **Gold:** Dimensional data warehouse with a star schema.
- **Power BI:** Analytics dashboards using Gold-layer tables.

## 3. Technologies Used

- Python
- PostgreSQL
- SQL
- Pandas
- Parquet
- Power BI
- DAX

## 4. Project Structure

```text
Data_Engineering_Project/
│
├── data/
│   ├── source/
│   ├── bronze/
│   ├── silver/
│   ├── quarantine/
│   ├── quality_reports/
│   └── incremental_source/
│
├── python/
│   ├── generate_data.py
│   ├── bronze_batch_ingestion.py
│   ├── bronze_to_silver.py
│   ├── data_quality.py
│   ├── silver_to_gold.py
│   ├── reconciliation.py
│   └── validate_data.py
│
├── sql/
│   ├── database_creation.sql
│   ├── dimensional_model.sql
│   ├── dim_date.sql
│   ├── analysis_queries.sql
│   ├── gold_analytics.sql
│   └── performance_optimization.sql
│
├── Final_Sales_Analytics_Dashboard.pbix
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 5. Pipeline Workflow

1. Generate source sales datasets.
2. Ingest raw data into the Bronze layer.
3. Clean and validate data in the Silver layer.
4. Quarantine invalid records.
5. Transform Silver data into Gold dimensional tables.
6. Load facts and dimensions into PostgreSQL.
7. Perform incremental data loading.
8. Maintain customer history using Slowly Changing Dimension Type 2.
9. Validate data quality and audit pipeline execution.
10. Connect Power BI to Gold tables for reporting.

## 6. Data Warehouse

The Gold layer follows a Star Schema containing:

**Dimension tables**
- DIM_CUSTOMER
- DIM_PRODUCT
- DIM_STORE
- DIM_DATE

**Fact table**
- FACT_SALES

## 7. Incremental Processing

The project supports incremental batch processing and customer history tracking using SCD Type 2.

Customer changes are tracked through historical and current dimension records.

## 8. Data Quality

Data quality checks include:

- Duplicate detection
- Missing value validation
- Data type validation
- Invalid record quarantine
- Reconciliation checks
- Fact-to-dimension relationship validation

## 9. Power BI Dashboard

The final dashboard contains three analytical pages:

1. Executive Summary
2. Products & Discounts
3. Customers & Stores

The dashboard provides sales, revenue, profit, customer and product insights using Gold-layer data.

## 10. Project Outcome

The project demonstrates an end-to-end sales data engineering workflow, including batch ingestion, data transformation, warehouse modelling, incremental processing, data quality validation and business intelligence reporting.