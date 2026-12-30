
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from getpass import getpass
import argparse

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

DB_NAME = "data_engineering_db"
DB_USER = "postgres"
DB_HOST = "localhost"
DB_PORT = "5432"

parser = argparse.ArgumentParser()

parser.add_argument("--batch-id", required=True)
parser.add_argument("--effective-date", default=None)

args = parser.parse_args()

BATCH_ID = args.batch_id
SILVER_FOLDER = ROOT / "data" / "silver" / BATCH_ID

LOAD_TYPE = (
    "INCREMENTAL"
    if "incremental" in BATCH_ID.lower()
    else "FULL"
)

if LOAD_TYPE == "INCREMENTAL" and not args.effective_date:
    parser.error(
        "Incremental loads require --effective-date YYYY-MM-DD"
    )

EFFECTIVE_DATE = (
    date.fromisoformat(args.effective_date)
    if args.effective_date
    else None
)


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def clean(value):

    if value is None:
        return None

    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.date()

    if hasattr(value, "item"):
        return value.item()

    return value


def read_silver(table):

    file_path = SILVER_FOLDER / f"{table}.parquet"

    if not file_path.exists():
        raise FileNotFoundError(
            f"Silver file not found: {file_path}"
        )

    df = pd.read_parquet(file_path)

    print(f"Read {table}: {len(df):,} rows")

    return df


def insert_batches(cursor, sql, rows, batch_size=5000):

    for start in range(0, len(rows), batch_size):

        batch = rows[start:start + batch_size]

        execute_values(
            cursor,
            sql,
            batch,
            page_size=batch_size
        )


