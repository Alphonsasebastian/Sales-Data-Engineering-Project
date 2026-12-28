
from pathlib import Path
import pandas as pd

silver_folder = Path("data/silver")

for csv_file in silver_folder.glob("*.csv"):
    data = pd.read_csv(csv_file)

    parquet_file = silver_folder / f"{csv_file.stem}.parquet"
    data.to_parquet(parquet_file, index=False)

    print(f"Created: {parquet_file} | Rows: {len(data)}")

print("\nSilver Parquet conversion completed!")
