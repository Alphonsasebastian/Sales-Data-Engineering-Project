
import pandas as pd
import json
import os

SOURCE = "data/source"
SILVER = "data/silver"
QUARANTINE = "data/quarantine"

# Load manifest
with open(f"{SOURCE}/_manifest.json", "r") as file:
    manifest = json.load(file)

print("=" * 45)
print("DATA VALIDATION REPORT")
print("=" * 45)

tables = [
    "customers",
    "products",
    "stores",
    "orders",
    "sales_details"
]

for table in tables:
    source = pd.read_csv(f"{SOURCE}/{table}.csv")
    silver = pd.read_csv(f"{SILVER}/{table}.csv")

    print(f"\nTable: {table}")
    print(f"Source rows : {len(source):,}")
    print(f"Silver rows : {len(silver):,}")

    print("Missing values in Silver:")
    print(silver.isnull().sum().to_dict())

    print("Duplicate rows in Silver:", silver.duplicated().sum())

print("\nManifest row counts:")
for table, count in manifest["row_counts"].items():
    print(f"{table}: {count:,}")

print("\nValidation report completed!")