def parse_order_dates(orders):

    orders = orders.copy()

    orders["order_date"] = pd.to_datetime(
        orders["order_date"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    if orders["order_date"].isna().any():
        raise ValueError("Invalid order dates found.")

    orders["order_date"] = (
        orders["order_date"].dt.date
    )

    return orders


# ============================================================
# 3. AUDIT TABLE
# ============================================================

def ensure_audit_table(conn):

    with conn.cursor() as cursor:

        cursor.execute("""
            CREATE SCHEMA IF NOT EXISTS audit;
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit.pipeline_runs (
                run_id BIGSERIAL PRIMARY KEY,
                batch_id TEXT NOT NULL,
                load_type TEXT NOT NULL,
                started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                completed_at TIMESTAMPTZ,
                status TEXT NOT NULL,
                customers_read BIGINT DEFAULT 0,
                products_read BIGINT DEFAULT 0,
                stores_read BIGINT DEFAULT 0,
                orders_read BIGINT DEFAULT 0,
                sales_lines_read BIGINT DEFAULT 0,
                fact_rows_inserted BIGINT DEFAULT 0,
                error_message TEXT
            );
        """)

    conn.commit()


def start_audit_run(conn):

    with conn.cursor() as cursor:

        cursor.execute("""
            INSERT INTO audit.pipeline_runs (
                batch_id,
                load_type,
                status
            )
            VALUES (%s, %s, 'RUNNING')
            RETURNING run_id;
        """, (
            BATCH_ID,
            LOAD_TYPE
        ))

        run_id = cursor.fetchone()[0]

    conn.commit()

    return run_id


def finish_audit_run(
    conn,
    run_id,
    status,
    counts=None,
    fact_rows_inserted=0,
    error_message=None
):

    counts = counts or {}

    with conn.cursor() as cursor:

        cursor.execute("""
            UPDATE audit.pipeline_runs
            SET completed_at = NOW(),
                status = %s,
                customers_read = %s,
                products_read = %s,
                stores_read = %s,
                orders_read = %s,
                sales_lines_read = %s,
                fact_rows_inserted = %s,
                error_message = %s
            WHERE run_id = %s;
        """, (
            status,
            counts.get("customers", 0),
            counts.get("products", 0),
            counts.get("stores", 0),
            counts.get("orders", 0),
            counts.get("sales_details", 0),
            fact_rows_inserted,
            error_message,
            run_id
        ))

    conn.commit()


# ============================================================
# 4. DIM_CUSTOMER - SCD TYPE 2
# ============================================================

def load_customers(cursor, customers, effective_date):

    print("\nLoading DIM_CUSTOMER...")

    if effective_date is None:
        effective_date = date.today()

    cursor.execute("""
        SELECT
            customer_id,
            customer_key,
            city,
            effective_start_date
        FROM gold.dim_customer
        WHERE is_current = TRUE
    """)

    existing = {
        row[0]: {
            "key": row[1],
            "city": row[2],
            "start_date": row[3]
        }
        for row in cursor.fetchall()
    }

    changed_count = 0
    new_count = 0

    for row in customers.itertuples(index=False):

        customer_id = str(row.customer_id)
        city = clean(row.city)

        registration_date = pd.to_datetime(
            row.registration_date,
            errors="coerce"
        )

        if pd.isna(registration_date):
            start_date = effective_date
        else:
            start_date = registration_date.date()

        current = existing.get(customer_id)

        # New customer
        if current is None:

            cursor.execute("""
                INSERT INTO gold.dim_customer (
                    customer_id,
                    first_name,
                    last_name,
                    email,
                    phone,
                    city,
                    region,
                    segment,
                    registration_date,
                    effective_start_date,
                    effective_end_date,
                    is_current
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    '9999-12-31', TRUE
                )
            """, (
                customer_id,
                clean(row.first_name),
                clean(row.last_name),
                clean(row.email),
                clean(row.phone),
                city,
                clean(row.region),
                clean(row.segment),
                start_date,
                start_date
            ))

            new_count += 1

        # Existing customer with changed city
        elif current["city"] != city:

            if effective_date <= current["start_date"]:
                raise ValueError(
                    f"Invalid SCD2 date for customer {customer_id}. "
                    f"Effective date must be later than "
                    f"{current['start_date']}."
                )

            # Close previous customer version
            cursor.execute("""
                UPDATE gold.dim_customer
                SET effective_end_date = %s,
                    is_current = FALSE
                WHERE customer_key = %s
                  AND is_current = TRUE
            """, (
                effective_date - timedelta(days=1),
                current["key"]
            ))

            # Insert new customer version
            cursor.execute("""
                INSERT INTO gold.dim_customer (
                    customer_id,
                    first_name,
                    last_name,
                    email,
                    phone,
                    city,
                    region,
                    segment,
                    registration_date,
                    effective_start_date,
                    effective_end_date,
                    is_current
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    '9999-12-31', TRUE
                )
            """, (
                customer_id,
                clean(row.first_name),
                clean(row.last_name),
                clean(row.email),
                clean(row.phone),
                city,
                clean(row.region),
                clean(row.segment),
                start_date,
                effective_date
            ))

            changed_count += 1

        else:

            cursor.execute("""
                UPDATE gold.dim_customer
                SET first_name = %s,
                    last_name = %s,
                    email = %s,
                    phone = %s,
                    region = %s,
                    segment = %s
                WHERE customer_id = %s
                  AND is_current = TRUE
            """, (
                clean(row.first_name),
                clean(row.last_name),
                clean(row.email),
                clean(row.phone),
                clean(row.region),
                clean(row.segment),
                customer_id
            ))

    print(f"New customers inserted: {new_count:,}")
    print(f"New SCD2 versions created: {changed_count:,}")

    print("DIM_CUSTOMER completed.")


# ============================================================
# 5. DIM_PRODUCT
# ============================================================

def load_products(cursor, products):

    print("\nLoading DIM_PRODUCT...")

    rows = [
        (
            str(row.product_id),
            clean(row.product_name),
            clean(row.category),
            clean(row.sub_category),
            clean(row.brand),
            clean(row.unit_price),
            clean(row.unit_cost)
        )
        for row in products.itertuples(index=False)
    ]

    sql = """
        INSERT INTO gold.dim_product (
            product_id,
            product_name,
            category,
            sub_category,
            brand,
            unit_price,
            unit_cost
        )
        VALUES %s
        ON CONFLICT (product_id)
        DO UPDATE SET
            product_name = EXCLUDED.product_name,
            category = EXCLUDED.category,
            sub_category = EXCLUDED.sub_category,
            brand = EXCLUDED.brand,
            unit_price = EXCLUDED.unit_price,
            unit_cost = EXCLUDED.unit_cost
    """

    insert_batches(cursor, sql, rows)

    cursor.execute("""
        SELECT product_id, product_key, unit_cost
        FROM gold.dim_product
    """)

    product_data = {
        row[0]: {
            "key": row[1],
            "cost": float(row[2])
            if row[2] is not None else None
        }
        for row in cursor.fetchall()
    }

    print("DIM_PRODUCT completed.")

    return product_data


# ============================================================
# 6. DIM_STORE
# ============================================================

def load_stores(cursor, stores):

    print("\nLoading DIM_STORE...")

    rows = [
        (
            str(row.store_id),
            clean(row.store_name),
            clean(row.city),
            clean(row.region),
            clean(row.store_type),
            clean(row.opened_date)
        )
        for row in stores.itertuples(index=False)
    ]

    sql = """
        INSERT INTO gold.dim_store (
            store_id,
            store_name,
            city,
            region,
            store_type,
            opened_date
        )
        VALUES %s
        ON CONFLICT (store_id)
        DO UPDATE SET
            store_name = EXCLUDED.store_name,
            city = EXCLUDED.city,
            region = EXCLUDED.region,
            store_type = EXCLUDED.store_type,
            opened_date = EXCLUDED.opened_date
    """

    insert_batches(cursor, sql, rows)

    cursor.execute("""
        SELECT store_id, store_key
        FROM gold.dim_store
    """)

    store_keys = dict(cursor.fetchall())

    print("DIM_STORE completed.")

    return store_keys


# ============================================================
# 7. DIM_DATE
# ============================================================

def load_dates(cursor, orders):

    print("\nLoading DIM_DATE...")

    unique_dates = sorted(
        orders["order_date"].unique()
    )

    rows = []

    for current_date in unique_dates:

        rows.append((
            int(current_date.strftime("%Y%m%d")),
            current_date,
            current_date.year,
            (current_date.month - 1) // 3 + 1,
            current_date.month,
            current_date.strftime("%B"),
            current_date.isocalendar()[1],
            current_date.day,
            current_date.strftime("%A"),
            current_date.weekday() >= 5
        ))

    sql = """
        INSERT INTO gold.dim_date (
            date_key,
            full_date,
            year,
            quarter,
            month,
            month_name,
            week,
            day,
            day_name,
            is_weekend
        )
        VALUES %s
        ON CONFLICT (full_date) DO NOTHING
    """

    insert_batches(cursor, sql, rows)

    cursor.execute("""
        SELECT full_date, date_key
        FROM gold.dim_date
    """)

    date_keys = dict(cursor.fetchall())

    print("DIM_DATE completed.")

    return date_keys


# ============================================================
# 8. FACT_SALES - AS-OF CUSTOMER VERSION MAPPING
# ============================================================

def load_fact_sales(
    cursor,
    sales,
    orders,
    product_data,
    store_keys,
    date_keys
):

    print("\nPreparing FACT_SALES...")

    order_columns = [
        "order_id",
        "customer_id",
        "store_id",
        "order_date",
        "channel",
        "payment_method"
    ]

    combined = sales.merge(
        orders[order_columns],
        on="order_id",
        how="left",
        validate="many_to_one"
    )

    if combined[
        ["customer_id", "store_id", "order_date"]
    ].isna().any().any():

        raise ValueError(
            "Sales records have missing order information."
        )

    # --------------------------------------------------------
    # FIND ALL CUSTOMER DIMENSION VERSIONS
    # --------------------------------------------------------

    cursor.execute("""
        SELECT
            customer_id,
            customer_key,
            effective_start_date,
            effective_end_date
        FROM gold.dim_customer
    """)

    customer_versions = pd.DataFrame(
        cursor.fetchall(),
        columns=[
            "customer_id",
            "customer_key",
            "effective_start_date",
            "effective_end_date"
        ]
    )

    combined["order_date"] = pd.to_datetime(
        combined["order_date"],
        errors="raise"
    ).dt.date

    # Match every sale to its customer's historical version.
    joined = combined.merge(
        customer_versions,
        on="customer_id",
        how="left"
    )

    valid_mask = (
        (joined["effective_start_date"] <= joined["order_date"])
        &
        (joined["effective_end_date"] >= joined["order_date"])
    )

    valid_versions = joined.loc[
        valid_mask,
        ["line_id", "customer_key"]
    ]

    # Each sales line must match exactly one customer version.
    match_counts = valid_versions.groupby(
        "line_id"
    ).size()

    if (
        len(valid_versions) != len(combined)
        or not (match_counts == 1).all()
    ):

        raise ValueError(
            "Customer SCD2 as-of mapping failed. "
            "A sales line has zero or multiple valid customer versions."
        )

    combined = combined.merge(
        valid_versions,
        on="line_id",
        how="left",
        validate="one_to_one"
    )

    # --------------------------------------------------------
    # MAP OTHER DIMENSION KEYS
    # --------------------------------------------------------

    combined["product_key"] = (
        combined["product_id"]
        .astype(str)
        .map(
            lambda value: product_data.get(value, {}).get("key")
        )
    )

    combined["store_key"] = (
        combined["store_id"]
        .astype(str)
        .map(store_keys)
    )

    combined["date_key"] = (
        combined["order_date"].map(date_keys)
    )

    if combined[
        [
            "customer_key",
            "product_key",
            "store_key",
            "date_key"
        ]
    ].isna().any().any():

        raise ValueError(
            "Dimension key lookup failed."
        )

    # --------------------------------------------------------
    # CALCULATE SALES AMOUNTS
    # --------------------------------------------------------

    combined["quantity"] = pd.to_numeric(
        combined["quantity"],
        errors="raise"
    ).astype(float)

    combined["unit_price"] = pd.to_numeric(
        combined["unit_price"],
        errors="raise"
    ).astype(float)

    combined["discount_pct"] = pd.to_numeric(
        combined["discount_pct"],
        errors="raise"
    ).astype(float)

    combined["unit_cost"] = (
        combined["product_id"]
        .astype(str)
        .map(
            lambda value: product_data[value]["cost"]
        )
    )

    combined["unit_cost"] = pd.to_numeric(
        combined["unit_cost"],
        errors="raise"
    ).astype(float)

    combined["gross_amount"] = (
        combined["quantity"] * combined["unit_price"]
    )

    combined["discount_amount"] = (
        combined["gross_amount"]
        * combined["discount_pct"] / 100.0
    )

    combined["net_revenue"] = (
        combined["gross_amount"]
        - combined["discount_amount"]
    )

    combined["total_cost"] = (
        combined["quantity"] * combined["unit_cost"]
    )

    combined["profit"] = (
        combined["net_revenue"]
        - combined["total_cost"]
    )

    monetary_columns = [
        "unit_price",
        "gross_amount",
        "discount_amount",
        "net_revenue",
        "total_cost",
        "profit"
    ]

    for column in monetary_columns:
        combined[column] = combined[column].round(2)

    # --------------------------------------------------------
    # INSERT FACT RECORDS
    # --------------------------------------------------------

    columns = [
        "line_id",
        "order_id",
        "customer_key",
        "product_key",
        "store_key",
        "date_key",
        "channel",
        "payment_method",
        "quantity",
        "unit_price",
        "discount_pct",
        "gross_amount",
        "discount_amount",
        "net_revenue",
        "total_cost",
        "profit"
    ]

    sql = """
        INSERT INTO gold.fact_sales (
            line_id,
            order_id,
            customer_key,
            product_key,
            store_key,
            date_key,
            channel,
            payment_method,
            quantity,
            unit_price,
            discount_pct,
            gross_amount,
            discount_amount,
            net_revenue,
            total_cost,
            profit
        )
        VALUES %s
        ON CONFLICT (line_id) DO NOTHING
    """

    cursor.execute("""
        SELECT COUNT(*)
        FROM gold.fact_sales
    """)

    before_count = cursor.fetchone()[0]

    for start in range(0, len(combined), 5000):

        chunk = combined.iloc[
            start:start + 5000
        ]

        rows = [
            tuple(clean(value) for value in row)
            for row in chunk[columns].itertuples(
                index=False,
                name=None
            )
        ]

        execute_values(
            cursor,
            sql,
            rows,
            page_size=5000
        )

        print(
            f"Processed {min(start + 5000, len(combined)):,}"
            f" / {len(combined):,} sales rows"
        )

    cursor.execute("""
        SELECT COUNT(*)
        FROM gold.fact_sales
    """)

    after_count = cursor.fetchone()[0]

    inserted_count = after_count - before_count

    print(f"\nNew fact rows inserted: {inserted_count:,}")
    print("FACT_SALES completed.")

    return inserted_count


# ============================================================
# 9. MAIN PIPELINE
# ============================================================

def main():

    print("\n" + "=" * 65)
    print("SILVER TO GOLD DATA WAREHOUSE PIPELINE")
    print("=" * 65)

    print(f"Batch ID: {BATCH_ID}")
    print(f"Load type: {LOAD_TYPE}")

    if EFFECTIVE_DATE:
        print(f"Effective date: {EFFECTIVE_DATE}")

    # Read Silver files
    customers = read_silver("customers")
    products = read_silver("products")
    stores = read_silver("stores")
    orders = read_silver("orders")
    sales = read_silver("sales_details")

    # Validate order dates before loading dimensions
    orders = parse_order_dates(orders)

    counts = {
        "customers": len(customers),
        "products": len(products),
        "stores": len(stores),
        "orders": len(orders),
        "sales_details": len(sales)
    }

    password = getpass("Enter PostgreSQL password: ")

    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=password,
        host=DB_HOST,
        port=DB_PORT
    )

    run_id = None

    try:

        ensure_audit_table(conn)

        run_id = start_audit_run(conn)

        with conn.cursor() as cursor:

            load_customers(
                cursor,
                customers,
                EFFECTIVE_DATE
            )

            product_data = load_products(
                cursor,
                products
            )

            store_keys = load_stores(
                cursor,
                stores
            )

            date_keys = load_dates(
                cursor,
                orders
            )

            inserted_count = load_fact_sales(
                cursor,
                sales,
                orders,
                product_data,
                store_keys,
                date_keys
            )

            print("\n" + "=" * 55)
            print("GOLD WAREHOUSE TABLE COUNTS")
            print("=" * 55)

            for table in [
                "dim_customer",
                "dim_product",
                "dim_store",
                "dim_date",
                "fact_sales"
            ]:

                cursor.execute(
                    f"SELECT COUNT(*) FROM gold.{table}"
                )

                count = cursor.fetchone()[0]

                print(f"{table}: {count:,} rows")

        # Commit Gold data
        conn.commit()

        # Record successful run
        finish_audit_run(
            conn,
            run_id,
            "SUCCESS",
            counts,
            inserted_count
        )

        print("\n" + "=" * 65)
        print("SILVER TO GOLD COMPLETED SUCCESSFULLY")
        print("=" * 65)

    except Exception as error:

        conn.rollback()

        if run_id is not None:

            finish_audit_run(
                conn,
                run_id,
                "FAILED",
                counts,
                0,
                str(error)[:4000]
            )

        print("\nERROR: Gold loading failed.")
        print("Gold transaction rolled back.")

        raise

    finally:
        conn.close()


# ============================================================
# 10. RUN
# ============================================================

if __name__ == "__main__":
    main()
