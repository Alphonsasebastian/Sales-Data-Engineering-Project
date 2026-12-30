from pathlib import Path
import pandas as pd

source = Path("data/source")
silver = Path("data/silver")
quarantine = Path("data/quarantine")

tables = [
    "customers",
    "products",
    "stores",
    "orders",
    "sales_details"
]

print("DATA RECONCILIATION REPORT")
print("=" * 45)

for table in tables:
    source_count = len(pd.read_csv(source / f"{table}.csv"))
    silver_count = len(pd.read_parquet(silver / f"{table}.parquet"))

    print(f"\nTable: {table}")
    print(f"Source rows: {source_count:,}")
    print(f"Silver rows: {silver_count:,}")
    print(f"Difference: {source_count - silver_count:,}")

print("\nReconciliation check completed!")