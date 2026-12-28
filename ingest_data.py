
import psycopg2
from getpass import getpass
import os
import json

# Database connection settings
DB_NAME = "data_engineering_db"
DB_USER = "postgres"
DB_HOST = "localhost"
DB_PORT = "5432"

password = getpass("Enter PostgreSQL password: ")

conn = psycopg2.connect(
    dbname=DB_NAME,
    user=DB_USER,
    password=password,
    host=DB_HOST,
    port=DB_PORT
)

cursor = conn.cursor()

tables = [
    "customers",
    "products",
    "stores",
    "orders",
    "sales_details"
]

silver_folder = "data/source"

for table in tables:
    file_path = os.path.join(silver_folder, f"{table}.csv")

    with open(file_path, "r", encoding="utf-8") as file:
        cursor.copy_expert(
            f"""
            COPY staging.{table}
            FROM STDIN
            WITH (FORMAT CSV, HEADER TRUE, NULL '')
            """,
            file
        )

    cursor.execute(f"SELECT COUNT(*) FROM staging.{table}")
    count = cursor.fetchone()[0]

    print(f"{table}: {count:,} rows loaded")

conn.commit()

cursor.close()
conn.close()

print("\nData ingestion completed!")
