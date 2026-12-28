
from pathlib import Path
import pandas as pd

silver_folder = Path("data/silver")

print("SILVER PARQUET VALIDATION")
print("-" * 40)

for file in silver_folder.glob("*.parquet"):
    data = pd.read_parquet(file)

    print(f"\nFile: {file.name}")
    print(f"Rows: {len(data):,}")
    print(f"Columns: {len(data.columns)}")
    print(f"Missing values: {data.isnull().sum().sum():,}")
    print(data.isnull().sum())

    if len(data) > 0:
        print("Status: Data available")
    else:
        print("Status: EMPTY FILE")

print("\nValidation completed!")
